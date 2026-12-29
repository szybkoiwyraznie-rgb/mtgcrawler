"""Synthetic tests for selected D; no game files or model inference required."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "tools"))
import srwz_batch as batch  # noqa: E402
import srwz_final as final  # noqa: E402
import srwz_realesrgan as d  # noqa: E402
import srwz_texture as texture  # noqa: E402
from test_srwz_pipeline import make_tim2  # noqa: E402


class NearestD(d.RealESRGAN):
    """Deterministic test double with the same tile/crop contract as the model."""

    def __init__(self):
        super().__init__(session=object())

    def _infer_rgb(self, rgb: np.ndarray) -> np.ndarray:
        return np.repeat(np.repeat(rgb, 4, axis=0), 4, axis=1)


class RealESRGANTests(unittest.TestCase):
    def test_exact_512_path_and_alpha_lanczos(self):
        rgba = np.zeros((512, 512, 4), dtype=np.uint8)
        rgba[..., 0] = 40
        rgba[..., 1] = 80
        rgba[..., 2] = 120
        rgba[..., 3] = np.arange(512, dtype=np.uint8)[None, :]
        output, metadata = NearestD().upscale(rgba)
        self.assertEqual(output.shape, (2048, 2048, 4))
        self.assertTrue(np.array_equal(output[..., :3], np.repeat(np.repeat(rgba[..., :3], 4, 0), 4, 1)))
        expected_alpha = np.asarray(Image.fromarray(rgba[..., 3]).resize((2048, 2048), Image.Resampling.LANCZOS))
        self.assertTrue(np.array_equal(output[..., 3], expected_alpha))
        self.assertEqual(metadata["target_mode"], "native-x4")

    def test_small_texture_feeds_exact_model_input_and_crops_output(self):
        rgba = np.zeros((2, 3, 4), dtype=np.uint8)
        rgba[..., :3] = 80
        rgba[..., 3] = 255
        seen = []

        class SmallD(NearestD):
            def _infer_rgb(self, rgb):
                seen.append(rgb.copy())
                return super()._infer_rgb(rgb)

        output, metadata = SmallD().upscale(rgba)
        self.assertEqual(seen[0].shape, (512, 512, 3))
        self.assertEqual(output.shape, (8, 12, 4))
        self.assertEqual(metadata["scaled_dimensions"], [12, 8])

    def test_tiled_output_preserves_dimensions_and_pixels(self):
        rgba = np.zeros((400, 400, 4), dtype=np.uint8)
        rgba[..., :3] = np.arange(400 * 400 * 3, dtype=np.uint32).reshape(400, 400, 3) % 256
        rgba[..., 3] = 255
        output, metadata = NearestD().upscale(rgba)
        self.assertEqual(output.shape, (1600, 1600, 4))
        self.assertTrue(np.array_equal(output[..., :3], np.repeat(np.repeat(rgba[..., :3], 4, 0), 4, 1)))
        self.assertEqual(metadata["scaled_dimensions"], [1600, 1600])

    def test_4k_width_preserves_aspect_ratio(self):
        rgba = np.zeros((2, 3, 4), dtype=np.uint8)
        rgba[..., 3] = np.arange(3, dtype=np.uint8)[None, :] * 80
        output, metadata = NearestD().upscale(rgba, target_width=8)
        self.assertEqual(output.shape, (5, 8, 4))
        self.assertEqual(metadata["dimensions"], [8, 5])
        self.assertEqual(metadata["target_mode"], "4k-width-lanczos")
        expected_alpha = np.asarray(Image.fromarray(rgba[..., 3]).resize((8, 5), Image.Resampling.LANCZOS))
        self.assertTrue(np.array_equal(output[..., 3], expected_alpha))

    def test_model_hash_is_verified(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / d.MODEL_NAME
            path.write_bytes(b"not the selected model")
            with self.assertRaises(d.RealESRGANError):
                d.RealESRGAN(path)

    def test_batch_uses_d_and_writes_scaled_replacement(self):
        from test_srwz_batch import BatchTests

        # Use the same synthetic TIM2 fixture as the existing batch tests.
        with tempfile.TemporaryDirectory(dir=PROJECT / "local" / "test-tmp") as temporary:
            root = Path(temporary)
            inputs = root / "inputs"
            inputs.mkdir()
            (inputs / "direct.bin").write_bytes(make_tim2(texture.PSMCT32, 4, 4, tbw=4))
            output = root / "out"
            fake = mock.Mock()
            fake.upscale.return_value = (
                np.zeros((8, 8, 4), dtype=np.uint8),
                {"algorithm": "Real-ESRGAN Anime 6B ONNX", "dimensions": [8, 8]},
            )
            with mock.patch.object(batch.realesrgan, "RealESRGAN", return_value=fake):
                status = batch.main([
                    "--input-dir", str(inputs), "--output-dir", str(output),
                    "--upscale", "d", "--factor", "4", "--d-target-width", "8",
                    "--no-contact-sheet",
                ])
            self.assertEqual(status, 0)
            import json
            report = json.loads((output / "report.json").read_text(encoding="utf-8"))
            decoded = [r for r in report["records"] if r["status"] == "decoded"]
            self.assertEqual(len(decoded), 1)
            self.assertEqual(decoded[0]["scale"]["algorithm"], "Real-ESRGAN Anime 6B ONNX")
            self.assertTrue((output / decoded[0]["replacement_file"]).is_file())
            self.assertFalse((output / "contact_sheet.png").exists())

    def test_final_wrapper_rejects_historical_scaler_override(self):
        with mock.patch.object(final.batch, "main", return_value=0) as main:
            self.assertEqual(final.main(["--upscale", "xbrz"]), 2)
            self.assertEqual(final.main(["--target-4k"]), 2)
            main.assert_not_called()

    def test_final_wrapper_defaults_to_d_3840_without_contact_sheet(self):
        with mock.patch.object(final.batch, "main", return_value=0) as main:
            self.assertEqual(final.main(["--input-dir", "input", "--output-dir", "output"]), 0)
            args = main.call_args.args[0]
            self.assertIn("--upscale", args)
            self.assertEqual(args[args.index("--upscale") + 1], "d")
            self.assertEqual(args[args.index("--d-target-width") + 1], "3840")
            self.assertIn("--no-contact-sheet", args)


if __name__ == "__main__":
    unittest.main()
