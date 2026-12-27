"""Back up the originals and export every en-us string to source_en\\<bundle>.tsv (key<TAB>text)."""
import os, re, shutil, struct, collections, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ubundle import Bundle, Asset

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SA = os.path.join(os.path.dirname(ROOT), 'Thronebreaker_Data', 'StreamingAssets')
BK = os.path.join(ROOT, 'backup')
SRC = os.path.join(ROOT, 'source_en')


def textassets(raw):
    b = Bundle(raw); a = Asset(b.files[0][2]); r = []
    for i, o in enumerate(a.objs):
        if o[3] != 49: continue
        d = a.obj(i); n, = struct.unpack('<i', d[:4]); p = (4 + n + 3) & ~3
        l, = struct.unpack('<i', d[p:p+4])
        r.append((i, d[p+4:p+4+l].decode('utf-8')))
    return r


def lines(t):
    """-> [(key, text)]; key is None for lines that do not look like key;text"""
    out = []
    for ln in t.lstrip('\ufeff').split('\r\n'):
        if not ln: continue
        k, s, v = ln.partition(';')
        out.append((k, v) if s else (None, ln))
    return out


def bundles():
    base = os.path.join(BK, 'localization')
    for d, _, fs in os.walk(base):
        if 'en-us' in fs:
            f = os.path.join(d, 'en-us')
            yield os.path.relpath(d, base).replace('\\', '/'), f


if __name__ == '__main__':
    for rel in ['localization.json', 'fonts.json', 'fonts/base', 'data_definitions']:
        t = os.path.join(BK, rel); os.makedirs(os.path.dirname(t), exist_ok=True)
        if not os.path.exists(t): shutil.copy2(os.path.join(SA, rel), t)
    for d, _, fs in os.walk(os.path.join(SA, 'localization')):
        if 'en-us' in fs:
            t = os.path.join(BK, os.path.relpath(d, SA), 'en-us'); os.makedirs(os.path.dirname(t), exist_ok=True)
            if not os.path.exists(t): shutil.copy2(os.path.join(d, 'en-us'), t)
    os.makedirs(SRC, exist_ok=True)
    tot = words = chars = 0; uniq = set(); odd = []; grp = collections.Counter(); tags = collections.Counter(); size = []
    for name, f in bundles():
        for i, t in textassets(open(f, 'rb').read()):
            L = lines(t); fn = name.replace('/', '__').replace('.', 'main') + f'.{i}.tsv'
            with open(os.path.join(SRC, fn), 'w', encoding='utf-8', newline='\n') as h:
                for k, v in L:
                    if k is None or '\t' in v or '\n' in v or '\r' in v: odd.append((fn, k, v[:80]))
                    h.write(f'{k}\t{v}\n')
                    tot += 1; w = len(v.split()); grp[fn.split('__')[0]] += w
                    if v not in uniq: uniq.add(v); words += w; chars += len(v)
                    tags.update(re.findall(r'<[^>]*>|\{[^}]*\}|\[[^\]]*\]|\\.|%\w', v))
            size.append((sum(len(v.split()) for _, v in L), len(L), fn))
    print('lines', tot, 'unique', len(uniq), 'words', words, 'chars', chars)
    print(grp); print('odd', len(odd), odd[:10]); print(len(tags), tags.most_common(70))
    print(sorted(size)[-15:])
