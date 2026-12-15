"""Stage 5 (OURS): file-system prose inside held archives (not ESP, not
binary): README / doc / manual / install / text members with lines that
name volumes, FDD/floppy, MT/cassette, file labels, protection or
permissions, backup, or a SIMPOS file class.  Prints the members ranked
by hit lines, with the first hit line numbers, to OUT/prose.tsv.
    python3 -I prose.py OUTDIR
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 5))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(PIM, 'asm', 'simpos_census'))
import heldread  # noqa: E402
import esplex  # noqa: E402
import espscan  # noqa: E402

OUT = sys.argv[1]
WORDS = re.compile(
    r'(\bvolumes?\b|\bfdd\b|floppy|magnetic[ _-]?tape|(?-i:\bC?MT\b)|cartridge|file[ _-]?label|volume[ _-]?label|'
    r'protection|permission|access[ _]right|\bbackup\b|back[ _-]up|dismount|\bmount\b|'
    r'fdd_volume|binary_file|standard_(input|output|io)_file|file_utility|permanent_directory|'
    r'logical[ _]name|ボリューム|フロッピ|磁気テープ|カートリッジ|バックアップ|保護|アクセス権|ボリュームラベル|マウント)', re.I)
DOCNAME = re.compile(r'(readme|read\.me|\.doc(\.\d+)?$|\.txt(\.\d+)?$|\.man$|\.tex$|\.j$|manual|install|memo|'
                     r'notes?$|/docs?/|/man/|\.mss$|\.hlp$|help)', re.I)
rows = []
for rel, files in heldread.iter_sources():
    if rel.startswith(('plain:ifs/_catalogue', 'plain:ifs/newsletter', 'plain:ifs/contract-research')) \
            or rel.startswith('icot-other/pub/contest'):
        continue
    for m in sorted(files):
        raw = files[m]
        if m == '__ERROR__' or espscan.is_binary(raw) or len(raw) > 2_000_000:
            continue
        if not DOCNAME.search(m):
            continue
        text, _enc = esplex.decode(raw)
        if espscan.CLASSRE.search(text):
            continue
        hits = [i for i, ln in enumerate(text.split('\n'), 1) if WORDS.search(ln)]
        if hits:
            words = sorted({w.group(0).lower() for ln in text.split('\n') for w in WORDS.finditer(ln)})
            rows.append((len(hits), rel, m, ','.join(map(str, hits[:25])), ' '.join(words[:12])))
rows.sort(key=lambda r: -r[0])
with open(os.path.join(OUT, 'prose.tsv'), 'w') as f:
    f.write('hit_lines\tarchive\tmember\tfirst_lines\twords\n')
    for r in rows:
        f.write('\t'.join(map(str, r)) + '\n')
print(len(rows))
