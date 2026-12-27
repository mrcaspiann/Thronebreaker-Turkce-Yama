r"""Build the patch from work\done into work\out; --install copies it into the game, --restore puts the originals back.
--diger builds work\out_diger instead: for Windows locales other than Turkish/Azerbaijani, where the game uppercases i to I;
there i in Turkish text is written as U+0268, which the patched fonts draw as i and whose capital U+0197 they draw as a dotted I.
Untranslated lines stay English. The Turkish text replaces the en-us slot (game text language: English)."""
import os, re, sys, glob, json, zlib, collections, struct, shutil, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ubundle import Bundle, Asset, repack_asset, write_bundle
from validate import ids, read
from extract import bundles, textassets, lines, SA, BK
import fontpatch
# same English text, different meaning: the unit card, not the button
OVERRIDE = {('cards', '201865_name'): 'Acemi Er', ('cards', '202341_name'): 'Acemi Er'}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DIGER = '--diger' in sys.argv; OUT = os.path.join(ROOT, 'work', 'out_diger' if DIGER else 'out')
KEEP = re.compile(r'(<[^<>]+>|\{[^{}]*\}|\\.|%\w|\S*\.com\S*)')


def put(rel, data):
    p = os.path.join(OUT, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(data)


def dotted(t):
    return ''.join(x if k % 2 else x.replace('i', '\u0268') for k, x in enumerate(KEEP.split(t)))


def rezip(raw, name, data):
    """replace one member, every other byte of the members stays as it is"""
    co = zlib.compressobj(9, zlib.DEFLATED, -15); cd = co.compress(data) + co.flush(); sizes = struct.pack('<III', zlib.crc32(data), len(cd), len(data))
    e = raw.rindex(b'PK\5\6'); n, _, p = struct.unpack('<HII', raw[e+10:e+20]); out = bytearray(); cen = bytearray(); hit = 0
    for _ in range(n):
        nl, xl, cl = struct.unpack('<HHH', raw[p+28:p+34]); c = bytearray(raw[p:p+46+nl+xl+cl]); p += len(c)
        o, = struct.unpack('<I', c[42:46]); cs, = struct.unpack('<I', c[20:24]); h = 30 + sum(struct.unpack('<HH', raw[o+26:o+30]))
        head = bytearray(raw[o:o+h]); body = raw[o+h:o+h+cs]; assert not c[8] & 8
        if c[46:46+nl].decode() == name: head[14:26] = sizes; c[16:28] = sizes; body = cd; hit += 1
        c[42:46] = struct.pack('<I', len(out)); out += head + body; cen += c
    assert hit == 1
    return bytes(out + cen) + raw[e:e+12] + struct.pack('<II', len(cen), len(out)) + raw[e+20:]


def copy(src):
    n = 0
    for d, _, fs in os.walk(src):
        for f in fs:
            p = os.path.join(d, f); t = os.path.join(SA, os.path.relpath(p, src))
            assert os.path.exists(t), t
            shutil.copyfile(p, t); n += 1
    print('copied', n, 'files')


def load():
    """{(file, key): Turkish}"""
    pub = os.path.join(ROOT, 'ceviri', 'ceviri.tsv')
    if os.path.exists(pub):  # public repo: no English text in it
        M = {}
        for l in open(pub, encoding='utf-8'):
            f, k, t = l.rstrip('\n').split('\t', 2); M[f, k] = dotted(t) if DIGER else t
        return M
    I = ids(); tr = {}
    for f in glob.glob(os.path.join(ROOT, 'work', 'done', '*.tr.tsv')): tr.update(read(f))
    bytext = {I[i][2]: t for i, t in tr.items()}
    M = {(f, k): tr.get(i) or bytext.get(v, v) for i, (f, k, v) in I.items()}
    I_en = {(f, k): v for f, k, v in I.values()}
    for k, t in OVERRIDE.items(): assert k in M, k; M[k] = t
    ov = os.path.join(ROOT, 'work', 'override.tsv')
    if os.path.exists(ov): M.update({I[i][:2]: t for i, t in read(ov).items()})
    print('translated', sum(1 for i, (f, k, v) in I.items() if i in tr or v in bytext), 'of', len(I))
    if '--export' in sys.argv:
        os.makedirs(os.path.join(ROOT, 'work', 'repo_ceviri'), exist_ok=True)
        with open(os.path.join(ROOT, 'work', 'repo_ceviri', 'ceviri.tsv'), 'w', encoding='utf-8', newline='\n') as h:
            h.writelines(f'{f}\t{k}\t{t}\n' for (f, k), t in M.items() if t != I_en[f, k])
        sys.exit('exported')
    if DIGER: M = {k: dotted(t) if t != I_en[k] else t for k, t in M.items()}
    return M


def main():
    if '--restore' in sys.argv: return copy(BK)
    M = load()
    shutil.rmtree(OUT, ignore_errors=True); crcs = {}
    for name, path in bundles():
        raw = open(path, 'rb').read(); b = Bundle(raw); a = Asset(b.files[0][2]); new = {}
        for i, t in textassets(raw):
            fn = name.replace('/', '__').replace('.', 'main') + f'.{i}'
            s = '\ufeff' + ''.join(f'{k};{M.get((fn, k), v)}\r\n' for k, v in lines(t))
            if not t.endswith('\r\n'): s = s[:-2]
            d = a.obj(i); n, = struct.unpack('<i', d[:4]); p = (4 + n + 3) & ~3; x = s.encode('utf-8')
            new[i] = d[:p] + struct.pack('<i', len(x)) + x + bytes(-len(x) % 4)
        out, crc = write_bundle(b, [(b.files[0][0], b.files[0][1], repack_asset(a, new))])
        chk = Asset(Bundle(out).files[0][2])
        assert all(chk.obj(i) == new.get(i, a.obj(i)) for i in range(len(a.objs)))
        rel = 'localization/' + ('' if name == '.' else name + '/') + 'en-us'; put(rel, out); crcs[rel] = crc
    crcs['fonts/base'] = fontpatch.main(OUT)
    for j in ('localization.json', 'fonts.json'):
        s = open(os.path.join(BK, j), 'rb').read().decode('utf-8')
        for rel, c in crcs.items():
            s, n = re.subn(r'("Path": "%s",\s*"FileType": \d+,\s*"CRC": )\d+' % re.escape(rel), r'\g<1>%d' % c, s)
            assert n == (rel.split('/')[0] == j[:-5]), (rel, j, n)
        json.loads(s.lstrip('\ufeff')); put(j, s.encode('utf-8'))
    raw = open(os.path.join(BK, 'data_definitions'), 'rb').read(); n = 'Localization/en-us.csv'
    d = zipfile.ZipFile(os.path.join(BK, 'data_definitions')).read(n).decode('utf-8')
    raw = rezip(raw, n, ('\ufeff' + ''.join(f'{k};{M.get(("cards", k), v)}\r\n' for k, v in lines(d))).encode('utf-8'))
    put('data_definitions', raw); assert zipfile.ZipFile(os.path.join(OUT, 'data_definitions')).testzip() is None
    print('built', len(crcs) + 3, 'files')
    if '--install' in sys.argv: copy(OUT)


if __name__ == '__main__': main()
