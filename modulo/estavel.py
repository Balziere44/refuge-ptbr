"""Take the build time and the random ids out of a DLL or a .NET program, so the same source always gives the same file
and anyone can build it and compare the sums: python estavel.py <file>"""
import struct, sys, uuid
f = sys.argv[1]; b = bytearray(open(f, 'rb').read()); pe = struct.unpack_from('<I', b, 0x3c)[0]; n, opt = struct.unpack_from('<H', b, pe + 6)[0], struct.unpack_from('<H', b, pe + 20)[0]
struct.pack_into('<I', b, pe + 8, 0); struct.pack_into('<I', b, pe + 24 + 64, 0)          # header time, checksum
def at(rva):
    for i in range(n):
        size, va, raw, off = struct.unpack_from('<4I', b, pe + 24 + opt + 40 * i + 8)
        if va <= rva < va + max(size, raw): return off + rva - va
for d, step in ((0, 0), (6, 28)):                    # exports, debug
    rva, size = struct.unpack_from('<2I', b, pe + 24 + 96 + 8 * d)
    for k in range(max(1, size // step) if step else 1) if rva else (): struct.pack_into('<I', b, at(rva) + k * (step or 0) + 4, 0)
rva = struct.unpack_from('<I', b, pe + 24 + 96 + 8 * 14)[0]
if rva:                                              # .NET: the module id, a new random GUID at each build
    m = at(struct.unpack_from('<I', b, at(rva) + 8)[0]); p = m + 16 + struct.unpack_from('<I', b, m + 12)[0]; k = struct.unpack_from('<H', b, p + 2)[0]; p += 4
    for _ in range(k):
        o, size = struct.unpack_from('<2I', b, p); e = b.index(0, p + 8); name = bytes(b[p + 8:e]); p += 8 + (e - p - 8 + 4) // 4 * 4
        if name == b'#GUID':
            old = uuid.UUID(bytes_le=bytes(b[m + o:m + o + 16])); b[m + o:m + o + size] = bytes(size)
            for text in (str(old), str(old).upper()): b = bytearray(bytes(b).replace(text.encode(), b'0' * 8 + b'-0000-0000-0000-' + b'0' * 12))
open(f, 'wb').write(b)
