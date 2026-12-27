"""RCN-epsilon, EPSILON/One rebuilt from TM-746 (its operation manual):
psi/epsilon.py, psi/epsilon/{windows,program}.esp, psi/readme/epsilon.md.

Six drives from the system menu's EPSILON item (epsilon.DRIVES), run side
by side, one process each: the gear model asked for step by step and typed
in kanji; evaluated, saved, loaded, simulated; the manual's PSI network
structure; a missing element found; the operation types the gear model does
not use, with corrections; sorts and conditions.  The page numbers are TM-746's
printed ones.  What is compared: what the input/output window was given,
the knowledge base, the things on the screen, and the screen's own dots read
back with the 16-dot font.

Injections: tools/injections/epsilon.json, re-run by tools/inject_run.py;
what each made fail is in psi/readme/epsilon.md.
"""
import concurrent.futures
import multiprocessing
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'tools'), os.path.join(HERE, '..', 'asm')]

import epsilon as E    # noqa: E402

RUNS = {}


def files_of(m):
    import kl0 as K
    import simpos_tools as ST
    out = {}
    for d in (E.ROOT, E.ROOT + '>application'):
        t = K.deref(m.get_slot(ST.directory(m, d), 'entries'))
        while isinstance(t, K.Cons):
            f = K.deref(K.deref(t.args[0]).args[1])
            if f.cid != 'simpos##directory':
                out['%s>%s' % (d, E.plain(m, K.deref(t.args[0]).args[0]))] = E.plain(m, m.get_slot(f, 'contents'))
            t = K.deref(t.args[1])
    return out


def one(name):
    import winfb
    try:
        winfb.MISSING_DRAWS.clear()
        d = E.drive(name)
    except Exception as e:
        return name, dict(error='%s: %s' % (type(e).__name__, e))
    return name, dict(error=None, said=d.said(), kb=d.kb(), seen=d.seen, frames=d.frames, stop=str(d.stop),
                      files=files_of(d.m), missing=dict(winfb.MISSING_DRAWS), last=d.frame())


def run(name):
    if not RUNS:
        E.compile_package()
        n = min(4, os.cpu_count() or 1)
        ctx = multiprocessing.get_context('fork')
        with concurrent.futures.ProcessPoolExecutor(n, mp_context=ctx) as ex:
            # the longest first
            RUNS.update(ex.map(one, sorted(E.DRIVES, key=lambda d: -len(E.DRIVES[d]))))
    r = RUNS[name]
    if r['error']:
        raise AssertionError('drive %s: %s' % (name, r['error']))
    return r


_GLYPHS = {}


def read_text(rows, x, y, n):
    """N 16-dot cells from (X, Y) as text, as kanji_font.read_text but for
    its table, made once here"""
    import kanji_font
    import winfb
    if not _GLYPHS:
        f = kanji_font.font()
        for code in sorted(f.records):
            gx, gy, gw, gh, _ = f.records[code]
            v = 0
            for j in range(gh):
                v = (v << gw) | f.bits(gx, gy, gw, j)
            _GLYPHS.setdefault(v, code)
    out = ''
    for c in range(n):
        v = 0
        for j in range(16):
            v = (v << 16) | ((rows[y + j] >> (winfb.W - x - c * 16 - 16)) & 0xffff)
        code = _GLYPHS.get(v)
        out += ' ' if v == 0 or code == 0x2121 else '?' if code is None else kanji_font.char(code)
    return out


class Case(unittest.TestCase):
    maxDiff = 3000

    def in_order(self, said, lines):
        """LINES among SAID, in this order"""
        i = 0
        for ln in lines:
            self.assertIn(ln, said[i:], 'after %r' % (said[max(0, i - 2):i],))
            i = said.index(ln, i) + 1

    def texts(self, shot, pane):
        return [t[0].strip() for t in shot['things'] if t[3] == pane]

    def after(self, said, line):
        return said[said.index(line) + 1:]


