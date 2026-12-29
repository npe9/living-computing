# Third pass: the hand verdicts on the discriminating rows (docs/simpos/putl_order.md).
# F = fits newline-first, A = fits newline-after, N = neutral.  Rows not named
# here take the class's verdict: label -> F (the string ends in a label or prompt
# mark and the next write on the receiver follows it), everything else -> N.
import csv, sys, collections
HAND = {
 'p_imag.esp:43': 'N', 'p_v_imag.esp:48': 'N', 'pm_io.esp:91': 'F', 'purs.esp:85': 'F',
 'ITRERI.ESP:144': 'A', 'ITRERI.ESP:150': 'A', 'TGTWIN.ESP:79': 'F', 'CCTPR.ESP:164': 'F',
 'fman.esp:235': 'F', 'ie.esp:290': 'F', 'int.esp:141': 'F', 'int_s.esp:129': 'F', 'int_s.esp:156': 'F',
 'print.esp:50': 'F', 'rete_print.esp:50': 'F', 'demo_through.esp:164': 'F',
 'atrdisp.wkm:18': 'F', 'atrobj_src.wkm:50': 'F', 'atrval_disp.wkm:40': 'F', 'atrval_disp.wkm:57': 'F',
 'obj_disp.wkm:19': 'F', 'tree.wkm:42': 'F', 'bup.esp:1786': 'F', 'bup.esp:1888': 'N', 'bup.esp:1930': 'F',
 'get_obj.grape:122': 'F', 'get_rui.att:289': 'F', 'get_zoku.att:362': 'F', 'struct.eism:314': 'F',
 'reference.esp.1:276': 'F', 'tex_write.esp.1:89': 'F', 'tex_write.esp.1:93': 'F', 'tex_write.esp.1:144': 'F',
 'tex_write.esp.1:376': 'F', 'tex_write.esp.1:148': 'N', 'tex_write.esp.1:338': 'N',
 'tex_write.esp.1:112': 'F', 'tex_write.esp.1:383': 'F', 'tex_write.esp.1:387': 'F',
 'adviser.esp:484': 'F', 'adviser.esp:516': 'F', 'data_flow.esp:142': 'F', 'data_flow.esp:152': 'F',
 'data_flow.esp:164': 'F', 'function.esp:102': 'F', 'function.esp:111': 'F', 'demo.esp:232': 'F',
 'outputWin.esp:89': 'F', 'test.esp:63': 'F', 'pSaveLoad.esp:211': 'F',
 'load.esp:57': 'A', 'hierarchy.esp:192': 'F', 'BCKCMN.ESP:555': 'F', 'retrieve2.esp:67': 'F',
 'DBIWD.ESP:275': 'N', 'if_window.esp:496': 'N', 'if_window.esp:723': 'N',
}
rows = list(csv.DictReader(open(sys.argv[1]), delimiter='\t', quoting=csv.QUOTE_NONE, escapechar='\\'))
out = open(sys.argv[2], 'w'); cnt = collections.Counter(); used = set()
out.write('grp\tclass\tverdict\tsite\tprev\tputl_arg\tnext\n')
for r in rows:
    key = r['file'].split('/')[-1] + ':' + r['line']
    v = HAND.get(key)
    if v: used.add(key)
    if r['file'].split('/')[-1] == 'if_window.esp': v = 'N'          # io_line: the program's own putl (if_util.esp:1945)
    if v is None: v = 'F' if r['class'] == 'label' else 'N'
    cnt[(r['grp'], v)] += 1; cnt[(r['grp'], r['class'], v)] += 1
    if r['class'] not in ('neutral', 'empty', 'buffer') or key in HAND:
        out.write('\t'.join([r['grp'], r['class'], v, r['file'] + ':' + r['line'], (r['prev'] + ' ' + r['prev_arg'])[:60],
                             r['arg'][:70], (r['next'] + ' ' + r['next_arg'])[:60]]) + '\n')
for k in sorted(cnt, key=str): print(k, cnt[k])
print('hand keys unused:', sorted(set(HAND) - used))
