#!/usr/bin/env python3
"""PIMOS's multi-level load balancer on its manual's printed programs.  OURS
driver; run by ref/pdss/test_mllb.py.

HELD: the module multi_level_load_balancer (M. Furuichi, V1.0, 1990), as
IFS voronoi's src/balancer.kl1 (`>pimos>V25B>src_util>parallel1>balancer.kl1.2`);
the same code is in cbcdss and mmi.  It is a PIMOS utility, not a file of IFS
No.74 `ldlib`, whose library (KLIB, 1992) is another one.
PRINTED: TR-796 (Furuichi, August 1992), its manual.  Part I is the stack-
splitting balancer STB, whose module (`stb:create`, a user module stb_solver)
is held nowhere; Part II is this one, MLB.  The N-queens programs: 4.1
sequential (PDF p13-14), 8.2 one level (p25-26), 8.3 two levels (p26-27),
transcribed below.  The manual prints no count; the oracle is that the three
agree, and N-queens' own counts.

PDSS is one processor (current_node gives 0 of 1), so what is tested is the
protocol (processors asked for and given, groups made), not a distribution.
"""
import os
import re
import subprocess
import sys
import tarfile
import io

HERE = os.path.dirname(os.path.abspath(__file__))
ARCHIVE = os.path.join(HERE, '..', '..', 'docs', 'nonlocal', 'ifs', 'kbms-clp', 'pimos', 'voronoi.tar.Z')

# TR-796 PDF p13-14 (4.1) and p25-27 (8.2, 8.3): the printed clauses.  OURS: the
# module names (all are `queens` there), a macro line in 8.2 and 8.3, the driver
# `drv`, and q3, which is 8.3 with the balancer given 16 processors, all the one
# here (create/2, `pes`), so that a group has more than one member
CHECK = '''
check([K|_],K,_,Res) :- true | Res=no.
check([K|_],J,D,Res) :- J=:=K+D | Res=no.
check([K|_],J,D,Res) :- J=:=K-D | Res=no.
otherwise.
check([_|B],J,D,Res) :- true | check(B,J,~(D+1),Res).
check([],_,_,Res) :- true | Res=yes.
'''
SEQ = ''':- module q0.
:- with_macro pimos.
:- public queens/2.
queens(N,R) :- N>0 | merge(R0,R), queens(N,N,[],R0).
queens(N,I,B,R) :- I>0 | next_queen(N,I,N,B,R).
queens(_,0,B,R) :- true | R=[B].
next_queen(N,I,J,B,R) :- J>0 | R={R0,R1}, try(N,I,J,B,R0), next_queen(N,I,~(J-1),B,R1).
next_queen(_,_,0,_,R) :- true | R=[].
try(N,I,J,B,R) :- true | check(B,J,1,Res), if_succeeded(N,I,J,B,R,Res).
if_succeeded(N,I,J,B,R,yes) :- true | queens(N,~(I-1),[J|B],R).
if_succeeded(_,_,_,_,R,no) :- true | R=[].
''' + CHECK
HEAD = '''
:- with_macro pimos.
:- public queens/3.
queens(N,R,D) :- N>0,D>=0 | multi_level_load_balancer:create(%sBL), merge(R0,R), queens(N,N,[],R0,D,BL).
queens(N,I,B,R,D,BL) :- I>0 | next_queen(N,I,N,B,R,D,BL).
queens(_,0,B,R,_,BL) :- true | R=[B],BL=[].
'''
REST = '''
next_queen(N,I,J,B,R,D,BL) :- J>0,D=0 | BL={BL0,BL1}, R={R0,R1}, BL0=[get(Pe)|BL2],
    try_ext(N,I,J,B,R0,D,BL2)@node(Pe), next_queen(N,I,~(J-1),B,R1,D,BL1).
next_queen(N,I,J,B,R,D,BL) :- J>0,D<0 | R={R0,R1}, try(N,I,J,B,R0,D,_), next_queen(N,I,~(J-1),B,R1,D,BL).
next_queen(_,_,0,_,R,D,BL) :- true | R=[],BL=[].
try(N,I,J,B,R,D,BL) :- true | check(B,J,1,Res), if_succeeded(N,I,J,B,R,D,BL,Res).
try_ext(N,I,J,B,R,D,BL) :- true | merge(NewR,R), try(N,I,J,B,NewR,D,BL)@priority($,-100).
if_succeeded(N,I,J,B,R,D,BL,yes) :- true | queens(N,~(I-1),[J|B],R,~(D-1),BL).
if_succeeded(_,_,_,_,R,_,BL,no) :- true | R=[],BL=[].
''' + CHECK
ONE = '''next_queen(N,I,J,B,R,D,BL) :- J>0,D>0 | BL={BL0,BL1}, R={R0,R1}, try(N,I,J,B,R0,D,BL0), next_queen(N,I,~(J-1),B,R1,D,BL1).
'''
MUL = '''next_queen(N,I,J,B,R,D,BL) :- J>0,D>0 | R={R0,R1}, BL=[get(Pe,NewBL)|BL1],
    try_ext(N,I,J,B,R0,D,NewBL)@node(Pe), next_queen(N,I,~(J-1),B,R1,D,BL1).
'''
P = '[pes([0:16])],'
DRIVER = ''':- module drv.
:- with_macro pimos.
:- public go/1.
go(N) :- true | q0:queens(N,A), q1:queens(N,B,1), q2:queens(N,C,1), q3:queens(N,D,1),
   len(A,0,X), len(B,0,Y), len(C,0,Z), len(D,0,W), prt(X,Y,Z,W).
len([],N,R) :- true | R=N.
len([_|T],N,R) :- true | len(T,~(N+1),R).
prt(X,Y,Z,W) :- wait(X),wait(Y),wait(Z),wait(W) | show({X,Y,Z,W}).
show(X) :- display_console(X) | true.
'''
# PDSS takes no notice of @node (a goal thrown to a processor not yet known runs at
# once, OBSERVED: the counts come right with a balancer that never answers), so
# as printed the programs do not test the balancer.  WAITING (OURS) makes each
# thrown goal wait for its processor's number, as one that is really sent must
def waiting(src):
    out, n = re.subn(r'try_ext\(N,I,J,B,R0,D,(\w+)\)@node\(Pe\)', r'sent(Pe,N,I,J,B,R0,D,\1)', src)
    assert n in (1, 2), n
    return out + 'sent(Pe,N,I,J,B,R,D,BL) :- wait(Pe) | try_ext(N,I,J,B,R,D,BL).\n'


