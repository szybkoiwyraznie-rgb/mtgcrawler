#!/usr/bin/env python3
"""Small, read-only ISO9660 reader used by the SRW Z texture kit.

The reader deliberately implements only the PS2-oriented subset needed here:
primary-volume descriptors, 2048-byte logical blocks, nested directories and
multi-extent files.  It never modifies the image and never loads the whole ISO
into memory.  Joliet/Rock Ridge names and interleaved files are reported as
unsupported instead of being silently guessed.

The public API is intentionally small::

    with Iso9660Image(path) as image:
        for member in image.members():
            data = image.read_member(member)

``Member.path`` retains the ISO identifier (including ``;1``).  Use
``member.output_path`` for a safe, version-stripped relative output path.
"""
from __future__ import annotations

import os
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO, Iterator, Sequence

BLOCK_SIZE = 2048
PVD_LBA = 16
MAX_DESCRIPTORS = 64
MAX_DEPTH = 64
MAX_ENTRIES = 1_000_000
CHUNK_SIZE = 1024 * 1024


class Iso9660Error(ValueError):
    """The image or one of its directory records is unsupported/corrupt."""


@dataclass(frozen=True)
class Extent:
    lba: int
    length: int
    extended_attributes: int = 0

    @property
    def offset(self) -> int:
        return (self.lba + self.extended_attributes) * BLOCK_SIZE

    def as_dict(self) -> dict[str, int]:
        return {
            "lba": self.lba,
            "extended_attribute_blocks": self.extended_attributes,
            "offset_bytes": self.offset,
            "length_bytes": self.length,
        }


@dataclass(frozen=True)
class Member:
    path: str
    extents: tuple[Extent, ...]
    is_directory: bool = False

    @property
    def size(self) -> int:
        return sum(extent.length for extent in self.extents)

    @property
    def output_path(self) -> str:
        """Return a safe relative path without the ISO version suffix."""

        name = self.path.split(";", 1)[0]
        if not name or name.startswith("/") or "\\" in name:
            raise Iso9660Error(f"unsafe ISO member path: {self.path!r}")
        parts = [part for part in name.split("/") if part]
        if not parts or any(part in (".", "..") for part in parts):
            raise Iso9660Error(f"unsafe ISO member path: {self.path!r}")
        return "/".join(parts)

    def as_dict(self) -> dict:
        return {
            "path": self.path,
            "output_path": self.output_path if not self.is_directory else None,
            "size_bytes": self.size,
            "is_directory": self.is_directory,
            "extent_count": len(self.extents),
            "extents": [extent.as_dict() for extent in self.extents],
        }


def _both_endian(data: bytes, offset: int, width: int, label: str) -> int:
    end = offset + width * 2
    if width not in (2, 4) or end > len(data):
        raise Iso9660Error(f"truncated {label}")
    little = int.from_bytes(data[offset:offset + width], "little")
    big = int.from_bytes(data[offset + width:end], "big")
    if little != big:
        raise Iso9660Error(f"mismatched both-endian {label}")
    return little


def _read_exact(stream: BinaryIO, offset: int, length: int, label: str) -> bytes:
    if offset < 0 or length < 0:
        raise Iso9660Error(f"invalid {label} range")
    stream.seek(offset)
    data = stream.read(length)
    if len(data) != length:
        raise Iso9660Error(f"truncated {label}")
    return data


def _identifier_text(identifier: bytes) -> str:
    # PS2 images use ASCII identifiers.  Keep unusual bytes visible rather than
    # risking a lossy path conversion which could collide with another file.
    try:
        return identifier.decode("ascii")
    except UnicodeDecodeError:
        return identifier.decode("utf-8", errors="backslashreplace")


def _parse_record(raw: bytes, image_size: int, volume_size: int) -> tuple[Extent, bool, bool, bytes]:
    if len(raw) < 34 or raw[0] != len(raw):
        raise Iso9660Error("invalid ISO9660 directory-record length")
    identifier_length = raw[32]
    minimum = 33 + identifier_length + (identifier_length % 2 == 0)
    if identifier_length == 0 or minimum > len(raw):
        raise Iso9660Error("invalid ISO9660 file identifier")
    lba = _both_endian(raw, 2, 4, "extent location")
    length = _both_endian(raw, 10, 4, "data length")
    sequence = _both_endian(raw, 28, 2, "volume sequence")
    if sequence != 1:
        raise Iso9660Error("multi-volume ISO9660 images are unsupported")
    if raw[26] or raw[27]:
        raise Iso9660Error("interleaved ISO9660 files are unsupported")
    extent = Extent(lba, length, raw[1])
    end = extent.offset + length
    if end > image_size:
        raise Iso9660Error("ISO9660 extent extends beyond the image")
    # A few images have trailing data beyond the PVD's declared volume.  It is
    # safe to read if it is inside the actual file, but retain a warning in the
    # inventory rather than rejecting the whole disc.
    if end > volume_size and end > image_size:  # defensive; first check above
        raise Iso9660Error("ISO9660 extent extends beyond the volume")
    flags = raw[25]
    return extent, bool(flags & 0x02), bool(flags & 0x80), raw[33:33 + identifier_length]


