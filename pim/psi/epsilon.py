#!/usr/bin/env python3
"""EPSILON/One (RCN-epsilon), reconstructed from TM-746 (its operation
manual): install, the driver, the documented session.  OURS code.  The
design note, with every label and page, is psi/readme/epsilon.md; the ESP
program is psi/epsilon/*.esp (package `epsilon`).

    python3 -I psi/epsilon.py run DRIVE [--png DIR]
        one of the drives below (DRIVES: extraction, evaluation, structure,
        missing, types, conditions), from the system menu's EPSILON item; prints what the
        input/output window said
    python3 -I psi/epsilon.py compile

INSTALL (OURS, the way psi/font_editor.py does it): the classes compiled
into the package `epsilon` and put in the machine's library; the item
{"EPSILON", ...} (RM, TM-746 p. 3) in this session's copy of login.com;
the directories >sys>user>epsilon, >application, >source (RM, p. 3) and the
example model gear.japanese (the name RM, p. 48; its contents OURS but for
the names p. 46 shows).
"""
import os
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
for _d in ('.', '../tools', '../asm', '../ref/pimm'):
    sys.path.insert(0, os.path.join(HERE, _d))

PACKAGE = 'epsilon'
SRC = os.path.join(HERE, 'epsilon')
FILES = ('windows.esp', 'program.esp')
ROOT = '>sys>user>epsilon'
MENU_ITEM = '{"EPSILON",    epsilon##epsilon}'
_COMPILED = None


def compile_package():
    global _COMPILED
    if _COMPILED is None:
        import espc
        text = ''.join(model_text(f) + '\n' for f in FILES)
        ts, failed = espc.compile_text(text, PACKAGE, path=SRC)
        failed = failed or [r for t in ts for r in getattr(t, 'refusals', None) or ()]
        if failed:
            raise SystemExit('epsilon: does not compile: %r' % (failed,))
        _COMPILED = ts
    return _COMPILED


def model_text(name='gear.japanese'):
    """a file of psi/epsilon/"""
    with open(os.path.join(SRC, name), encoding='utf-8') as f:
        return f.read()


def install(m, models=('gear.japanese',)):
    import chal
    import font_editor as FE
    import kanji_font
    import simpos_fs as FS
    import simpos_tools as ST
    for t in compile_package():
        m.lib.add(t)
    f = chal.file_entry(m, 'login.com')
    held = FS.text_of(m.get_slot(f, 'contents').codes())
    assert held.count(FE.MENU_ANCHOR) == 1, 'login.com: the first column moved'
    chal.set_text(m, f, held.replace(FE.MENU_ANCHOR, FE.MENU_ANCHOR + ',\n           ' + MENU_ITEM))
    kanji_font.install(m)
    for d in ('', '>application', '>source'):
        ST.directory(m, ROOT + d)
    for name in models:
        place(m, ROOT + '>application', name, model_text(name))


def place(m, directory, name, text):
    """TEXT as DIRECTORY>NAME.1: JIS codes, as SIMPOS's strings are"""
    import kl0 as K
    import simpos_tools as ST
    f = ST.place(m, directory, name, '')
    s = K.Str('')
    s.set_codes([jis(c) for c in text])
    m.set_slot(f, 'contents', s)
    m.set_slot(f, 'size', 2 * len(text))


def jis(c):
    import kl0 as K
    if c == '\n':
        return 10
    if c < '\x80':
        return K._decode(c)[0]
    b = c.encode('euc_jp')
    return (b[0] & 0x7f) << 8 | (b[1] & 0x7f)


# ------------------------------------------------------------- the driver

