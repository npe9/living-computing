"""Stage 2 (OURS): every send in the held ESP (OUT/esp.pkl from
inventory.py), typed by asm/simpos_census/espscan.py's Analyzer (read-only
import; its clause-local typing: #C receivers, `slot is C`, X = #C,
create*/new results), with ONE extension: a class send to a file-family
class whose selector is a constructor (CTOR below) binds its single fresh
variable argument to an instance of that class (INFERENCE, labelled
'ctor-bound' in how).  One Program per archive (as the census did).
Writes OUT/esp_sends.jsonl, one row per send (all classes, all sends).
    python3 -I esp_sends.py OUTDIR
"""
import collections
import io
import json
import os
import pickle
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 5))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(PIM, 'asm', 'simpos_census'))
import esplex  # noqa: E402
import espscan  # noqa: E402
from fsclasses import is_fs_class  # noqa: E402

OUT = sys.argv[1]
CTOR = re.compile(r'^(create|new|open|make|retrieve|parent_directory$|directory$|root$|home|current|default|get_file|file$)')


class CtorSet:
    def __contains__(self, k):
        cname, nm, ar = k
        return (cname, nm, ar) == ('time', 'now', 2) or (is_fs_class(cname) and bool(CTOR.match(nm)))


espscan.INSTANCE_RESULT = CtorSet()


# a directory retrieve* returns whatever object is at the path (a file, a
# directory, a volume): its result is typed 'retrieved(directory)', not
# directory (OURS reading of the held uses, e.g. celplace DRIVERs.esp:149-156)
_orig_send = espscan.Analyzer.send


def _send(self, cls, section, m, rel, env, seen, record, line):
    before = set(env)
    _orig_send(self, cls, section, m, rel, env, seen, record, line)
    nm = m[1] if m[0] in ('atom', 'cmp') else ''
    if nm.startswith('retrieve'):
        for k in set(env) - before:
            v = env[k]
            if v[0] == 'inst' and v[1] == 'directory':
                env[k] = ('inst', 'retrieved(directory)', v[2])


espscan.Analyzer.send = _send

d = pickle.load(open(os.path.join(OUT, 'esp.pkl'), 'rb'))
esp, sites = d['esp'], d['sites']
by_arch = collections.defaultdict(dict)   # archive -> {member: text}
for h, lst in sites.items():
    for arch, mem in lst:
        by_arch[arch][mem] = esp[h]
memsha = {}
for h, lst in sites.items():
    for arch, mem in lst:
        memsha[(arch, mem)] = h

VFS = {}
_real_open = open


def vopen(p, mode='r'):
    if p in VFS:
        return io.BytesIO(VFS[p])
    return _real_open(p, mode)


espscan.open = vopen


def scan(arch, members):
    prog = espscan.Program(arch, [])
    prog.allfiles = [(m, m) for m in sorted(members)]
    VFS.clear()
    for m, t in members.items():
        VFS[m] = t.encode('utf-8')
    texts = [(m, members[m]) for m in sorted(members)]
    union = []
    for m, text in texts:
        union += [o for o in espscan.ops_from_text(text) if o[0] == 'add']
    parsed = []
    for m, text in texts:
        segs, nerr, _ops = espscan.parse_file(prog, m, text, [])
        if nerr and union:
            segs2, nerr2, _ = espscan.parse_file(prog, m, text, union)
            if nerr2 < nerr:
                segs, nerr = segs2, nerr2
        prog.stats['parse_failed_items'] += nerr
        parsed.append((m, segs))
    espscan.collect_classes(prog, parsed)
    an = espscan.Analyzer(prog)
    for _ in range(3):
        for cn, info in list(prog.classes.items()):
            an.run_class(cn, info, False)
    for cn, info in list(prog.classes.items()):
        an.run_class(cn, info, True)
    return prog


def main():
  with _real_open(os.path.join(OUT, 'esp_sends.jsonl'), 'w') as f, \
          _real_open(os.path.join(OUT, 'esp_stats.tsv'), 'w') as st:
      for arch in sorted(by_arch):
          try:
              prog = scan(arch, by_arch[arch])
          except Exception as e:  # noqa: BLE001
              st.write('%s\tERROR %r\n' % (arch, e))
              continue
          st.write('%s\tfiles %d\tclasses %d\tsends %d\tparse_failed_items %d\tfallback_items %d\n' % (
              arch, len(by_arch[arch]), len(prog.classes), len(prog.sends),
              prog.stats['parse_failed_items'], prog.stats['fallback_items']))
          user_classes = {cn: info.get('natures', []) for cn, info in prog.classes.items()}
          for s in prog.sends:
              s = dict(s)
              s['archive'] = arch
              s['sha'] = memsha.get((arch, s['file']))
              f.write(json.dumps(s) + '\n')
          # the archive's own classes and natures (to spot user subclasses of file classes)
          for cn, info in prog.classes.items():
              f.write(json.dumps(dict(kind='classdef', archive=arch, cls=cn,
                                      natures=['%s##%s' % (p, n) if p else n for p, n in info['natures']],
                                      file=info['file'], line=info['line'])) + '\n')
          print(arch, len(prog.sends), file=sys.stderr)


import threading
sys.setrecursionlimit(1000000)
threading.stack_size(512*1024*1024)
th = threading.Thread(target=main)
th.start()
th.join()