def _directory_groups(
    stream: BinaryIO, directory: Extent, image_size: int, volume_size: int
) -> list[list[tuple[Extent, bool, bool, bytes]]]:
    """Read records and coalesce consecutive ISO multi-extent files."""

    start = directory.offset
    cursor = 0
    groups: list[list[tuple[Extent, bool, bool, bytes]]] = []
    pending: list[tuple[Extent, bool, bool, bytes]] | None = None
    records_seen = 0
    while cursor < directory.length:
        absolute = start + cursor
        remaining = directory.length - cursor
        sector_remaining = BLOCK_SIZE - (absolute % BLOCK_SIZE)
        length = _read_exact(stream, absolute, 1, "directory record length")[0]
        if length == 0:
            cursor += min(sector_remaining, remaining)
            continue
        if length < 34 or length > sector_remaining or length > remaining:
            raise Iso9660Error("invalid or sector-crossing ISO9660 directory record")
        raw = _read_exact(stream, absolute, length, "directory record")
        record = _parse_record(raw, image_size, volume_size)
        records_seen += 1
        if records_seen > MAX_ENTRIES:
            raise Iso9660Error("ISO9660 directory entry limit exceeded")
        cursor += length
        extent, is_directory, continues, identifier = record
        if pending is not None:
            first = pending[0]
            if identifier != first[3] or is_directory != first[1] or is_directory:
                raise Iso9660Error("invalid nonconsecutive multi-extent records")
            pending.append(record)
            if not continues:
                groups.append(pending)
                pending = None
        elif continues:
            if is_directory or identifier in (b"\x00", b"\x01"):
                raise Iso9660Error("invalid multi-extent directory/special record")
            pending = [record]
        else:
            groups.append([record])
        if len(groups) > MAX_ENTRIES:
            raise Iso9660Error("ISO9660 directory entry limit exceeded")
    if pending is not None:
        raise Iso9660Error("incomplete ISO9660 multi-extent file")
    return groups


