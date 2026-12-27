r"""Add Turkish glyphs to the four Latin TMP fonts: backup\fonts\base -> work\out\fonts\base (Alpha8 atlases)."""
import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image
from ubundle import Bundle, Asset, repack_asset, write_bundle
import bc7

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = {'HalisGRBold': 260, 'PFDinTextCondPro': 300, 'HalisGRMedium': 276, 'GWENTExtraBold': 228}
P = 6  # padding kept around a glyph


class Font:
    def __init__(self, G, A):
        self.G = G; self.A = A.astype(np.int16)
        self.occ = np.zeros(A.shape, bool)
        for g in G.values():
            if g[2] > 0:
                self.occ[max(0, int(g[1])-P):int(g[1]+g[3])+P+1, max(0, int(g[0])-P):int(g[0]+g[2])+P+1] = True
        self.occ |= A > 0

    def canvas(self, ch):
        """64 above baseline / 32 below, pen origin at x=16. -> (array, glyph)"""
        g = self.G[ord(ch)]; C = np.zeros((112, 96), np.int16)
        x0 = int(round(g[0])); y0 = int(round(g[1])); w = int(np.ceil(g[2])); h = int(np.ceil(g[3]))
        ys, xs = max(0, y0-P), max(0, x0-P)
        s = self.A[ys:y0+h+P, xs:x0+w+P]
        ty = 72 - int(round(g[5])) - (y0-ys); tx = 16 + int(round(g[4])) - (x0-xs)
        C[ty:ty+s.shape[0], tx:tx+s.shape[1]] = s
        return C

    def diff(self, a, b, rows):
        """pixels of a that are not explained by b, inside rows; shifted so that the ink centre is known"""
        A, B = self.canvas(a), self.canvas(b)
        D = np.where(A > B + 6, A, 0); M = np.zeros_like(D); M[rows] = D[rows]
        # drop specks: keep columns/rows near the solid part of the mark
        ys, xs = np.where(M > 127); assert len(ys), (a, b)
        K = np.zeros_like(M); sl = (slice(ys.min()-P, ys.max()+P+1), slice(xs.min()-P, xs.max()+P+1)); K[sl] = M[sl]
        return K, (xs.min() + xs.max()) / 2

    @staticmethod
    def centre(C):
        xs = np.where((C > 127).any(0))[0]; return (xs.min() + xs.max()) / 2

    def add(self, code, C, adv):
        ys, xs = np.where(C > 127); y0, y1, x0, x1 = ys.min(), ys.max()+1, xs.min(), xs.max()+1
        s = C[y0-P:y1+P, x0-P:x1+P]; h, w = s.shape
        I = np.pad(self.occ.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
        S = I[h:, w:] - I[:-h, w:] - I[h:, :-w] + I[:-h, :-w]
        z = np.argwhere(S == 0); assert len(z), 'atlas full'
        y, x = z[0]
        self.A[y:y+h, x:x+w] = s; self.occ[y:y+h, x:x+w] = True
        self.G[code] = (float(x+P), float(y+P), float(x1-x0), float(y1-y0), float(x0-16), float(72-y0), adv, 1.0)


def shift(M, dx):
    return np.roll(M, int(round(dx)), 1)


def turkish(f, small_caps, lift):
    adv = lambda c: f.G[ord(c)][6]
    xh = 72 - int(round(f.G[ord('z')][5])); ch = 72 - int(round(f.G[ord('Z')][5]))
    top_l, top_u = slice(0, xh+1), slice(0, ch+1); low = slice(66, 112)
    br_l, cbl = f.diff('й', 'и', top_l); br_u, cbu = f.diff('Й', 'И', top_u)
    dot_l, cdl = f.diff('ż', 'z', top_l); dot_u, cdu = f.diff('Ż', 'Z', top_u)
    if lift: dot_l, dot_u = np.roll(dot_l, -lift, 0), np.roll(dot_u, -lift, 0)  # wider gap: at small sizes the dot melted into the stem and i looked short
    ce_l, ccl = f.diff('ç', 'c', low); ce_u, ccu = f.diff('Ç', 'C', low)
    def put(code, base, mark, c):
        B = f.canvas(base); f.add(code, np.maximum(B, shift(mark, f.centre(B) - c)), adv(base))
    if small_caps:
        i = f.canvas('i'); f.add(0x131, i, adv('i')); put(0x268, 'i', dot_l, cdl); f.G[ord('i')] = f.G[0x268]  # titles: plain i gets its dot, dotless i keeps the old shape
    else:
        i = f.canvas('i'); f.add(0x268, i, adv('i'))
        base = 72; mid = (xh + base) // 2; J = i.copy(); J[:mid] = 0
        for y in range(xh - P, mid): J[y] = i[xh + base - 1 - y]
        f.add(0x131, J, adv('i'))
    put(0x130, 'I', dot_u, cdu); put(0x197, 'I', dot_u, cdu)
    put(0x11F, 'g', br_l, cbl); put(0x11E, 'G', br_u, cbu)
    # cedilla keeps its own horizontal place relative to the letter centre
    for code, b, m, c, ref in ((0x15F, 's', ce_l, ccl, 'c'), (0x15E, 'S', ce_u, ccu, 'C')):
        put(code, b, m, c)


def main(outdir=None):
    os.makedirs(os.path.join(ROOT, 'work', 'font'), exist_ok=True)
    b = Bundle(open(os.path.join(ROOT, 'backup', 'fonts', 'base'), 'rb').read())
    a = Asset(b.files[0][2]); res = bytearray(b.files[1][2]); new = {}; tex = {}
    for i, o in enumerate(a.objs):
        if o[3] != 28: continue
        d = a.obj(i); n, = struct.unpack('<i', d[:4]); name = d[4:4+n].decode()
        if name in FONTS:
            q = d.index(b'archive:') - 4; off, sz = struct.unpack('<QI', d[q-12:q]); assert sz == 1 << 20
            tex[name] = (i, off)
    sheet = Image.new('L', (900, 440)); row = 0
    for i, o in enumerate(a.objs):
        if o[3] != 114: continue
        d = a.obj(i); n, = struct.unpack('<i', d[28:32]); name = d[32:32+n].decode()
        if name not in FONTS: continue
        ti, off = tex[name]
        cache = os.path.join(ROOT, 'work', 'font', name + '.npy')
        img = np.load(cache) if os.path.exists(cache) else bc7.decode(bytes(res[off:off+(1 << 20)]), 1024, 1024)
        if not os.path.exists(cache): np.save(cache, img)
        p = FONTS[name]; c, = struct.unpack('<i', d[p:p+4]); G = {}; gl = d[p+4:p+4+c*36]
        for k in range(c):
            g = struct.unpack('<i8f', gl[k*36:k*36+36]); G[g[0]] = g[1:]
        f = Font(G, img[::-1, :, 3]); turkish(f, name.startswith('GWENT'), 2 if name[:2] in ('GW', 'PF') else 0)
        codes = [0x131, 0x130, 0x11F, 0x11E, 0x15F, 0x15E, 0x268, 0x197]
        order = [struct.unpack('<i', gl[k*36:k*36+4])[0] for k in range(c)]
        gl2 = b''.join(struct.pack('<i8f', k, *G[k]) for k in order)
        assert sum(gl2[k*36:k*36+36] != gl[k*36:k*36+36] for k in range(c)) == (1 if name.startswith('GWENT') else 0)
        nd = d[:p] + struct.pack('<i', c + len(codes)) + gl2 + b''.join(struct.pack('<i8f', k, *G[k]) for k in codes)
        t = p + 4 + c*36; kc, = struct.unpack('<i', d[t:t+4]); tail = d[t:]
        if kc:  # copy kerning of the base letters
            alt = {'i': [0x131, 0x268], 'I': [0x130, 0x197], 'g': [0x11F], 'G': [0x11E], 's': [0x15F], 'S': [0x15E]}
            alt = {ord(k): v for k, v in alt.items()}; ks = [struct.unpack('<iif', d[t+4+k*12:t+16+k*12]) for k in range(kc)]
            assert all(x in G and y in G for x, y, _ in ks), 'kerning layout'
            ex = [(l, r, v) for x, y, v in ks for l in [x]+alt.get(x, []) for r in [y]+alt.get(y, []) if (l, r) != (x, y)]
            tail = struct.pack('<i', kc + len(ex)) + b''.join(struct.pack('<iif', *k) for k in ks + ex) + d[t+4+kc*12:]
            print(name, 'kerning', kc, '+', len(ex))
        new[i] = nd + tail
        res[off:off+(1 << 20)] = f.A.astype(np.uint8)[::-1].tobytes()
        td = bytearray(a.obj(ti)); n, = struct.unpack('<i', td[:4]); q = (4+n+3) & ~3
        k = td.index(struct.pack('<iiii', 1024, 1024, 1 << 20, 0), q) + 16
        assert struct.unpack('<i', td[k:k+4])[0] == 25; td[k:k+4] = struct.pack('<i', 1); new[ti] = bytes(td)
        x = 10
        for ch in 'iıɨIİƗgğGĞsşSŞcçCÇ':
            g = G[ord(ch)]; y0, x0 = int(g[1]), int(g[0]); s = f.A[y0:int(g[1]+g[3])+1, x0:int(g[0]+g[2])+1]
            s = np.clip((s - 118) * 12, 0, 255).astype(np.uint8)
            sheet.paste(Image.fromarray(s), (x, row*110 + 70 - int(round(g[5])))); x += int(g[6]) + 6
        row += 1
    out = os.path.join(outdir or os.path.join(ROOT, 'work', 'out'), 'fonts'); os.makedirs(out, exist_ok=True)
    sheet.save(os.path.join(ROOT, 'work', 'font', 'turkish.png'))
    raw, crc = write_bundle(b, [(b.files[0][0], b.files[0][1], repack_asset(a, new)), (b.files[1][0], b.files[1][1], bytes(res))])
    open(os.path.join(out, 'base'), 'wb').write(raw)
    c = Bundle(raw); A2 = Asset(c.files[0][2])
    assert all(A2.obj(i) == new.get(i, a.obj(i)) for i in range(len(a.objs))) and c.files[1][2] == bytes(res)
    print('font bundle ok', len(raw), 'crc', crc); return crc


if __name__ == '__main__': main()