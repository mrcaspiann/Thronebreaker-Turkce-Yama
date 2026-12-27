r"""work\out + work\out_diger -> github\paket\yama.bin: only the differences to the player's own (original) files.
Source of a delta = unpacked original (bundle data, plus the font atlases decoded to alpha); see yama.ps1 for the reader.
file: 'TBTR1' then gzip of: count, per file: path, sha256 original, atlas offsets, 2 x (sha256 result, result size, ops)"""
import os, sys, struct, gzip, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ubundle import Bundle, Asset
import fontpatch, bc7
ROOT = fontpatch.ROOT; BK = os.path.join(ROOT, 'backup'); K = 12


def delta(S, idx, T):
    ops = []; ins = bytearray(); p = 0; n = len(T); shift = None
    def ext(s, t):
        l = 0; step = 1 << 16
        while step:
            while s + l + step <= len(S) and t + l + step <= n and S[s+l:s+l+step] == T[t+l:t+l+step]: l += step
            step >>= 1
        return l
    while p < n:
        best = 0
        for s in ([p - shift] if shift is not None else []) + ([idx[T[p:p+K]]] if T[p:p+K] in idx else []):
            if 0 <= s < len(S):
                l = ext(s, p)
                if l > best: best, at = l, s
        if best >= K:
            while ins and at and S[at-1] == ins[-1]: ins.pop(); at -= 1; p -= 1; best += 1
            ops.append((bytes(ins), at, best)); ins.clear(); shift = p - at; p += best
        else: ins.append(T[p]); p += 1
    ops.append((bytes(ins), 0, 0))
    out = b''.join(i + S[a:a+l] for i, a, l in ops); assert out == T
    return struct.pack('<I', len(ops)) + b''.join(struct.pack('<III', len(i), a, l) + i for i, a, l in ops), sum(len(i) for i, _, _ in ops)


def source(rel, raw):
    if not raw.startswith(b'UnityFS'): return raw, []
    b = Bundle(raw); S = b.data; at = []
    if rel == 'fonts/base':
        a = Asset(b.files[0][2]); base = len(b.data) - len(b.files[1][2]); assert b.data[base:] == b.files[1][2]
        import numpy as np
        for i, o in enumerate(a.objs):
            d = a.obj(i); n, = struct.unpack('<i', d[:4])
            if o[3] == 28 and (name := d[4:4+n].decode()) in fontpatch.FONTS:
                q = d.index(b'archive:') - 4; off, = struct.unpack('<Q', d[q-12:q-4]); at.append(base + off)
                img = np.load(os.path.join(ROOT, 'work', 'font', name + '.npy')); S += img[:, :, 3].tobytes()
    return S, at


def main():
    files = sorted(os.path.relpath(os.path.join(d, f), BK).replace('\\', '/') for d, _, fs in os.walk(BK) for f in fs)
    out = struct.pack('<I', len(files)); tot = [0, 0]
    for rel in files:
        raw = open(os.path.join(BK, rel), 'rb').read(); S, at = source(rel, raw)
        idx = {}
        for i in range(0, len(S) - K + 1, 1 if len(S) < 1 << 20 else 4): idx.setdefault(S[i:i+K], i)
        out += struct.pack('<H', len(rel)) + rel.encode() + hashlib.sha256(raw).digest() + struct.pack('<I', len(at)) + b''.join(struct.pack('<I', x) for x in at)
        prev = None
        for v, o in enumerate(('out', 'out_diger')):
            T = open(os.path.join(ROOT, 'work', o, rel), 'rb').read()
            if T != prev: x, n = delta(S, idx, T)
            prev = T; tot[v] += n; out += hashlib.sha256(T).digest() + struct.pack('<I', len(T)) + x
            if n > 20000: print(rel, o, 'size', len(T), 'new bytes', n)
    p = os.path.join(ROOT, 'kurulum' if os.path.isdir(os.path.join(ROOT, 'kurulum')) else r'github\paket', 'yama.bin'); open(p, 'wb').write(b'TBTR1' + gzip.compress(out, 9, mtime=0))
    print(len(files), 'files, new bytes', tot, 'package', os.path.getsize(p))


main()