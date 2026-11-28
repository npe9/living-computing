"""Scan the AITEC contract-research projects held under
docs/nonlocal/ifs/contract-research/ (docs/apps_plan.md section 7): one line
per project, the platform words its README/INSTALL name and the member
counts by extension (nested .tgz one level deep).  Reading only.

    python3 -I ref/pimm/cr_scan.py docs/nonlocal/ifs/contract-research
"""
import os, sys, tarfile, gzip, subprocess, io, re, collections
root = sys.argv[1]
KEYS = ['pimos','klic','pim/m','multi-psi','simpos','esp','prolog','c++','java','sicstus','gnu c']
for yr in sorted(os.listdir(root)):
    if yr.endswith('_report') or not os.path.isdir(os.path.join(root,yr)): continue
    for d in sorted(os.listdir(os.path.join(root, yr))):
        p = os.path.join(root, yr, d); txt = b''
        if not os.path.isdir(p): continue
        exts = collections.Counter(); arch = []
        for f in os.listdir(p):
            fp = os.path.join(p, f)
            if f.lower().startswith(('readme','install')): txt += open(fp,'rb').read()
            elif f.endswith(('.tgz','.tar.gz','.Z','.gz')):
                arch.append(f)
                try:
                    data = open(fp,'rb').read()
                    if data[:2] == b'\x1f\x9d': data = subprocess.run(['uncompress','-c',fp],capture_output=True).stdout
                    else: data = gzip.decompress(data)
                    def walk(b, depth=0):
                        try: t = tarfile.open(fileobj=io.BytesIO(b))
                        except Exception: return
                        for m in t.getmembers():
                            n = m.name.lower()
                            if n.endswith(('.tgz','.tar.gz')) and depth < 2 and m.isfile():
                                try: walk(gzip.decompress(t.extractfile(m).read()), depth+1)
                                except Exception: pass
                            e = n.rsplit('.',1)[-1] if '.' in os.path.basename(n) else ''
                            if e in ('kl1','esp','sav','c','pl','java','cc','h','mac','exe','kbn'): exts[e]+=1
                    walk(data)
                except Exception as ex: exts['ERR']+=1
        low = txt.decode('latin-1').lower()
        tags = [k for k in KEYS if re.search(r'\b'+re.escape(k)+r'\b', low)]
        title = ''
        for enc in ('README.eng','README.e','README'):
            q = os.path.join(p, enc)
            if os.path.exists(q):
                lines = [l.strip() for l in open(q,'rb').read().decode('latin-1').splitlines() if l.strip()]
                title = ' '.join(lines[:2])[:70]; break
        print(f"{yr}/{d} | {','.join(tags)} | {' '.join(f'{k}:{v}' for k,v in sorted(exts.items()))} | {title}")