class Extraction(Case):
    """4.1 (pp. 5-31)"""

    def setUp(self):
        self.r = run('extraction')

    def test_top_screen(self):
        s = self.r['seen']['1_menu']
        self.assertEqual(self.texts(s, 'command'),       # p. 4
                         ['抽出', '修正', 'リファイン', '評価-実行', 'シュミレータ', 'セーブ', 'ロード', '終了'])
        self.assertEqual(self.texts(s, 'reference'), ['参照'])
        self.assertEqual([t for t in self.texts(s, 'select') if '---' not in t],     # p. 5
                         ['抽出', '実行', 'オペレーション名', 'プリ-ポスト関係', 'オペレーション・タイプ', 'ソース要素グループ',
                          '分類項目', '入力要素グループ', 'エバリュエータ', '要素名', '要素属性'])

    def test_dialogue_as_printed(self):
        self.in_order(self.r['said'], [
            '***   オペレーション名の抽出   ***', 'オペレーションをいくつかあげてください。', 'オペレーション名 >end',   # p. 6
            '(終了時 : 終了 選択)', '***   プリ-ポスト関係の抽出   ***',                                             # p. 7, 8
            '[歯車を組み合わせる]の前に行う作業(プリオペレーション)は何ですか?',
            'ただし、大歯車材質チェック,小歯車材質チェックは除いてください。',                                         # p. 9
            'オペレーションのプリ-ポスト関係を上記メニュー上で修正してください。',
            '***   オペレーション・タイプの抽出   ***', '***   ソース要素グループの抽出   ***',                        # p. 10, 11
            'ソース要素グループ名 >end', 'ソース要素グループは一つ以上なくてはいけません。', 'ソース要素グループ名 >カタログ1',
            '***   入力要素グループの抽出   ***',                                                                  # p. 15
            'オペレーション名 大歯車材質チェック の入力要素グループを上記のメニューより選択してください。',
            '***   エバリュエータの抽出   ***', '***   要素名の抽出   ***', 'カタログ1に含まれる要素をあげてください。',   # p. 30
            '要素の追加 削除 名前変更がある場合には上記のメニューよりおこなってください。',
            '***   要素属性の抽出   ***', '大歯車1の属性値を上記のメニューより選択してください。',                     # p. 31
            '要素の属性を修正する場合は、上記のメニューよりおこなってください。'])

    def test_model_is_the_gear_model(self):
        kb = dict(self.r['kb'])
        self.assertEqual((kb.pop('classes'), kb.pop('instances')), ([], []))
        self.assertEqual(kb, E.model_kb('gear.japanese'))

    def test_types_rows(self):
        t = self.texts(self.r['seen']['4_types'], 'select')
        row = ['入力', '出力', '選択', '分類', '組み合わせ', 'ソート', '変換']      # p. 10
        self.assertEqual(t[0:8], ['大歯車材質チェ*'] + row)                      # p. 10: the name cut
        self.assertEqual(t[-2:], ['do_it', 'abort'])

    def test_or_in_the_command_menu(self):
        # p. 15-16: A, ----, B
        self.assertEqual(self.texts(self.r['seen']['5_inputs'], 'command'), ['減速比チェック1', '----', '減速比チェック2'])

    def test_input_tree(self):
        # p. 16: the sources as nodes, a number where inputs meet
        t = self.texts(self.r['seen']['6_input_tree'], 'tree')
        self.assertEqual([x for x in t if x not in E.model_kb('gear.japanese')['ops']],
                         ['start', 'source(カタログ*', 'source(カタログ*', '0'])

    def test_formula(self):
        t = self.texts(self.r['seen']['7_formula'], 'select')
        self.assertEqual(t[:4], ['終了', '次', '削除', 'クリアー'])               # p. 20
        self.assertEqual(t[-1], '減速比 ← 大歯車歯数/小歯車歯数')


