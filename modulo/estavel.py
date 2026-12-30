"""Take the build time out of a DLL, so the same source always gives the same file: python estavel.py <file>"""
import struct, sys
f = sys.argv[1]; b = bytearray(open(f, 'rb').read()); pe = struct.unpack_from('<I', b, 0x3c)[0]; n, opt = struct.unpack_from('<H', b, pe + 6)[0], struct.unpack_from('<H', b, pe + 20)[0]
struct.pack_into('<I', b, pe + 8, 0); struct.pack_into('<I', b, pe + 24 + 64, 0)          # header time, checksum
def at(rva):
    for i in range(n):
        size, va, raw, off = struct.unpack_from('<4I', b, pe + 24 + opt + 40 * i + 8)
        if va <= rva < va + max(size, raw): return off + rva - va
for d, step in ((0, 0), (6, 28)):                    # exports, debug
    rva, size = struct.unpack_from('<2I', b, pe + 24 + 96 + 8 * d)
    for k in range(max(1, size // step) if step else 1) if rva else (): struct.pack_into('<I', b, at(rva) + k * (step or 0) + 4, 0)
open(f, 'wb').write(b)
