"""Check that every "% src: path:line" comment in a .tex file names an existing
file and line range. Usage (from pim/): python3 -I docs/paper/check_src.py . docs/paper/recreation.tex
It does not check that the cited line holds the number; read the line for that."""
import re,sys,os
root=sys.argv[1]; tex=open(sys.argv[2]).read()
bad=0; n=0
for m in re.finditer(r'([A-Za-z0-9_./-]+\.(?:md|tex|py|sh)):([0-9][0-9,\- ]*)', tex):
    path,lines=m.group(1),m.group(2)
    f=os.path.join(root,path) if not path.startswith('AGENTS') else os.path.join(root,'..',path)
    if not os.path.exists(f): print('MISSING FILE',path); bad+=1; continue
    L=open(f,encoding='utf-8',errors='replace').read().split('\n')
    for part in re.split(r'[, ]+',lines.strip()):
        if not part: continue
        a=int(part.split('-')[0]); b=int(part.split('-')[-1] or a)
        n+=1
        if b>len(L) or a<1: print('OUT OF RANGE',path,part,len(L)); bad+=1
print(n,'cites,',bad,'bad')
