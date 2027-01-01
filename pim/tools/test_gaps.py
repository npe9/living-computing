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
   OBSERVED 2026-12-11 (the census rows; the targets computed from the
   parsed census, so a census change does not break them):
   - the last CENSUS_APPS row loses its first missing class (count fixed):
     --check FAILS "STALE docs/gaps.md";
   - that row's missing count one more than its list: --check FAILS
     "CENSUS esp_census.md <row>: missing (N+1) lists N";
   - psi/windev.py loses CENSUS_FILLS font_13's anchor: --check FAILS
     "CENSUS CENSUS_FILLS class font_13";
   - ORDER names an unknown group `@NOGROUP`: --check FAILS "ORDER item
     names no group";
   - a class two apps need is one row (ids unique);
   OBSERVED 2026-12-12 (the reconstruction survey, docs/reconstruction_survey.md):
   - the graphics tool's grade A -> C: its RCN row turns an NNH ACQUIRE
     row: --check FAILS "STALE docs/gaps.md" and "ORDER item names no row:
     RCN-graphics_tool";
   - the survey loses ASTRON's line: --check FAILS "SURVEY no grade for
     CITED-ONLY row: ASTRON ...";
   - REC-S18's grade B -> C: --check FAILS "SURVEY REC-S18 grade C but
     the register says RECONSTRUCT";
   - S19's verdict recreatable -> not: --check FAILS "SURVEY PSI font
     editor is REC-S19 but the register says ACQUIRE";
   OBSERVED 2026-12-30 (deep sweep phase 2 follow-up; injected into a private
   copy of tools/gaps.py by tools/inject_run.py, all three caught, and the
   failed checks read with the tables emptied in memory): SUBSTRING_ONLY
   emptied -> --check "STALE docs/gaps.md" and the two CLS-as_esp_* checks
   FAIL; PRINTED_BUILTINS emptied -> "STALE docs/gaps.md" and
   "BLT-cut_and_fail_0 named by TR-044" FAIL (BLT-succeed_1 since
   2026-12-31, the cut_and_fail row closed; BLT-bus_reset_0 since the
   census built-ins' kl0 rows closed succeed's); the `done` skip removed ->
   caught (exit 1).
   2027-01-01: DECIDED_STOPS: the committed STATE.md gives no MC-RUN-prio /
   MC-RUN-U3e_ipl row; prio's stop text changed -> its row is back.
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

# census rows (2026-12-11): a class dropped from one census app's list
# (the count fixed too) moves the generated rows; a count that disagrees
# with its list is reported, not mis-parsed; an unknown @group fails
import re  # noqa: E402
APP = gaps.CENSUS_APPS[-1]
MISS = re.compile(r'^- missing \((\d+)\): ([^,\n]+), ', re.M)


def in_section(t, f):
    head, rest = t.split('\n## %s\n' % APP, 1)
    body, sep, tail = rest.partition('\n## ')
    return head + '\n## %s\n' % APP + f(body) + sep + tail


def drop_first(body):   # the first missing class gone, its count fixed
    return MISS.sub(lambda m: '- missing (%d): ' % (int(m.group(1)) - 1), body, count=1)


def bump_count(body):   # the count one more than its list
    return MISS.sub(lambda m: '- missing (%d): %s, ' % (int(m.group(1)) + 1, m.group(2)), body, count=1)


gaps.read = patched('docs/esp_census.md', lambda t: in_section(t, drop_first))
p = problems()
gaps.read = real_read
expect('census class dropped -> STALE docs/gaps.md', any(x.startswith('STALE docs/gaps.md') for x in p))

gaps.read = patched('docs/esp_census.md', lambda t: in_section(t, bump_count))
p = problems()
gaps.read = real_read
expect('census count disagrees with its list -> CENSUS', any(x.startswith('CENSUS esp_census.md %s' % APP) for x in p))

gaps.read = patched('psi/windev.py', lambda t: t.replace('default font_13', 'default font'))
p = problems()
gaps.read = real_read
expect('CENSUS_FILLS anchor gone -> CENSUS', any(x.startswith('CENSUS CENSUS_FILLS class font_13') for x in p))

gaps.ORDER.append(('nothing', ['@NOGROUP']))
p = problems()
gaps.ORDER.pop()
expect('ORDER names no group -> failure', any('ORDER item names no group: @NOGROUP' in x for x in p))

