"""Stage 1 (OURS): sweep every held archive in memory; keep
 - ESP members by content (espscan.CLASSRE, or named .esp/.es, non-binary)
 - compiled package members (.ptf/.pak)
 - prose members mentioning file-system words
into OUT/esp.pkl (texts, deduped by sha), OUT/inventory.tsv, OUT/prose.tsv.
    python3 -I inventory.py OUTDIR
"""
import collections
import hashlib
import os
import pickle
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
PIM = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 5))
sys.path.insert(0, os.path.join(PIM, 'asm', 'simpos_census'))
import heldread  # noqa: E402
import esplex  # noqa: E402
import espscan  # noqa: E402

OUT = sys.argv[1]
PROSE_NAME = re.compile(r'(readme|\.doc$|\.txt$|\.man$|\.tex$|\.j$|manual|install|\.me$|memo|notes?$|/doc/|/man/)', re.I)
PROSE_WORDS = re.compile(
    r'(volume|\bfdd\b|floppy|magnetic[ _-]?tape|\bMT\b|file[ _-]?label|protection|permission|'
    r'\bbackup\b|back[ _-]up|logical[ _]name|directory|pathname|ボリューム|フロッピ|磁気テープ|バックアップ|ディレクトリ|保護|パス名)',
    re.I)

esp = {}            # sha -> text
sites = collections.defaultdict(list)   # sha -> [(archive, member)]
inv = []
prose = []
ptf = []
for rel, files in heldread.iter_sources():
    if '__ERROR__' in files:
        inv.append((rel, 'ERROR', files['__ERROR__'].decode()))
        continue
    nesp = 0
    for m in sorted(files):
        raw = files[m]
        low = m.lower()
        if low.endswith(('.ptf', '.pak')):
            ptf.append((rel, m, len(raw), hashlib.sha256(raw).hexdigest()[:12]))
            continue
        if espscan.is_binary(raw) or len(raw) > 4_000_000:
            continue
        named = low.endswith(('.esp', '.es'))
        text, enc = esplex.decode(raw)
        if named or espscan.CLASSRE.search(text):
            h = hashlib.sha256(raw).hexdigest()
            esp[h] = text
            sites[h].append((rel, m))
            nesp += 1
            continue
        if PROSE_NAME.search(m) or low.endswith(('readme', 'read.me')):
            hits = []
            for i, line in enumerate(text.split('\n'), 1):
                if PROSE_WORDS.search(line):
                    hits.append(i)
            if hits:
                prose.append((rel, m, len(hits), ','.join(map(str, hits[:40]))))
    inv.append((rel, 'ok', '%d members, %d esp' % (len(files), nesp)))
    print(rel, len(files), nesp, file=sys.stderr)

with open(os.path.join(OUT, 'esp.pkl'), 'wb') as f:
    pickle.dump(dict(esp=esp, sites=dict(sites)), f)
with open(os.path.join(OUT, 'inventory.tsv'), 'w') as f:
    for r in inv:
        f.write('\t'.join(r) + '\n')
with open(os.path.join(OUT, 'prose.tsv'), 'w') as f:
    for r in prose:
        f.write('\t'.join(map(str, r)) + '\n')
with open(os.path.join(OUT, 'ptf_members.tsv'), 'w') as f:
    for r in ptf:
        f.write('\t'.join(map(str, r)) + '\n')
print('esp unique files', len(esp), 'esp sites', sum(len(v) for v in sites.values()),
      'prose', len(prose), 'ptf', len(ptf))
