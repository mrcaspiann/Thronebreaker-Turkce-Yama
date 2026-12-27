"""BC7 decoder (stdlib + numpy). decode(data, w, h) -> uint8 array h,w,4 in stored row order."""
import numpy as np

P2 = [0xCCCC,0x8888,0xEEEE,0xECC8,0xC880,0xFEEC,0xFEC8,0xEC80,0xC800,0xFFEC,0xFE80,0xE800,0xFFE8,0xFF00,0xFFF0,0xF000,
      0xF710,0x008E,0x7100,0x08CE,0x008C,0x7310,0x3100,0x8CCE,0x088C,0x3110,0x6666,0x366C,0x17E8,0x0FF0,0x718E,0x399C,
      0xAAAA,0xF0F0,0x5A5A,0x33CC,0x3C3C,0x55AA,0x9696,0xA55A,0x73CE,0x13C8,0x324C,0x3BDC,0x6996,0xC33C,0x9966,0x0660,
      0x0272,0x04E4,0x4E40,0x2720,0xC936,0x936C,0x39C6,0x639C,0x9336,0x9CC6,0x817E,0xE718,0xCCF0,0x0FCC,0x7744,0xEE22]
A2 = [15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,2,8,2,2,8,8,15,2,8,2,2,8,8,2,2,
      15,15,6,8,2,8,15,15,2,8,2,2,2,15,15,6,6,2,6,8,15,15,2,2,15,15,15,15,15,2,2,15]
W = {2: [0,21,43,64], 3: [0,9,18,27,37,46,55,64], 4: [0,4,9,13,17,21,26,30,34,38,43,47,51,55,60,64]}
# subsets, partition bits, rot bits, idx-sel bits, colour bits, alpha bits, endpoint pbits, shared pbits, idx bits, idx2 bits
M = [(3,4,0,0,4,0,1,0,3,0),(2,6,0,0,6,0,0,1,3,0),(3,6,0,0,5,0,0,0,2,0),(2,6,0,0,7,0,1,0,2,0),
     (1,0,2,1,5,6,0,0,2,3),(1,0,2,0,7,8,0,0,2,2),(1,0,0,0,7,7,1,0,4,0),(2,6,0,0,5,5,1,0,2,0)]
used = [0] * 9


def block(b):
    v = int.from_bytes(b, 'little'); pos = 0
    def rd(n):
        nonlocal pos
        r = (v >> pos) & ((1 << n) - 1); pos += n; return r
    m = 0
    while m < 8 and not rd(1): m += 1
    used[m] += 1
    if m == 8: return [(0, 0, 0, 0)] * 16
    ns, pb, rb, isb, cb, ab, epb, spb, ib, ib2 = M[m]
    if ns == 3: raise NotImplementedError('3-subset block, mode %d' % m)
    part = rd(pb); rot = rd(rb); isel = rd(isb)
    ne = ns * 2
    ch = [[rd(cb) for _ in range(ne)] for _ in range(3)]
    ch.append([rd(ab) for _ in range(ne)] if ab else None)
    bits = [cb, cb, cb, ab]
    if epb: ps = [rd(1) for _ in range(ne)]
    elif spb:
        q = [rd(1) for _ in range(ns)]; ps = [q[i // 2] for i in range(ne)]
    else: ps = None
    E = []
    for c in range(4):
        if ch[c] is None: E.append([255] * ne); continue
        r = []
        for i, x in enumerate(ch[c]):
            n = bits[c]
            if ps: x = x << 1 | ps[i]; n += 1
            x <<= 8 - n; r.append(x | x >> n)
        E.append(r)
    sub = [0] * 16 if ns == 1 else [(P2[part] >> i) & 1 for i in range(16)]
    anch = {0} if ns == 1 else {0, A2[part]}
    I = [rd(ib - (i in anch)) for i in range(16)]
    J = [rd(ib2 - (i == 0)) for i in range(16)] if ib2 else I
    wc, wa = W[ib], W[ib2 or ib]
    if isel: I, J, wc, wa = J, I, wa, wc
    out = []
    for i in range(16):
        s = sub[i] * 2; a = wc[I[i]]; z = wa[J[i]]
        px = [((64 - a) * E[c][s] + a * E[c][s+1] + 32) >> 6 for c in range(3)]
        px.append(((64 - z) * E[3][s] + z * E[3][s+1] + 32) >> 6)
        if rot: px[rot-1], px[3] = px[3], px[rot-1]
        out.append(px)
    return out


def decode(data, w, h):
    img = np.zeros((h, w, 4), np.uint8); cache = {}
    for n in range(w * h // 16):
        b = data[n*16:n*16+16]
        if b not in cache: cache[b] = np.array(block(b), np.uint8).reshape(4, 4, 4)
        y, x = divmod(n, w // 4); img[y*4:y*4+4, x*4:x*4+4] = cache[b]
    return img