class Screen(Case):
    def test_dots_read_back(self):
        """every plain word a pane holds is on the screen, dot for dot"""
        n = 0
        for drive, shots in (('extraction', ('1_menu', '2_names', '3_links', '9_elements')), ('missing', ('22_groups',)),
                             ('evaluation', ('11_first',))):
            r = run(drive)
            for shot in shots:
                pop = r['seen'][shot]['popup']
                for text, x, y, pane in r['seen'][shot]['things']:
                    # a pop-up covers things; black ones and framed ones differ
                    if pop or pane not in ('select', 'command') or 'グループ名' in text or not text.strip():
                        continue
                    w = len(text) * 16 + 8
                    got = read_text(r['frames'][shot], x - min(w // 2, 60) + 4, y - 8, len(text))
                    if '?' in got and pane == 'command':
                        continue                       # the step going on, black
                    self.assertEqual(E.narrow(got).strip(), text.strip(), shot)
                    n += 1
        self.assertGreater(n, 60)

    def test_every_letter_has_a_shape(self):
        for name in E.DRIVES:
            self.assertEqual(run(name)['missing'], {}, name)


class Evaluation(Case):
    """4.4-4.7, 4.9 (pp. 44-49)"""

    def setUp(self):
        self.r = run('evaluation')

    def test_first_operation_menu(self):
        # p. 44: the operations nothing comes before
        self.assertEqual([t[0].strip() for t in self.r['seen']['11_first']['popup']], ['大歯車材質チェック', '小歯車材質チェック'])

    def test_results(self):
        said = self.r['said']
        self.in_order(said, ['最初に実行するオペレーション名はどれですか?'] + [o + 'を実行します。' for o in E.model_kb('gear.japanese')['ops']]
                      + ['減速機に使える歯車の組み合わせ', '歯車組1 減速比=3', '歯車組4 減速比=3', '減速比計算の出力要素'])
        got = [ln.split() for ln in self.after(said, '減速比計算の出力要素')[:6]]
        want = []
        for b, bt in (('大歯車1', 60), ('大歯車2', 45), ('大歯車4', 40)):      # those of iron
            for s, st in (('小歯車1', 20), ('小歯車3', 15)):
                want.append(['歯車組%d' % (len(want) + 1), '(%s,%s)' % (b, s), '材質=鉄', '大歯車歯数=%d' % bt, '小歯車歯数=%d' % st,
                             '減速比=%s' % ('%.2f' % (bt / st)).rstrip('0').rstrip('.')])
        self.assertEqual(got, want)

    def test_node_menu(self):
        self.in_order(self.r['said'], ['オペレーション名 : 減速比チェック1', 'オペレーション・タイプ : 選択', '評価式 : 減速比 == 3',
                                       '減速比チェック2 : 実行済み', 'ソース要素グループ カタログ1', '大歯車1 材質=鉄 大歯車歯数=60 小歯車歯数=無関係 減速比=未定'])

    def test_save_and_load(self):
        self.in_order(self.r['said'], ['***   セーブ   ***', 'セーブするファイル名を入力してください。',     # p. 47
                                       '( 注 : ディレクトリ名は省略してください。)', '( 例 : test.eps )', 'ファイル名 >test.eps'])
        self.assertEqual([t[0].strip() for t in self.r['seen']['13_load']['popup']], ['gear.japanese.1', 'test.eps.1'])   # p. 48
        saved = self.r['files']['>sys>user>epsilon>application>test.eps']
        self.assertEqual(saved.strip(), E.narrow(E.model_text()).strip())
        kb = dict(self.r['kb'])
        self.assertEqual({k: kb[k] for k in E.model_kb('gear.japanese')}, E.model_kb('gear.japanese'))

    def test_simulator(self):
        """the figure of p. 46: read from the dots"""
        top = 2 + 18 + 4                     # near the pane's inside; searched below

        def words(shot, x, n):
            f = self.r['frames'][shot]
            out = []
            for y in range(top, 420):
                got = E.narrow(read_text(f, x, y, n))
                if len(got.strip()) == n and not set(got) & set('?─│'):
                    out.append(got)
            return out
        rows = self.r['seen']['14_demo']
        self.assertTrue(rows)
        x0 = 5
        left = [w for x in range(x0 + 40, x0 + 48) for w in words('14_demo', x, 4)]
        self.assertEqual(left, ['大歯車%d' % i for i in (1, 2, 3, 4)] + ['小歯車%d' % i for i in (1, 2, 3, 4)])
        x1 = [w for x in range(x0 + 260, x0 + 268) for w in words('14_demo', x, 4)]
        self.assertEqual(x1, [])             # empty before anything has run
        x2 = [w for x in range(x0 + 260, x0 + 268) for w in words('15_demo_end', x, 4)]
        self.assertEqual(x2, ['大歯車1', '大歯車2', '大歯車4', '小歯車1', '小歯車3'])
        # p. 45: seven inputs for seven operations, then the window goes
        self.assertEqual(self.r['said'][-3:], ['減速機に使える歯車の組み合わせ', '歯車組1 減速比=3', '歯車組4 減速比=3'])
        self.assertNotEqual(self.r['frames']['16_after'], self.r['frames']['15_demo_end'])
        # the command menu's first line, on the screen again (by its dots)
        (x, y), = [t[1:3] for t in self.r['seen']['16_after']['things'] if t[0] == '抽出']
        self.assertEqual(read_text(self.r['frames']['16_after'], x - 20 + 4, y - 8, 2), '抽出')
        self.assertNotEqual(read_text(self.r['frames']['15_demo_end'], x - 20 + 4, y - 8, 2), '抽出')

    def test_reference(self):
        # p. 49
        self.in_order(self.r['said'], ['大歯車1 (カタログ1) 材質=鉄 大歯車歯数=60 小歯車歯数=無関係 減速比=未定',
                                       'オペレーション名 : 減速比計算', '評価式 : 減速比 ← (大歯車歯数/小歯車歯数)'])


class Refine(Case):
    """4.3 (pp. 33-43)"""

    def test_class_dialogue_as_printed(self):
        self.in_order(run('structure')['said'], [
            '***   リファイン   ***', '***   構造情報抽出   ***', '構造情報(クラス)の抽出を行います', 'システム名の抽出',       # p. 34
            'システム名を入力してください', 'システム名>PSIネット', 'システム名の抽出終了', '初期要素抽出', '初期要素を入力してください',
            'EPS>ICOTサイト', 'EPS>外部サイト', 'EPS>end', '抽出対象となる階層をメニューより選択してください',                      # p. 35
            '階層生成手法をメニューから選択してください', '詳細化対象要素をマウスクリックしてください', '部分名を入力してください',
            '部分名>GW', '部分名>BRG', '部分名>PSI', '部分名>end', '全体名を入力してください', '全体名>LAN', '全体名>end',      # p. 36
            'クラス PSIネット のデータ抽出を終了します', 'この構造情報のクラスデータを登録しますか?(yes/no)', 'EPS>yes',            # p. 37
            'この構造情報のクラスデータを登録します', '構造情報のクラスデータの抽出を続けますか?(yes/no)', 'EPS>no',
            '構造情報(クラス)の抽出を終了します', '*** 成功 ***'])

    def test_instance_dialogue_as_printed(self):
        self.in_order(run('structure')['said'], [
            '構造情報(インスタンス)の抽出を行います', '抽出対象となるクラスをメニューより選択してください',                          # p. 37
            'クラス PSIネット のインスタンスデータを抽出します', 'このクラス PSIネット のインスタンスデータを入力してください',
            'INS>PSIネット', 'INS>end', '抽出終了', '--- インスタンス PSIネット の抽出を行います ---',
            'instance PSIネットに属するクラス ICOTサイト のインスタンスを入力してください', 'INS>ICOT', 'INS>end', '抽出終了',      # p. 38
            'instance ICOTのPSIネットに属するクラス GW のインスタンスを入力してください', 'INS>GW(ICOT)', 'INS>end', '抽出終了',
            '--- インスタンス PSIネット の抽出を終了します ---', 'この構造情報のインスタンスデータを登録しますか?(yes/no)', 'EPS>yes',
            'この構造情報のインスタンスデータを登録します', 'クラス PSIネット のインスタンスデータの抽出を終了します',
            '構造情報のインスタンスデータの抽出を続けますか?(yes/no)', 'EPS>no'])

    def test_levels_and_group(self):
        s = run('structure')['seen']
        self.assertEqual([t[0].strip() for t in s['17_levels']['popup']],                          # p. 34
                         ['階層名   構成要素', 'PSIネット:ICOTサイト, 外部サイト', 'exit'])
        self.assertEqual([t for t in self.texts(s['19_group'], 'select') if t], ['LAN', 'GW', 'BRG', 'PSI', 'DO_IT'])   # p. 36
        self.assertEqual(run('structure')['kb']['classes'], [('PSIネット', [
            ('PSIネット', 'ICOTサイト'), ('PSIネット', '外部サイト'), ('ICOTサイト', 'GW'), ('ICOTサイト', 'LAN'), ('LAN', 'BRG'), ('LAN', 'PSI')])])
        self.assertEqual(run('structure')['kb']['instances'], [('PSIネット', [
            ('PSIネット', 'ICOT'), ('ICOT', 'GW(ICOT)'), ('ICOT', 'LAN(ICOT)'), ('LAN(ICOT)', 'BRG(ICOT)'), ('LAN(ICOT)', 'PSI-88')])])

    def test_arrows_move_the_part_tree(self):
        s = run('structure')['seen']
        a, b = ({t[0]: t[1:3] for t in s[k]['things'] if t[3] == 'tree'} for k in ('20_instance', '20b_moved'))
        self.assertIn('PSI-88', b)
        self.assertEqual((b['PSI-88'][0] - a['PSI-88'][0], b['PSI-88'][1] - a['PSI-88'][1]), (-200, 80))
        self.assertNotIn('ICOT', b)                      # off the left edge

    def test_structure_file(self):
        r = run('structure')
        self.in_order(r['said'], ['***   構造情報セーブ   ***', 'セーブ対象をメニューウインドウから選択してください',              # p. 43
                                  'セーブするファイル名を入力してください', 'ファイル名>psinet', 'ファイル psinetへのセーブを終了します !!***'])
        self.assertIn('>sys>user>epsilon>psinet.ref', r['files'])

    def test_missing_element(self):
        r = run('missing')
        self.in_order(r['said'], [
            '***   要素比較法   ***', '抽出漏れ要素は 大歯車5です', '抽出漏れの要素 大歯車5についてのリファインを行います!',           # p. 39
            '抽出漏れの要素 大歯車5はシステム 減速機1の構成要素であり、', 'トリーウインドウの反転表示の要素です !!',
            '要素大歯車1はソース要素グループカタログ1に属しています', '抽出漏れ要素はソース要素グループ/変換オペレーションのどちらに属しますか?',
            'セットグループ選択ウインドウからどちらか一方を選択してください', '抽出漏れ要素 大歯車5 をソース要素グループへセットします',      # p. 40
            '要素セット対象選択ウインドウからセット対象を選択してください', '要素大歯車5をソース要素グループカタログ1にセットします',
            '*** 成功 ***', '大歯車5の属性値を上記のメニューより選択してください。'])                                              # p. 41
        self.assertEqual([t[0].strip('- ') for t in r['seen']['22_groups']['popup']],
                         ['BEFORE', 'NEXT', 'EXIT', '', 'カタログ1', 'カタログ2'])
        self.assertEqual(r['kb']['elements'][-1], ('大歯車5', 'カタログ1', [
            ('材質', '鉄'), ('大歯車歯数', 30), ('小歯車歯数', 'unrelated'), ('減速比', 'undecided')]))


class OtherTypes(Case):
    """input, classify, sort, convert (pp. 13-14, 18, 21-29); 修正 (p. 32)"""

    def test_corrections(self):
        kb = run('types')['kb']
        self.assertEqual(kb['links'], [('よむ', 'ならべる'), ('ならべる', 'わける'), ('わける', 'ふやす'), ('ふやす', 'きめる')])
        self.assertEqual(kb['groups'], [('わける', '肉食動物'), ('わける', '草食動物')])      # 魚 taken away
        self.assertIn(('ふやす', [('out', 'わける', '肉食動物')]), kb['inputs'])
        self.assertIn(('ならべる', [('out', 'よむ')]), kb['inputs'])                          # cleared, then given

    def test_logical_formula(self):
        t = self.texts(run('types')['seen']['23_logical'], 'select')
        self.assertEqual(t[-1], '種 ← 重い : 重さ > (2.5+1)*10+5')                           # p. 28
        kb = {e[0]: e[2] for e in run('types')['kb']['evals']}
        self.assertEqual(kb['きめる'], ('logical', [('種', '重い', '重さ', '>', ('op', '+', ('op', '*', ('op', '+', 2.5, 1), 10), 5))]))

    def test_outputs(self):
        said = run('types')['said']
        self.in_order(said, ['重さをいれてください', 'とらの重さ >120', 'うしの重さ >500', 'ねこの重さ >4'])
        out = [ln.split()[0] if '=' in ln else ln for ln in self.after(said, 'ならべるの出力要素')]
        self.assertEqual(out, ['とら', 'うし', 'ねこ', 'わけるの出力要素', 'グループ 肉食動物', 'とら', 'ねこ', 'グループ 草食動物', 'うし',
                               'ふやすの出力要素', 'とら1', 'とら2', 'ねこ1', 'きめるの出力要素', 'とら1', 'とら2', 'ねこ1', '評価-実行を終了します。'])
        self.assertEqual([ln.split()[-1] for ln in self.after(said, 'きめるの出力要素')[:3]], ['種=重い', '種=重い', '重さ=4'])


class Conditions(Case):
    def names(self, op):
        out = []
        for ln in self.after(run('conditions')['said'], op + 'の出力要素'):
            if '=' not in ln:
                break
            out.append(ln.split()[0])
        return out

    def test_sort_orders(self):
        # p. 22: 昇順 the large values first, 降順 the small, as printed
        self.assertEqual(self.names('大きい順'), ['三', '二', '一', '四'])
        self.assertEqual(self.names('小さい順'), ['四', '一', '二', '三'])

    def test_operators(self):
        self.assertEqual(self.names('文字同じ'), ['一', '四'])                    # $== (p. 19)
        self.assertEqual(self.names('計算'), ['一', '二'])
        said = self.after(run('conditions')['said'], '論理の出力要素')[:4]
        self.assertEqual([ln.split()[-1] for ln in said], ['c=2', '印=有', '印=有', '印=有'])

    def test_exit(self):
        # 終了: the window is gone and the program over
        r = run('conditions')
        self.assertIn('has ended', r['stop'])


if __name__ == '__main__':
    unittest.main()
