"""UnityFS bundle + SerializedFile reader (stdlib only)."""
import struct, lzma


def lz4d(src, usize):
    out = bytearray(); i = 0; n = len(src)
    while i < n:
        t = src[i]; i += 1
        l = t >> 4
        if l == 15:
            while True:
                b = src[i]; i += 1; l += b
                if b != 255: break
        out += src[i:i+l]; i += l
        if i >= n: break
        off = src[i] | src[i+1] << 8; i += 2
        m = t & 15
        if m == 15:
            while True:
                b = src[i]; i += 1; m += b
                if b != 255: break
        m += 4
        p = len(out) - off
        if off >= m: out += out[p:p+m]
        else:
            for k in range(m): out.append(out[p+k])
    assert len(out) == usize, (len(out), usize)
    return bytes(out)


def dec(data, usize, comp):
    if comp == 0: return data
    if comp == 1:
        p = data[0]; d = struct.unpack('<I', data[1:5])[0]
        f = [{'id': lzma.FILTER_LZMA1, 'dict_size': d, 'lc': p % 9, 'lp': p // 9 % 5, 'pb': p // 45}]
        return lzma.LZMADecompressor(lzma.FORMAT_RAW, filters=f).decompress(data[5:], usize)
    if comp in (2, 3): return lz4d(data, usize)
    raise ValueError(comp)


class Bundle:
    def __init__(self, raw):
        def cs(p):
            e = raw.index(0, p); return raw[p:e].decode(), e + 1
        self.sig, p = cs(0)
        assert self.sig == 'UnityFS', self.sig
        self.ver, = struct.unpack('>I', raw[p:p+4]); p += 4
        self.uver, p = cs(p); self.urev, p = cs(p)
        self.size, ci, ui, self.flags = struct.unpack('>QIII', raw[p:p+20]); p += 20
        if self.ver >= 7: p = (p + 15) & ~15
        if self.flags & 0x80: info = raw[-ci:]
        else: info = raw[p:p+ci]; p += ci
        if self.flags & 0x200: p = (p + 15) & ~15
        info = dec(info, ui, self.flags & 63)
        q = 16; n, = struct.unpack('>I', info[q:q+4]); q += 4
        self.blocks = []
        for _ in range(n):
            self.blocks.append(struct.unpack('>IIH', info[q:q+10])); q += 10
        n, = struct.unpack('>I', info[q:q+4]); q += 4
        nodes = []
        for _ in range(n):
            o, s, f = struct.unpack('>QQI', info[q:q+20]); q += 20
            e = info.index(0, q); nodes.append((o, s, f, info[q:e].decode())); q = e + 1
        d = bytearray()
        for u, c, f in self.blocks:
            d += dec(raw[p:p+c], u, f & 63); p += c
        self.data = bytes(d)
        self.files = [[name, f, self.data[o:o+s]] for o, s, f, name in nodes]


class Asset:
    """SerializedFile header; objects as (pathid, start, size, classid)."""
    def __init__(self, d):
        self.d = d
        self.ver, = struct.unpack('>I', d[8:12])
        assert self.ver >= 22, self.ver
        self.msize, self.fsize, self.doff = struct.unpack('>IQQ', d[20:40])
        assert d[16] == 0
        p = 48
        e = d.index(0, p); self.uver = d[p:e].decode(); p = e + 1
        self.platform, self.tree = struct.unpack('<iB', d[p:p+5]); p += 5
        n, = struct.unpack('<i', d[p:p+4]); p += 4
        self.types = []
        for _ in range(n):
            cid, strip, sidx = struct.unpack('<iBh', d[p:p+7]); p += 7
            if cid == 114: p += 16
            p += 16
            if self.tree:
                nn, ns = struct.unpack('<ii', d[p:p+8]); p += 8
                p += nn * 32 + ns
                dn, = struct.unpack('<i', d[p:p+4]); p += 4 + 4 * dn
            self.types.append(cid)
        n, = struct.unpack('<i', d[p:p+4]); p += 4
        self.objs = []; self.table = []
        for _ in range(n):
            p = (p + 3) & ~3
            pid, st, sz, ti = struct.unpack('<qQIi', d[p:p+24])
            self.table.append(p); p += 24
            self.objs.append((pid, st, sz, self.types[ti]))

    def obj(self, i):
        _, st, sz, _ = self.objs[i]
        return self.d[self.doff+st:self.doff+st+sz]


def repack_asset(a, new):
    """new: {object index: bytes}. Returns the SerializedFile with offsets and sizes fixed."""
    head = bytearray(a.d[:a.doff]); body = bytearray()
    for i in sorted(range(len(a.objs)), key=lambda i: a.objs[i][1]):
        while len(body) % 16: body.append(0)
        o = new.get(i, None)
        if o is None: o = a.obj(i)
        struct.pack_into('<QI', head, a.table[i] + 8, len(body), len(o)); body += o
    struct.pack_into('>Q', head, 24, len(head) + len(body))
    return bytes(head + body)


def write_bundle(b, files):
    """files: [(name, flags, bytes)]. Uncompressed UnityFS. Returns (raw, crc)."""
    import zlib
    data = bytearray(); nodes = b''
    for name, fl, d in files:
        while len(data) % 16: data.append(0)
        nodes += struct.pack('>QQI', len(data), len(d), fl) + name.encode() + b'\0'
        data += d
    data = bytes(data); B = 131072
    sizes = [min(B, len(data) - k) for k in range(0, len(data), B)]
    info = bytes(16) + struct.pack('>I', len(sizes)) + b''.join(struct.pack('>IIH', s, s, 0) for s in sizes)
    info += struct.pack('>I', len(files)) + nodes
    h = b'UnityFS\0' + struct.pack('>I', b.ver) + b.uver.encode() + b'\0' + b.urev.encode() + b'\0'
    flags = b.flags & ~63 & ~0x80
    def pad(n): return -n % 16
    p1 = len(h) + 20; hdr = p1 + pad(p1); p2 = hdr + len(info)
    start = p2 + (pad(p2) if flags & 0x200 else 0)
    h += struct.pack('>QIII', start + len(data), len(info), len(info), flags)
    raw = (h + bytes(hdr - p1) + info + bytes(start - p2) + data)
    return raw, zlib.crc32(data)

if __name__ == '__main__':
    import sys, zlib
    for f in sys.argv[1:]:
        b = Bundle(open(f, 'rb').read())
        print(f[-60:], b.ver, b.urev, hex(b.flags), b.blocks[:3], [(x[0], x[1], len(x[2])) for x in b.files], 'crc', zlib.crc32(b.data))
        a = Asset(b.files[0][2])
        for i, o in enumerate(a.objs):
            print(o, a.obj(i)[:300])
