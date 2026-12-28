#!/usr/bin/env python3
"""Fetch ICOT TR/TM PDFs that are not on disk, from the AIST-hosted archive.

Run it on a machine that can reach www.airc.aist.go.jp (the cloud sessions
cannot, 2026-12-27).  Standard library only.

  python3 -I tools/fetch_trtm.py --dry-run     what the priority list needs
  python3 -I tools/fetch_trtm.py               fetch the priority list
  python3 -I tools/fetch_trtm.py --all         fetch every linked report
  python3 -I tools/fetch_trtm.py TM-078 TR-886 fetch these

The priority list is the table in docs/acquisition_ask_list.md section 6, in
its order.  A number is fetched only if lit/trtm/{TR,TM}list.html links it and
no PDF of it is under docs/nonlocal.  One request at a time, --delay seconds
apart.  A file is kept only if it starts with %PDF and ends with an %%EOF;
it is written under a temporary name and renamed.  Each file kept adds a line
to lit/SOURCES.tsv and lit/SHA256SUMS, so a stopped run can be started again.
Nothing is staged or committed.
"""
import argparse
import hashlib
import os
import re
import sys
import time
import urllib.request

PIM = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'https://www.airc.aist.go.jp/aitec-icot/ICOT/Museum/TRTM'


def linked(nonlocal_dir):
    out = []
    for k in ('TR', 'TM'):
        path = os.path.join(nonlocal_dir, 'lit', 'trtm', k + 'list.html')
        with open(path, encoding='utf-8', errors='replace') as f:
            nums = re.findall(k + r'pdf/' + k.lower() + r'(\d{4})\.pdf', f.read())
        out += [(k, int(n)) for n in dict.fromkeys(nums)]
    return out


def held(nonlocal_dir):
    out = set()
    for _, _, files in os.walk(nonlocal_dir):
        for name in files:
            m = re.match(r'(tr|tm)-?0*(\d+)\.pdf$', name.lower())
            if m:
                out.add((m[1].upper(), int(m[2])))
    return out


def reports(text):
    """'TM-078, 090; TR-200' -> [('TM', 78), ('TM', 90), ('TR', 200)]"""
    return [(k, int(n)) for k, nums in re.findall(r'(TR|TM)-(\d+(?:, *\d+)*)', text)
            for n in re.findall(r'\d+', nums)]


def priority(ask_list):
    with open(ask_list, encoding='utf-8') as f:
        sec = f.read().split('\n## 6. ', 1)[1].split('**On paper only', 1)[0]
    rows = [l.split('|')[2] for l in sec.split('\n') if re.match(r'\| \d+ \|', l)]
    return list(dict.fromkeys(r for row in rows for r in reports(row)))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('report', nargs='*', help='for example TM-078')
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--delay', type=float, default=2.0)
    ap.add_argument('--timeout', type=float, default=120, help='seconds per file (the uedalab.jp mirror sends ~9 KB/s)')
    ap.add_argument('--base', default=BASE, help='archive root; the AIST host refused all requests on 2026-12-27, use https://www.uedalab.jp/AITEC_ICOT_ARCHIVES/ICOT/Museum/TRTM')
    ap.add_argument('--root', default=PIM, help=argparse.SUPPRESS)
    a = ap.parse_args()
    nl = os.path.join(a.root, 'docs', 'nonlocal')
    lit = os.path.join(nl, 'lit')
    links = linked(nl)
    if a.report:
        want = []
        for r in a.report:
            got = reports(r.upper())
            if not got:
                ap.error('not a report number: ' + r)
            want += got
    elif a.all:
        want = links
    else:
        want = priority(os.path.join(a.root, 'docs', 'acquisition_ask_list.md'))
    have, known = held(nl), set(links)
    for r in want:
        if r not in known:
            print('%s-%03d: not linked by the archive, skipped' % r)
    todo = [r for r in want if r in known and r not in have]
    print('%d wanted, %d to fetch' % (len(want), len(todo)))
    if a.dry_run:
        print(' '.join('%s-%03d' % r for r in todo))
        return 0
    failed = []
    for i, (k, n) in enumerate(todo):
        if i:
            time.sleep(a.delay)
        rel = 'trtm/%s%04d.pdf' % (k.lower(), n)
        url = '%s/%s/%spdf/%s' % (a.base, k, k, os.path.basename(rel))
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=a.timeout) as resp:
                data = resp.read()
            if not data.startswith(b'%PDF') or b'%%EOF' not in data[-2048:]:
                raise ValueError('not a whole PDF (%d bytes)' % len(data))
        except Exception as e:
            failed.append('%s-%03d' % (k, n))
            print('[%d/%d] FAIL %s: %s' % (i + 1, len(todo), rel, e), flush=True)
            continue
        dst = os.path.join(lit, rel)
        with open(dst + '.part', 'wb') as f:
            f.write(data)
        os.replace(dst + '.part', dst)
        sha = hashlib.sha256(data).hexdigest()
        with open(os.path.join(lit, 'SOURCES.tsv'), 'a') as f:
            f.write('%s\t%d\t%s\tPDF\t%s\tHTTP 200 (fetched %s, fetch_trtm.py)\n'
                    % (rel, len(data), sha, url, time.strftime('%Y-%m-%d')))
        with open(os.path.join(lit, 'SHA256SUMS'), 'a') as f:
            f.write('%s  %s\n' % (sha, rel))
        print('[%d/%d] %s %d bytes' % (i + 1, len(todo), rel, len(data)), flush=True)
    if failed:
        print('failed: ' + ' '.join(failed))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
