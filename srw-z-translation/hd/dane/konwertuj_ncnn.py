# -*- coding: utf-8 -*-
"""Zamienia RealESRGAN_ANIME_6B_512x512.onnx na format ncnn (Vulkan). Wagi pozostają te same, w fp16.
Wymaga: pip install onnx. Użycie: python konwertuj_ncnn.py model.onnx wynik (powstanie wynik.param i wynik.bin)"""
import struct, sys
from collections import Counter
import numpy as np, onnx
from onnx import numpy_helper as nh

def main(src, dst):
    g = onnx.load(src).graph; W = {i.name: nh.to_array(i) for i in g.initializer}
    C = {n.output[0]: float(nh.to_array(n.attribute[0].t).ravel()[0]) for n in g.node if n.op_type == "Constant" and nh.to_array(n.attribute[0].t).size == 1}
    skala = {n.output[0]: nh.to_array(n.attribute[0].t) for n in g.node if n.op_type == "Constant"}
    N = [n for n in g.node if n.op_type != "Constant"]; stale = set(W) | set(C) | set(skala)
    uz = Counter(i for n in N for i in n.input if i not in stale and i); kol = Counter(); L = []; B = bytearray(); blob = set()
    def we(x):
        if uz[x] < 2: return x
        kol[x] += 1; return "%s_s%d" % (x, kol[x] - 1)
    def dodaj(typ, nazwa, wej, wyj, par=""):
        L.append("%-16s %-24s %d %d %s %s %s" % (typ, nazwa, len(wej), 1, " ".join(wej), wyj, par)); blob.add(wyj)
        if uz[wyj] > 1:
            s = ["%s_s%d" % (wyj, k) for k in range(uz[wyj])]; blob.update(s)
            L.append("%-16s %-24s 1 %d %s %s" % ("Split", "split_" + wyj, len(s), wyj, " ".join(s)))
    dodaj("Input", "input", [], g.input[0].name)
    for k, n in enumerate(N):
        o = n.output[0]; t = n.op_type; nz = "%s_%d" % (t.lower(), k)
        if t == "Conv":
            w, b = W[n.input[1]], W[n.input[2]]; assert w.shape[2:] == (3, 3)
            dodaj("Convolution", nz, [we(n.input[0])], o, "0=%d 1=3 4=1 5=1 6=%d" % (w.shape[0], w.size))
            d = w.astype("<f2").tobytes(); B.extend(struct.pack("<I", 0x01306B47) + d + bytes(-len(d) % 4) + b.astype("<f4").tobytes())
        elif t == "LeakyRelu": dodaj("ReLU", nz, [we(n.input[0])], o, "0=%.6f" % n.attribute[0].f)
        elif t == "Concat": dodaj("Concat", nz, [we(i) for i in n.input], o, "0=0")
        elif t == "Add": dodaj("BinaryOp", nz, [we(i) for i in n.input], o, "0=0")
        elif t == "Mul":
            c = [i for i in n.input if i in C][0]; x = [i for i in n.input if i != c][0]; dodaj("BinaryOp", nz, [we(x)], o, "0=2 1=1 2=%.6f" % C[c])
        elif t == "Resize": dodaj("Interp", nz, [we(n.input[0])], o, "0=1 1=2.0 2=2.0")
        else: raise SystemExit("nieobslugiwana warstwa " + t)
    open(dst + ".param", "w", newline="\n").write("7767517\n%d %d\n%s\n" % (len(L), len(blob), "\n".join(L))); open(dst + ".bin", "wb").write(B)
    print(len(L), "warstw,", len(B), "B")
if __name__ == "__main__": main(*sys.argv[1:3])