class Iso9660Image:
    """Read-only view of one ISO9660 primary volume."""

    def __init__(self, path: str | os.PathLike[str]):
        self.path = Path(path).expanduser().resolve(strict=True)
        if not self.path.is_file():
            raise Iso9660Error("ISO input is not a regular file")
        self._stream: BinaryIO | None = None
        self.image_size = self.path.stat().st_size
        self.warnings: list[str] = []
        self._pvd: bytes | None = None
        self._volume_size = 0
        self._root: Extent | None = None
        self._members: list[Member] | None = None
        self._directory_paths: list[str] = []
        try:
            self._open()
        except Exception:
            self.close()
            raise

    def _open(self) -> None:
        self._stream = self.path.open("rb")
        stream = self._stream
        if self.image_size < (PVD_LBA + 1) * BLOCK_SIZE:
            raise Iso9660Error("image is too small for an ISO9660 PVD")
        pvd: bytes | None = None
        terminator = False
        joliet = False
        limit = min(MAX_DESCRIPTORS, self.image_size // BLOCK_SIZE - PVD_LBA)
        for index in range(limit):
            descriptor = _read_exact(
                stream, (PVD_LBA + index) * BLOCK_SIZE, BLOCK_SIZE, "volume descriptor"
            )
            if descriptor[1:6] != b"CD001" or descriptor[6] != 1:
                raise Iso9660Error("invalid ISO9660 volume-descriptor identifier/version")
            kind = descriptor[0]
            if kind == 1:
                if pvd is not None:
                    raise Iso9660Error("multiple primary volume descriptors are unsupported")
                pvd = descriptor
            elif kind == 2 and descriptor[88:91] in (b"%/@", b"%/C", b"%/E"):
                joliet = True
            elif kind == 255:
                terminator = True
                break
        if not terminator:
            raise Iso9660Error("ISO9660 volume-descriptor terminator not found")
        if pvd is None:
            raise Iso9660Error("ISO9660 primary volume descriptor not found")
        block_size = _both_endian(pvd, 128, 2, "logical block size")
        if block_size != BLOCK_SIZE:
            raise Iso9660Error(f"unsupported ISO9660 logical block size: {block_size}")
        volume_blocks = _both_endian(pvd, 80, 4, "volume-space size")
        if volume_blocks <= PVD_LBA:
            raise Iso9660Error("invalid ISO9660 volume-space size")
        self._volume_size = volume_blocks * block_size
        if self._volume_size > self.image_size:
            raise Iso9660Error("ISO9660 volume extends beyond the image")
        root_length = pvd[156]
        if root_length < 34 or 156 + root_length > BLOCK_SIZE:
            raise Iso9660Error("invalid ISO9660 root-directory record")
        root_extent, root_directory, root_continues, root_identifier = _parse_record(
            pvd[156:156 + root_length], self.image_size, self._volume_size
        )
        if root_identifier != b"\x00" or not root_directory or root_continues:
            raise Iso9660Error("invalid ISO9660 root-directory record")
        self._pvd = pvd
        self._root = root_extent
        if joliet:
            self.warnings.append("Joliet descriptors detected; names come from the primary volume.")

    def __enter__(self) -> "Iso9660Image":
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        self.close()

    def close(self) -> None:
        if self._stream is not None:
            self._stream.close()
            self._stream = None

    def _require_stream(self) -> BinaryIO:
        if self._stream is None:
            raise Iso9660Error("ISO image is closed")
        return self._stream

    def _walk(self) -> list[Member]:
        if self._members is not None:
            return self._members
        assert self._root is not None
        stream = self._require_stream()
        members: list[Member] = []
        directories: list[str] = []
        visited: set[tuple[int, int]] = set()

        def walk(directory: Extent, prefix: str, depth: int) -> None:
            if depth > MAX_DEPTH:
                raise Iso9660Error("ISO9660 directory depth limit exceeded")
            key = (directory.offset, directory.length)
            if key in visited:
                return
            visited.add(key)
            for group in _directory_groups(stream, directory, self.image_size, self._volume_size):
                first = group[0]
                extent, is_directory, _continues, identifier = first
                if identifier in (b"\x00", b"\x01"):
                    continue
                name = _identifier_text(identifier)
                path = f"{prefix}/{name}" if prefix else name
                if is_directory:
                    if len(group) != 1:
                        raise Iso9660Error("multi-extent directories are unsupported")
                    directories.append(path)
                    self._directory_paths.append(path)
                    walk(extent, path, depth + 1)
                    continue
                member = Member(path, tuple(item[0] for item in group))
                # Validate the output path now so a malicious/unusual record
                # cannot be silently written outside an extraction directory.
                member.output_path
                members.append(member)
                if len(members) + len(directories) > MAX_ENTRIES:
                    raise Iso9660Error("ISO9660 entry limit exceeded")

        walk(self._root, "", 0)
        members.sort(key=lambda member: member.path.casefold())
        self._members = members
        return members

    def members(self) -> list[Member]:
        """Return all regular files, sorted by their ISO path."""

        return list(self._walk())

    def directories(self) -> list[str]:
        """Return all visited directory paths, including empty directories."""

        self._walk()
        return sorted(set(self._directory_paths), key=str.casefold)

    def iter_member_chunks(self, member: Member) -> Iterator[bytes]:
        """Yield file bytes in bounded chunks, including multi-extent files."""

        stream = self._require_stream()
        for extent in member.extents:
            remaining = extent.length
            offset = extent.offset
            while remaining:
                amount = min(CHUNK_SIZE, remaining)
                data = _read_exact(stream, offset, amount, f"member {member.path}")
                yield data
                offset += amount
                remaining -= amount

    def read_member(self, member: Member, *, max_bytes: int | None = None) -> bytes:
        """Read one regular file, optionally refusing an excessive allocation."""

        if member.is_directory:
            raise Iso9660Error(f"cannot read a directory as a file: {member.path}")
        size = member.size
        if max_bytes is not None and size > max_bytes:
            raise Iso9660Error(
                f"member {member.path} is {size} bytes; limit is {max_bytes} bytes"
            )
        output = bytearray()
        for chunk in self.iter_member_chunks(member):
            output.extend(chunk)
        if len(output) != size:
            raise Iso9660Error(f"member size mismatch for {member.path}")
        return bytes(output)

    def inventory(self) -> dict:
        """Return metadata only; no file payload is extracted or hashed here."""

        files = [member.as_dict() for member in self.members()]
        beyond = []
        for member in self.members():
            for extent in member.extents:
                end = extent.offset + extent.length
                if end > self._volume_size:
                    beyond.append(end - self._volume_size)
        if beyond:
            self.warnings.append(
                f"{len(beyond)} extents extend beyond the PVD volume but remain inside the image"
            )
        return {
            "format": "ISO9660 PVD",
            "path": str(self.path),
            "image_bytes": self.image_size,
            "volume_bytes": self._volume_size,
            "logical_block_size": BLOCK_SIZE,
            "file_count": len(files),
            "files": files,
            "warnings": list(self.warnings),
        }


def inspect_iso9660(path: str | os.PathLike[str]) -> dict:
    """Convenience wrapper returning a metadata inventory."""

    with Iso9660Image(path) as image:
        return image.inventory()


def extract_members(
    image: Iso9660Image, members: Sequence[Member], output_root: str | os.PathLike[str]
) -> list[Path]:
    """Extract selected members without following unsafe output paths."""

    root = Path(output_root).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for member in members:
        if member.is_directory:
            continue
        relative = Path(member.output_path)
        if relative.is_absolute() or ".." in relative.parts:
            raise Iso9660Error(f"unsafe extraction path: {member.path}")
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("wb") as output:
            for chunk in image.iter_member_chunks(member):
                output.write(chunk)
        if target.stat().st_size != member.size:
            raise Iso9660Error(f"extraction size mismatch for {member.path}")
        written.append(target)
    return written


__all__ = [
    "BLOCK_SIZE", "Extent", "Iso9660Error", "Iso9660Image", "Member",
    "extract_members", "inspect_iso9660",
]