SOURCES = {'q0': SEQ, 'q1': ':- module q1.' + HEAD % '' + ONE + REST, 'q2': ':- module q2.' + HEAD % '' + MUL + REST,
           'q3': ':- module q3.' + HEAD % P + MUL + REST, 'drv': DRIVER}


def balancer():
    b = subprocess.run(['gzip', '-dc', ARCHIVE], capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(b)) as t:
        return t.extractfile('src/balancer.kl1').read()


def build():
    r = subprocess.run([os.path.join(HERE, 'modern.sh'), 'native'], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError((r.stdout + r.stderr)[-600:])
    return os.path.join(r.stdout.strip().split('\n')[-1], 'emulator')


def run(work, sizes=(4, 5, 6, 8), edit=lambda s: s, wait=True):
    """compile the modules in WORK, run each size -> [(4.1, 8.2, 8.3, 8.3 on 16)]; None: no answer"""
    emu = build()
    files = dict(SOURCES, bal=edit(balancer().decode('latin1')))
    if wait:
        files.update({n: waiting(files[n]) for n in ('q1', 'q2', 'q3')})
    for n, src in files.items():
        with open(os.path.join(work, n + '.kl1'), 'w', encoding='latin1') as f:
            f.write(src)
        base = os.path.join(work, n)
        r = subprocess.run(['./pdss', 'KL1CMP', '+t'], cwd=emu, capture_output=True, text=True, errors='replace', timeout=120,
                           input="no.\n3.\n'%s.kl1'.\n'%s.asm'.\n" % (base, base))
        if 'success' not in r.stdout:
            raise RuntimeError('%s does not compile: %s' % (n, r.stdout[-400:]))
        r = subprocess.run([os.path.join(emu, 'pdssasm'), n], cwd=work, capture_output=True, text=True, timeout=60, input='')
        if ' OK' not in r.stdout:
            raise RuntimeError('%s does not assemble: %s' % (n, r.stdout[-400:]))
    out = []
    for size in sizes:              # a run each: a deadlock ends only its own
        cmds = ["load('%s')." % os.path.join(work, n) for n in files] + ['drv:go(%d).' % size, 'halt.']
        r = subprocess.run(['./pdss'], cwd=emu, capture_output=True, text=True, errors='replace', timeout=100,
                           input='\n'.join(cmds) + '\n')
        m = re.search(r'\{(\d+),(\d+),(\d+),(\d+)\}', r.stdout)
        out.append(tuple(map(int, m.groups())) if m else None)
    return out


if __name__ == '__main__':
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        for n, got in zip((4, 5, 6, 8), run(d)):
            print('%d queens: 4.1, 8.2, 8.3, 8.3 on 16 give %s' % (n, got))
    sys.exit(0)