# the reconstruction survey (2026-12-12)
S = gaps.SURVEY
gaps.read = patched(S, lambda t: t.replace('| `RCN-graphics_tool` | **A** |', '| `RCN-graphics_tool` | C |'))
p = problems()
gaps.read = real_read
expect('survey grade A -> C -> STALE and ORDER', any(x.startswith('STALE docs/gaps.md') for x in p)
       and any('ORDER item names no row: RCN-graphics_tool' in x for x in p))

gaps.read = patched(S, lambda t: '\n'.join(ln for ln in t.split('\n') if not ln.startswith('| `NNH: ASTRON')))
p = problems()
gaps.read = real_read
expect('survey row gone -> SURVEY no grade', any(x.startswith('SURVEY no grade for CITED-ONLY row: ASTRON') for x in p))

gaps.read = patched(S, lambda t: t.replace('| `REC-S18` | `REC-S18` | **B** |', '| `REC-S18` | `REC-S18` | C |'))
p = problems()
gaps.read = real_read
expect('survey REC grade disagrees -> SURVEY REC-S18', any(x.startswith('SURVEY REC-S18 grade C') for x in p))

gaps.read = patched('docs/recreation_plan.md', lambda t: t.replace('- Verdict: **recreatable**. U1 D3 S5.',
                                                                   '- Verdict: **not**. U1 D3 S5.'))
p = problems()
gaps.read = real_read
expect('REC-S19 verdict not -> SURVEY font editor', any(x.startswith('SURVEY PSI font editor is REC-S19') for x in p))

rows = gaps.all_rows()[0]
shared = [r for r in rows if r.id.startswith('CLS-') and r.gap.split('needed by ')[1].split(';')[0].count(',') >= 1]
expect('one row per class across apps (%s)' % (shared[0].id if shared else 'none shared'),
       bool(shared) and len({r.id for r in rows}) == len(rows))

# 2026-12-30 (docs/deep_sweep_phase2_followup_2026-12-30.md): a recreation
# entry whose verdict is done has no row; a substring-only naming report is
# not counted as naming the class; a printed built-in is named
ids = {r.id: r for r in rows}
expect('REC-S23 (verdict done) has no row', 'REC-S23' not in ids)
gaps.read = patched('docs/recreation_plan.md', lambda t: t.replace('- Verdict: **done** (printed). U3 D2 S2.',
                                                                   '- Verdict: **partial**. U3 D2 S2.'))
back = {r.id for r in gaps.recreation_rows()}
gaps.read = real_read
expect('REC-S23 back to partial -> a row again', 'REC-S23' in back)
expect('CLS-as_esp_parser: tm0364 only by v2_as_esp_parser',
       'CLS-as_esp_parser' in ids and 'names only v2_as_esp_parser' in ids['CLS-as_esp_parser'].evidence
       and 'named only in tm0364' not in ids['CLS-as_esp_parser'].evidence)
expect('CLS-as_esp_unparser: tm0161 kept, tm0364 dropped',
       'CLS-as_esp_unparser' in ids and 'named only in tm0161;' in ids['CLS-as_esp_unparser'].evidence)
# (BLT-cut_and_fail_0 until 2026-12-31, when the census counted espc's
# goal-rule built-ins as compiled and that row closed)
# (BLT-succeed_1 until the census built-ins' kl0 rows, later on 2026-12-31)
expect('BLT-bus_reset_0 named by TR-044',
       'BLT-bus_reset_0' in ids and 'TR-044' in ids['BLT-bus_reset_0'].evidence)
expect('BLT-bus_reset_0 ACQUIRE (owner decision 2027-01-01)',
       'BLT-bus_reset_0' in ids and ids['BLT-bus_reset_0'].type == 'ACQUIRE')

# 2027-01-01: the decision-4/5 stops (DECIDED_STOPS) have no MC-RUN row
# while the run stops there; a moved stop brings the row back
ids_now = {r.id for r in gaps.state_rows()}
expect('decided stops: no MC-RUN-prio / MC-RUN-U3e_ipl row',
       'MC-RUN-prio' not in ids_now and 'MC-RUN-U3e_ipl' not in ids_now)
gaps.read = patched('ref/pu/STATE.md', lambda t: t.replace('stop 6 the requeued goal', 'stop 7 the requeued goal'))
back = {r.id for r in gaps.state_rows()}
gaps.read = real_read
expect('prio stop moved -> MC-RUN-prio row back', 'MC-RUN-prio' in back)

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
