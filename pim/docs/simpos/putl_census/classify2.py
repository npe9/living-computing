# Second pass: per distinct context, a class:
#  buffer     receiver is a standard_io_buffer (created as one in the file, or reset/1 on it): term conversion, neutral
#  empty      putl(W,"") : neutral
#  label      next same-receiver write is putt/putb/putc/putf/gett/getl and the string ends in a label/prompt mark (: = > ? space), fits newline-first
#  prompt     next is getl/gett/getc/read (string with no such mark): neutral (weak first)
#  join_next  next is putt/putb/putc/putf: string and the next write share a line only under newline-first -> REVIEW
#  join_prev  prev same-receiver write is putt/putb/putc/putf (not ending in a newline): -> REVIEW
#  neutral    otherwise (putl next to putl, or nothing)
import csv, sys, re, collections, os
rows = list(csv.DictReader(open(sys.argv[1]), delimiter='\t', quoting=csv.QUOTE_NONE))
src = sys.argv[2]
bufvars = {}
def bufs(f):
    if f not in bufvars:
        s = open(os.path.join(src, f), encoding='utf-8', errors='replace').read()
        v = set(re.findall(r':create\(\s*#\s*standard_io_buffer\s*,(?:[^,()]*,)?\s*([A-Z_][A-Za-z0-9_]*)\s*\)', s))
        v |= set(re.findall(r':reset\(\s*([A-Z_][A-Za-z0-9_!]*)\s*\)', s))
        bufvars[f] = v
    return bufvars[f]
WR = {'putt/2','putt/4','putb/3','putc/2','putf/2','putf/3'}
RD = {'gett/2','gett/4','getl/2','getc/2','read/2','getb/3'}
seen = set(); out = []
for r in rows:
    if r['arity'] != '2': continue
    g = 'CESP' if ('/cesp/' in r['file'] or '/unix/' in r['file']) else 'SIMPOS'
    k = (r['file'], r['recv'], r['arg'], r['prev'], r['prev_arg'], r['next'], r['next_arg'])
    if k in seen: continue
    seen.add(k)
    a = r['arg']
    s = a[1:-1] if a.startswith('"') else (a[8:-1] if a.startswith('string#"') else None)
    if r['recv'] in bufs(r['file']) or r['next_arg'] in ('". "', '"."', '#"."'): c = 'buffer'
    elif s == '': c = 'empty'
    elif r['next'] in WR | RD and s is not None and re.search(r'[:=>?：＝＞？\s(\[,{]$', s) and not (r['next'].startswith('putf') and r['next_arg'].startswith('"\\n')): c = 'label'
    elif r['next'] in RD: c = 'prompt'
    elif r['next'] in WR and not (r['next'].startswith('putf') and r['next_arg'].startswith('"\\n')) and not r['next_arg'] in ('key#lf',): c = 'join_next'
    elif r['prev'] in WR and r['prev_arg'] not in ('key#lf',) and not re.search(r'\\n"$', r['prev_arg']): c = 'join_prev'
    else: c = 'neutral'
    r['class'] = c; r['grp'] = g; out.append(r)
cnt = collections.Counter((r['grp'], r['class']) for r in out)
for k in sorted(cnt): print(k, cnt[k])
w = csv.DictWriter(open(sys.argv[3], 'w'), fieldnames=list(out[0].keys()), delimiter='\t', quoting=csv.QUOTE_NONE, escapechar='\\')
w.writeheader(); [w.writerow(r) for r in out]