class Driver:
    """Does ACTIONS one at each quiet moment.  The things to click are found
    by their text on the screen, in the machine's own tables (the pane's
    `spots`, the pop-up's columns), so a drive says what a person would:

        ('click', TEXT[, N])   the Nth thing (from 0) with that text: in the
                               pop-up when there is one, else in a pane
        ('type', LINE)         a line and RETURN
        ('blank',)             a click in the tree window where nothing is
        ('leave',)             the mouse taken off a pop-up
        ('key',)               RETURN alone
        ('matrix', ROW, COL)   the box of 統合化メニュー in ROW, COL
        ('shot', NAME)         keep the screen
        ('do', F)              F(driver)
    """

    def __init__(self, actions, prepare=None, models=('gear.japanese',)):
        import simpos_live as SL
        self.SL = SL
        self.actions = [('menu',), ('click', 'EPSILON')] + list(actions)
        self.i, self.t, self.pos = 0, 0, None
        self.frames, self.seen = {}, {}
        self.inp = SL.Input()
        self.sess = SL.Session(SL.Screen(None))
        self.m = self.sess.m
        install(self.m, models)
        if prepare:
            prepare(self.m)
        self.stop = self.sess.run(self.batch)

    # -- the machine's tables
    def slot(self, o, name):
        import kl0 as K
        return K.deref(self.m.get_slot(o, name))

    def program(self):
        import kl0 as K
        e = self.slot(K.ClassRef('epsilon##epsilon'), 'last')
        return e if isinstance(e, K.Instance) else None

    def plain(self, t):
        return plain(self.m, t)

    def popup(self):
        """the pop-up's things [(text, x, y)] or None"""
        import kl0 as K
        co = K.ClassRef('simpos##coordinator')
        p = self.slot(co, 'menu_pane')
        if not isinstance(p, K.Instance):
            return None
        x, out = self.slot(p, 'x') + 2, []
        y, ch = self.slot(p, 'items_top'), self.slot(p, 'ch') + 2
        widths = self.plain(self.slot(p, 'widths'))
        for w, col in zip(widths, self.plain(self.slot(p, 'columns'))):
            for r, it in enumerate(col):
                out.append((it[0], x + w // 2, y + r * ch + ch // 2))
            x += w
        return out

    def things(self):
        """[(text, x, y, pane name)] in the panes that are on the screen"""
        import kl0 as K
        out, e = [], self.program()
        if e is None:
            raise LookupError('EPSILON has not started')
        for s in ('select', 'tree', 'arrows', 'command', 'reference'):
            w = self.slot(e, s)
            if not isinstance(w, K.Instance) or not self.shown(w):
                continue
            ox, oy = self.slot(w, 'ox'), self.slot(w, 'oy')
            for sp in reversed(self.plain(self.slot(w, 'spots'))):
                _, x, y, wd, ht, text = sp
                out.append((text, ox + x + min(wd // 2, 60), oy + y + ht // 2, s))
        return out

    def shown(self, w):
        return self.slot(w, 'active') == 1

    def find(self, text, n=0):
        import kl0 as K
        pop = self.popup()
        there = pop if pop is not None else self.things()
        hits = [t for t in there if t[0].strip() == narrow(text)]
        if len(hits) <= n:
            raise LookupError('action %d: %r is not on the screen; there: %r; said %r' % (
                self.i - 1, text, [t[0] for t in there], self.said()[-6:]))
        return hits[n][1], hits[n][2]

    def said(self):
        """what the input/output window was given, lines typed joined to
        their prompts, in ordinary width"""
        e = self.program()
        if e is None or self.plain(self.slot(e, 'io')) == 0:
            return []
        out = []
        for s in reversed(self.plain(self.slot(self.slot(e, 'io'), 'said'))):
            s = s.strip()
            if out and out[-1].endswith('>'):
                out[-1] += s
            else:
                out.append(s)
        return out

    def kb(self):
        """the knowledge base {key: value}"""
        return {k: v for k, v in self.plain(self.slot(self.program(), 'kb'))}

    # -- the events
    def lines(self, ls):
        import tutorial
        ev, self.t, self.pos = tutorial.compile_lines(ls, self.t, self.pos)
        for e in ev:
            self.inp.take(e)

    def batch(self):
        while self.i < len(self.actions):
            a = self.actions[self.i]
            self.i += 1
            if a[0] == 'shot':
                self.frames[a[1]] = list(self.sess.dev.frame.rows)
                self.seen[a[1]] = dict(popup=self.popup(), things=self.things(), kb=self.kb())
                continue
            if a[0] == 'do':
                a[1](self)
                continue
            if a[0] == 'click':
                self.lines(['click l %d %d' % self.find(*a[1:])])
            elif a[0] == 'menu':          # a double click: the system menu
                self.lines(['click r 640 560', 'click r 640 560'])
            elif a[0] == 'matrix':
                (_, y), (x, _) = self.find(a[1]), self.find(a[2])
                self.lines(['click l %d %d' % (x, y)])
            elif a[0] == 'blank':
                self.lines(['click l 640 330'])
            elif a[0] == 'leave':
                self.lines(['moveto 20 900'])
            elif a[0] == 'key':
                self.lines(['key enter'])
            elif a[0] == 'type':
                for c in a[1]:
                    self.t += 1
                    if ' ' <= c <= '~':
                        self.lines([('text', c)])
                    else:
                        self.inp.take((self.t, 'C', [ord(c)]))
                self.lines(['key enter'])
            else:
                raise ValueError(a)
            self.t += 1000
            return self.inp.quiet(self.t)
        return None

    def frame(self):
        return list(self.sess.dev.frame.rows)


def text_of(codes):
    import kanji_font
    return ''.join(chr(c) if c < 0x100 else kanji_font.char(c) for c in codes)


def narrow(s):
    """the JIS letters as ordinary ones, for comparing"""
    return unicodedata.normalize('NFKC', s).replace('−', '-').replace('’', "'")


def model_kb(name):
    """a file's knowledge base as Driver.kb() gives it"""
    import re
    out = {}
    for line in model_text(name).splitlines():
        for a, b in (('{', '('), ('}', ',)')):
            line = line.replace(a, b)
        k, v = eval(re.sub(r"'([^']*)'", lambda x: repr(narrow(x.group(1))), line), {'__builtins__': {}})
        out[k] = v
    return out


def drive(name):
    return Driver(DRIVES[name], models=MODELS if name == 'conditions' else MODELS[:1])


def plain(m, t):
    """a term as Python: lists lists, vectors tuples, atoms and strings str"""
    import kl0 as K
    t = K.deref(t)
    if isinstance(t, K.Str):
        return narrow(text_of(t.codes()))
    if isinstance(t, K.Cons):
        out = []
        while isinstance(t, K.Cons):
            out.append(plain(m, t.args[0]))
            t = K.deref(t.args[1])
        return out
    if isinstance(t, K.Atom):
        return [] if t.name == '[]' else narrow(text_of(K._decode(t.name)))
    if isinstance(t, K.Flt):
        return round(t.value, 5)
    if isinstance(t, K.Vec):
        return tuple(plain(m, x) for x in t.args)
    return t


# ----------------------------------------------- the documented session

A, B, C = '大歯車材質チェック', '小歯車材質チェック', '歯車を組み合わせる'
R, F, G, H = '減速比計算', '減速比チェック１', '減速比チェック２', '歯車の組み合わせ表示'
OPS = (A, B, C, R, F, G, H)


def click(*texts):
    return [('click', t) for t in texts]


def typed(*lines):
    return [('type', t) for t in lines]


def formula(target, op, *parts):
    """a selection's condition made with the formula window (pp. 19-20)"""
    out = click('対象属性名の入力') + typed(target) + click('オペレータ入力', op)
    for how, text in parts:
        out += click(how) + typed(text)
    return out


def extraction():
    """4.1 (pp. 5-31): the whole gear model asked for, nothing loaded"""
    s = click('抽出') + [('shot', '1_menu')] + click('抽出')
    # 抽出 picks every step at once: its first line is `all'
    # 4.1.1 names (pp. 6-7): one too many, taken away again
    s += typed(*OPS) + typed('test', 'end') + [('shot', '2_names')]
    s += click('test', '削除') + click('終了')
    # 4.1.2 pre and post (pp. 8-9), each operation in turn
    nodes = {A: ((), (C,)), B: ((), (C,)), C: ((), (R,)), R: ((), (F, G)), F: ((), (H,)), G: ((), (H,)), H: ((), ())}
    for o in OPS:
        pre, post = nodes[o]
        s += click(*pre) + click('end') + click(*post) + click('end')
        if o == R:
            s += [('shot', '3_links')]
    s += click('end')
    # 4.1.3 types (p. 10): a row an operation, `選択' set from the start
    s += [('click', '組み合わせ', 2), ('click', '変換', 3), ('click', '出力', 6), ('shot', '4_types')] + click('do_it')
    # 4.1.4 sources (pp. 11-12): none at first is refused
    s += typed('end', 'カタログ１', 'end', 'カタログ２', 'end') + click('end')
    # 4.1.5 (pp. 13-14): no classification here; 4.1.6 inputs (pp. 15-16)
    s += click('start', 'カタログ１', 'end', 'end') + click('start', 'カタログ２', 'end', 'end')
    s += click(A, B, 'end', 'end') + click(C, 'end', 'end') + click(R, 'end', 'end') * 2
    s += click(F, 'end', G) + [('shot', '5_inputs')] + click('end', 'end') + [('shot', '6_input_tree')] + click('end')
    # 4.1.7 evaluators (pp. 17-29)
    for _ in (A, B):
        s += click('do_it') + formula('材質', '@==', ('文字入力', '鉄')) + click('終了', '終了')
    s += click('do_it') + typed('歯車組')
    s += click('属性の追加', 'do_it', '数値演算') + click('対象属性名の入力') + typed('減速比')
    s += click('計算属性名の入力') + typed('大歯車歯数') + click('/', '計算属性名の入力') + typed('小歯車歯数')
    s += [('shot', '7_formula')] + click('終了')
    s += click('do_it') + formula('減速比', '==', ('数値入力', '3')) + click('終了', '終了')
    s += click('do_it') + formula('減速比', '>=', ('数値入力', '2')) + click('次')
    s += formula('減速比', '=<', ('数値入力', '4')) + click('終了')
    s += click('減速比 >= 2', '減速比 =< 4') + [('shot', '8_and')] + click('and', '終了')
    s += [('click', '指定')] + click('do_it') + typed('減速比', 'end', '減速機に使える歯車の組み合わせ', 'end')
    # 4.1.8 elements (p. 30), 4.1.9 attributes (p. 31)
    s += typed('大歯車１', '大歯車２', '大歯車３', '大歯車４', 'end', '小歯車１', '小歯車２', '小歯車３', '小歯車４', 'end')
    s += [('shot', '9_elements')] + click('終了')
    for big, stuff, teeth in ELEMENTS:
        # the attributes' rows: 材質, 大歯車歯数, 小歯車歯数, 減速比
        s += [('click', '無関係', 2 if big else 1), ('click', '未定', 3)]
        if (big, teeth) == (1, '60'):
            s += [('shot', '10_attributes')]
        s += click('do_it') + typed(stuff, teeth)
    return s + click('終了')


ELEMENTS = [(1, '鉄', '60'), (1, '鉄', '45'), (1, '真鍮', '50'), (1, '鉄', '40'),
            (0, '鉄', '20'), (0, '樹脂', '10'), (0, '鉄', '15'), (0, '真鍮', '12')]


def evaluation():
    """4.4 (pp. 44-45)"""
    return (click('評価-実行') + [('shot', '11_first')] + click(A) + click(*['end'] * 6) + click(R) + click('出力要素')
            + click(F, 'オペレーション情報') + click(G, 'コントロール') + click('start', 'カタログ１')
            + [('shot', '12_evaluated')] + click('end'))


def files():
    """4.6, 4.7 (pp. 47-48), 4.9 (p. 49), 4.5 (pp. 45-46)"""
    s = click('セーブ') + typed('test.eps') + click('ロード') + [('shot', '13_load')] + click('test.eps.1', 'end')
    s += click('参照', '要素') + click('参照', 'オペレーション', R) + click('参照', '入力要素グループ', 'end')
    return s + click('シュミレータ') + [('shot', '14_demo')] + [('key',)] * 6 + [('shot', '15_demo_end'), ('key',), ('shot', '16_after')]


def psi_net():
    """4.3 (pp. 34-43) with the manual's own example, the PSI network"""
    s = click('リファイン', '構造情報抽出', 'クラス情報') + typed('ＰＳＩネット', 'ＩＣＯＴサイト', '外部サイト', 'end')
    s += [('shot', '17_levels')] + click('PSIネット:ICOTサイト, 外部サイト', '詳細化', 'ICOTサイト') + typed('ＧＷ', 'ＢＲＧ', 'ＰＳＩ', 'end')
    s += [('shot', '18_parts')] + click('ICOTサイト:GW, BRG, PSI', '統合化', 'part') + typed('ＬＡＮ', 'end')
    s += [('matrix', 'BRG', 'LAN'), ('matrix', 'PSI', 'LAN'), ('shot', '19_group')] + click('DO_IT', 'exit')
    s += typed('yes', 'no')
    s += click('構造情報抽出', 'インスタンス情報', 'PSIネット') + typed('ＰＳＩネット', 'end', 'ＩＣＯＴ', 'end', 'ＧＷ（ＩＣＯＴ）', 'end')
    s += typed('ＬＡＮ（ＩＣＯＴ）', 'end', 'ＢＲＧ（ＩＣＯＴ）', 'end', 'ＰＳＩ−８８', 'end', 'end', 'yes')
    s += click('PSIネット') + [('shot', '20_instance')] + click('→', '↑') + [('shot', '20b_moved')] + click('←', '↓', 'end') + typed('no')
    s += click('構造情報セーブ', 'do_it') + typed('psinet') + click('構造情報ロード', 'psinet.ref.1')
    s += click('構造情報表示', 'クラス情報', 'PSIネット', 'part-of関係の一階層表示', 'ICOTサイト:GW, LAN', 'end')
    return s + click('終了')


def missing_element():
    """4.3.2 (pp. 39-41): an element of the structure the model lacks"""
    s = click('リファイン', '構造情報抽出', 'クラス情報') + typed('減速機', '大歯車', '小歯車', 'end') + click('exit') + typed('yes', 'no')
    s += click('構造情報抽出', 'インスタンス情報', '減速機') + typed('減速機１', 'end', '大歯車１', '大歯車５', 'end', '小歯車１', 'end', 'yes')
    s += click('exit') + typed('no') + click('要素比較法') + [('shot', '21_missing')] + click('end', 'ソース要素グループ')
    s += [('shot', '22_groups')] + click('カタログ1', '終了')
    return s + [('click', '無関係', 2), ('click', '未定', 3)] + click('do_it') + typed('鉄', '３０')


def other_types():
    """what the gear model does not use: input, classify, sort, convert's
    new elements and logical forms (pp. 13-14, 18, 21-29), and 修正 (p. 32).
    The example is OURS but for 肉食動物 and 草食動物 (p. 14)"""
    ops = ('よむ', 'ならべる', 'わける', 'ふやす', 'きめる')
    s = click('抽出', 'オペレーション名', 'プリ-ポスト関係', 'オペレーション・タイプ', '実行') + typed(*ops) + typed('end') + click('終了')
    s += click('end', 'ならべる', 'end', 'end', 'わける', 'end', 'end', 'ふやす', 'end', 'end', 'きめる', 'end', 'end', 'end')
    # correction in the tree (p. 9): a wrong link made and taken away; the menu left (p. 7)
    s += click('よむ', 'ポスト・オペレーションの追加', 'きめる', 'end') + click('よむ', 'ポスト・オペレーションの削除', 'きめる', 'end')
    s += click('わける') + [('leave',)] + click('end')
    s += [('click', '入力', 0), ('click', 'ソート', 1), ('click', '分類', 2), ('click', '変換', 3), ('click', '変換', 4)] + click('do_it')
    # the rest by 修正 (p. 32), which asks nothing it can take from a menu
    s += click('修正', 'ソース要素グループ', '分類項目', '入力要素グループ', 'エバリュエータ', '要素名', '要素属性', '実行')
    s += click('よむ', '追加') + typed('動物', 'end') + click('end')
    s += click('わける', '新しいグループ名の追加') + typed('肉食動物', '草食動物', '魚', 'end') + click('わける', '魚', '削除') + click('終了')
    s += click('よむ', 'start', 'end', 'end') + click('ならべる', 'よむ') + [('blank',)] + click('クリアー', 'よむ', 'end', 'end')
    s += click('わける', 'ならべる', 'end', 'end', 'ふやす', 'わける', '肉食動物', 'end', 'end', 'きめる', 'ふやす', 'end', 'end', 'end')
    s += click('よむ', '指定', 'do_it') + typed('重さ', 'end', '重さをいれてください', 'end')
    s += click('ならべる', '指定', 'do_it') + typed('大きさ', '大', '中', '小', 'end')
    s += click('わける', 'do_it') + formula('食べ物', '@==', ('文字入力', '肉')) + click('終了', '終了')
    s += formula('食べ物', '@==', ('文字入力', '草')) + click('終了', '終了')
    s += click('ふやす', '新しい要素の追加', 'do_it') + typed('とら', 'ねこ', 'end', 'とら１', 'とら２', 'end', 'ねこ１', 'end') + click('終了')
    s += click('きめる', '属性の追加', 'do_it', '論理演算') + click('対象属性名の入力') + typed('種') + click('対象属性値入力') + typed('重い')
    s += click('比較属性名の入力') + typed('重さ') + click('比較オペレータ入力', '>') + click('(', '数値入力') + typed('２．５') + click('+', '数値入力') + typed('１')
    s += click(')', '*', '数値入力') + typed('１０') + click('+', '数値入力') + typed('５') + [('shot', '23_logical')] + click('終了', '終了')
    s += click('新しい要素の追加') + typed('とら', 'うし', 'ねこ', 'end') + click('終了')
    # rows: 重さ, 大きさ, 食べ物, 種
    for n, (size, food) in (('とら', ('大', '肉')), ('うし', ('大', '草')), ('ねこ', ('小', '肉'))):
        s += click(n) + [('click', '未定', 0), ('click', '未定', 3)] + click('do_it') + typed(size, food)
    s += click('終了')
    s += click('評価-実行', 'よむ') + typed('１２０', '５００', '４') + click('end', 'end', 'end', 'end')
    for n in ops[1:]:
        s += click(n, '出力要素')
    return s + [('shot', '24_other_types')] + click('end')


def conditions():
    """conditions.eps (OURS): the two printed sort orders (p. 22), the
    operators of p. 19 and the or of two and-groups (p. 21)"""
    ops = ('大きい順', '小さい順', '文字同じ', '計算', '論理')
    s = click('ロード', 'conditions.eps.1', 'end', '評価-実行', ops[0]) + click('end', 'end', 'end', 'end')
    for n in ops:
        s += click(n, '出力要素')
    return s + click('end', '終了')


LOAD = click('ロード', 'gear.japanese.1', 'end')
DRIVES = {'extraction': extraction(), 'evaluation': LOAD + evaluation() + files(),
          'structure': LOAD + psi_net(), 'missing': LOAD + missing_element(),
          'types': other_types(), 'conditions': conditions()}
MODELS = ('gear.japanese', 'conditions.eps')


def main(argv):
    if argv[:1] == ['compile']:
        compile_package()
        print('compiled')
    elif argv[:1] == ['run'] and len(argv) > 1 and argv[1] in DRIVES:
        d = drive(argv[1])
        print('\n'.join(d.said()))
        print('stopped:', d.stop)
        if '--png' in argv:
            import tutorial
            out = argv[argv.index('--png') + 1]
            for name, rows in d.frames.items():
                tutorial.png(rows, os.path.join(out, 'epsilon_%s.png' % name))
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    main(sys.argv[1:])
