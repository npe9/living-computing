# Census of held :putl/1,2 uses.  For each ESP file (line-initial `class NAME has`),
# split into depth-0 ';' items, list the `:sel(` calls in order with receiver text,
# and for each putl write a TSV row: file line arity recv arg prev_sel prev_arg next_sel next_arg
import os, re, sys, json
root = sys.argv[1]
OUT = ('putl','putt','putb','putc','putf','gett','getl','getc','getb','read','write','write_line','put_line','clear','tab','putl')
def lex(s):
    """yield (kind, text, pos) for strings, chars, comments removed"""
    i = 0; n = len(s); toks = []
    while i < n:
        c = s[i]
        if c == '%':
            j = s.find('\n', i); i = n if j < 0 else j; continue
        if c == '/' and s.startswith('/*', i):
            j = s.find('*/', i+2); i = n if j < 0 else j+2; continue
        if c == '"':
            j = i+1; buf = []
            while j < n:
                if s[j] == '"':
                    if j+1 < n and s[j+1] == '"': buf.append('"'); j += 2; continue
                    break
                buf.append(s[j]); j += 1
            toks.append(('str', ''.join(buf), i)); i = j+1; continue
        if c == "'":
            j = s.find("'", i+1); j = n if j < 0 else j
            toks.append(('atom', s[i:j+1], i)); i = j+1; continue
        if c == '#' and s.startswith('#"', i):
            j = s.find('"', i+2); toks.append(('chr', s[i:j+1], i)); i = j+1; continue
        if c.isspace(): i += 1; continue
        m = re.match(r'[A-Za-z_0-9$]+', s[i:i+80])
        if m: toks.append(('id', m.group(0), i)); i += len(m.group(0)); continue
        toks.append(('p', c, i)); i += 1
    return toks
def items(toks):
    cur = []; depth = 0
    for t in toks:
        if t[0] == 'p' and t[1] in '([{': depth += 1
        if t[0] == 'p' and t[1] in ')]}': depth = max(0, depth-1)
        if t[0] == 'p' and t[1] == ';' and depth == 0:
            yield cur; cur = []; continue
        cur.append(t)
    if cur: yield cur
def text(ts):
    out = []
    for k, v, _ in ts:
        out.append('"%s"' % v if k == 'str' else v)
    return ''.join(out)
def calls(it):
    res = []
    for i in range(len(it)-2):
        if it[i][0]=='p' and it[i][1]==':' and it[i+1][0]=='id' and it[i+2][0]=='p' and it[i+2][1]=='(':
            # head? (first token of item)  record anyway with flag
            j = i+3; depth = 1; args = []; cur = []
            while j < len(it) and depth:
                t = it[j]
                if t[0]=='p' and t[1] in '([{': depth += 1
                if t[0]=='p' and t[1] in ')]}':
                    depth -= 1
                    if depth == 0: break
                if t[0]=='p' and t[1]==',' and depth == 1: args.append(cur); cur = []
                else: cur.append(t)
                j += 1
            args.append(cur)
            # head if the ':' is the first token of the item or preceded by before/after
            head = (i == 0) or (i <= 2 and it[0][1] in ('before','after','instance','local'))
            res.append(dict(sel=it[i+1][1], pos=it[i][2], args=args, head=head))
    return res
rows = []
for dp, dn, fn in os.walk(root):
    for f in sorted(fn):
        p = os.path.join(dp, f)
        s = open(p, encoding='utf-8', errors='replace').read()
        if not re.search(r'(?m)^\s*(class|macro_bank)\s+\S+\s+(has|with_macro)', s): continue
        if ':putl(' not in s.replace(' ', ''): continue
        lines = [0] + [m.start() for m in re.finditer('\n', s)]
        import bisect
        ln = lambda pos: bisect.bisect_right(lines, pos)
        for it in items(lex(s)):
            cs = calls(it)
            body = [c for c in cs if not c['head']]
            for k, c in enumerate(body):
                if c['sel'] != 'putl' or len(c['args']) > 2: continue
                recv = text(c['args'][0]); arg = text(c['args'][1]) if len(c['args']) == 2 else ''
                prev = next((b for b in reversed(body[:k]) if b['args'] and text(b['args'][0]) == recv), None)
                nxt = next((b for b in body[k+1:] if b['args'] and text(b['args'][0]) == recv), None)
                def fmt(b):
                    if not b: return ('', '')
                    return (b['sel'] + '/' + str(len(b['args'])), text(b['args'][1]) if len(b['args']) > 1 else '')
                pv, na = fmt(prev), fmt(nxt)
                rows.append([os.path.relpath(p, root), str(ln(c['pos'])), str(len(c['args'])), recv, arg, pv[0], pv[1][:60], na[0], na[1][:60]])
w = open(sys.argv[2], 'w')
w.write('\t'.join(['file','line','arity','recv','arg','prev','prev_arg','next','next_arg']) + '\n')
for r in rows: w.write('\t'.join(x.replace('\t',' ').replace('\n','\\n') for x in r) + '\n')
print(len(rows), 'putl uses;', sum(1 for r in rows if r[2]=='2'), 'putl/2')
