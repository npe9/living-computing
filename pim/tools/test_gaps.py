#!/usr/bin/env python3
"""Tests of tools/gaps.py (docs/gaps.md) and tools/standin_audit.py.  OURS.

    python3 tools/test_gaps.py      (~2 s; in tools/quick_checks.sh)

1. --check passes on the committed docs.
2. Injections, OBSERVED 2026-12-09 (in memory: the source texts the
   generator reads are patched through gaps.read / the audit's method
   list; nothing in the tree changes):
   - a boot register row's producer "none held" -> "the held CSP's
     loader": its type turns BUILD and --check FAILS "STALE docs/gaps.md";
   - the fonts README loses "kanji_28 options": --check FAILS
     "ANCHOR FONT-kanji28";
   - ORDER names a row that does not exist: --check FAILS "ORDER item
     names no row";
   - a spot-checked method's label block changes (its sha1): --check
     FAILS "STALE spot-check row";
   Plus the audit's parsing on a text: a `LABEL:` line wins over the first
   label word; the comment block directly above a head is its label block;
   an overload stacked under it has none (so it takes the "group" label).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gaps  # noqa: E402
import standin_audit as SA  # noqa: E402

fails = 0


def expect(name, cond):
    global fails
    print(('ok   ' if cond else 'FAIL ') + name)
    if not cond:
        fails += 1


def problems():
    return gaps.check_problems()[2]


base = problems()
expect('committed docs pass --check (%s)' % (base or 'none'), base == [])

real_read = gaps.read


def patched(rel_target, f):
    def r(rel):
        t = real_read(rel)
        return f(t) if rel == rel_target else t
    return r


# boot producer reclassified
gaps.read = patched('ref/pu/readme/boot_assumptions.md',
                    lambda t: t.replace('none held; the patch `.com` (`change` 0:32d2)',
                                        "the held CSP's loader"))
p = problems()
gaps.read = real_read
expect('boot row reclassified -> STALE docs/gaps.md', any(x.startswith('STALE docs/gaps.md') for x in p))

# anchor gone
gaps.read = patched('psi/fonts/README.md', lambda t: t.replace('kanji_28 options', 'kanji_28 choices'))
p = problems()
gaps.read = real_read
expect('anchor removed -> ANCHOR FONT-kanji28', any(x.startswith('ANCHOR FONT-kanji28') for x in p))

# ORDER id missing
gaps.ORDER.append(('nothing', ['NO-SUCH-ROW']))
p = problems()
gaps.ORDER.pop()
expect('ORDER names no row -> failure', any('ORDER item names no row: NO-SUCH-ROW' in x for x in p))

# spot-check row stale
real_all = SA.all_methods
spot = SA.spotcheck(real_all())
if spot:
    tgt = (spot[0]['file'], spot[0]['method'])

    def changed():
        ms = real_all()
        for m in ms:
            if (m['file'], m['id']) == tgt:
                m['sha'] = '000000000000'
        return ms
    SA.all_methods = changed
    p = problems()
    SA.all_methods = real_all
    expect('label block changed -> STALE spot-check row', any(x.startswith('STALE spot-check row') for x in p))
else:
    expect('spot-check file present', False)

# label parsing on a text
txt = ['% LABEL: RECONSTRUCTED-FROM-MANUAL (TM-125 p17)', ':a(W) :- true;', ':a(W, X) :- true;',
       '', ':b(W) :- true;']
expect('LABEL line wins', SA.first_label('INTERPOLATED x\n% LABEL: OURS') == 'OURS')
expect('block above a head', SA.comment_block(txt, 1) == [txt[0]])
expect('no block above an overload', SA.comment_block(txt, 2) == [])
expect('a page citation is seen', bool(SA.CITE_RE.search(txt[0])))

print('test_gaps: ' + ('PASS' if not fails else 'FAIL (%d)' % fails))
sys.exit(1 if fails else 0)
