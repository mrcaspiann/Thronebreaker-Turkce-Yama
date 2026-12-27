r"""python validate.py bNNN  : checks work\todo\bNNN.tr.tsv against bNNN.tsv and moves both to work\done when valid."""
import os, re, sys, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W = os.path.join(ROOT, 'work')
TAG = re.compile(r'<[^<>]+>|\{[^{}]*\}|\\n')
OK = set('çÇğĞıİöÖşŞüÜâÂîÎûÛ')


def ids():
    return {int(a): (f, k, v) for a, f, k, v in (l.rstrip('\n').split('\t', 3) for l in open(os.path.join(W, 'ids.tsv'), encoding='utf-8'))}


def read(p):
    r = {}
    for l in open(p, encoding='utf-8-sig'):
        l = l.rstrip('\n')
        if not l or l[0] == '@': continue
        a, s, b = l.partition('\t')
        if not s or not a.isdigit(): raise SystemExit(f'bad line: {l[:80]!r}')
        if int(a) in r: raise SystemExit(f'duplicate id {a}')
        r[int(a)] = b
    return r


def check(src, tr, I, chars):
    e = []
    if set(src) - set(tr): e.append(f'missing {sorted(set(src) - set(tr))[:20]}')
    if set(tr) - set(src): e.append(f'extra {sorted(set(tr) - set(src))[:20]}')
    for i in src:
        if i not in tr: continue
        en, t = I[i][2], tr[i]
        a, b = collections.Counter(TAG.findall(en)), collections.Counter(TAG.findall(t))
        if a != b: e.append(f'{i}: tags en-tr={dict(a - b)} tr-en={dict(b - a)}')
        if not t.strip(): e.append(f'{i}: empty')
        bad = {c for c in t if c not in chars and c not in OK}
        if bad: e.append(f'{i}: chars {bad}')
        if re.match(r'\[(choice|[a-z0-9_.]+)\] ', t) and not en.startswith('['): e.append(f'{i}: label left in text')
    return e


if __name__ == '__main__':
    I = ids(); chars = set(''.join(v for _, _, v in I.values())); rc = 0
    for b in sys.argv[1:]:
        s = os.path.join(W, 'todo', b + '.tsv'); t = os.path.join(W, 'todo', b + '.tr.tsv')
        e = check(read(s), read(t), I, chars)
        if e: rc = 1; print(b, len(e), 'ERRORS'); print('\n'.join(e[:60]))
        else:
            for p in (s, t): os.replace(p, os.path.join(W, 'done', os.path.basename(p)))
            print(b, 'OK')
    sys.exit(rc)
