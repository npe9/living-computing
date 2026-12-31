"""The sample programs of the PIMOS 2.5 primer (manuals/pimos/primer25.tex.Z,
J. Feldman's "A Primer for PIMOS"), as files: OURS, the slicer only.

files(archive) -> {NAME.kl1: bytes}, one per module the primer prints in a
verbatim block, the block's text as printed: the lines between
\\begin{verbatim} and \\end{verbatim} that hold `:- module NAME.`, the
primer's 8-column indent taken off, blank lines at either end dropped.
A module printed twice (sample10, 2262: a numbered listing) is taken at
its first block.  Nothing is corrected: sample2's first clause lacks its
full stop as printed (primer25.tex 683); ifs_rows_uncovered.py's
primer_sample2_mended row adds it as a `mend` (OURS).
"""
import re

PRIMER = 'primer25.tex'
INDENT = 8


def blocks(text):
    """(line number of \\begin{verbatim}, [lines]) of every verbatim block"""
    out, cur, at = [], None, 0
    for i, ln in enumerate(text.split('\n'), 1):
        if ln.strip() == r'\begin{verbatim}':
            cur, at = [], i
        elif ln.strip() == r'\end{verbatim}' and cur is not None:
            out.append((at, cur))
            cur = None
        elif cur is not None:
            cur.append(ln)
    return out


def modules(text):
    """{module: (begin line, file text)} in the primer's order"""
    out = {}
    for at, lines in blocks(text):
        mods = [m.group(1) for m in (re.match(r'\s*:- module ([a-z_0-9]+)\.', ln) for ln in lines) if m]
        if len(mods) != 1 or mods[0] in out:
            continue
        body = [ln[INDENT:] if ln[:INDENT].strip() == '' else ln.lstrip() for ln in lines]
        while body and not body[0].strip():
            body.pop(0)
        while body and not body[-1].strip():
            body.pop()
        out[mods[0]] = (at, '\n'.join(body) + '\n')
    return out


def files(archive):
    text = archive[PRIMER].decode('latin-1')
    return {m + '.kl1': t.encode('latin-1') for m, (_at, t) in modules(text).items()}


if __name__ == '__main__':
    import os
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'pimm'))
    import ifs_sweep
    mods = modules(ifs_sweep.archive('manuals/pimos/primer25.tex.Z')[PRIMER].decode('latin-1'))
    for m, (at, t) in mods.items():
        print('%-8s %5d %3d lines' % (m, at, t.count('\n')))
