#!/usr/bin/env python3
"""CAL in ESP, the constraint logic programming language CAL ("Contrainte
Avec Logique", version 2.12; IFS No.19, `kbms-clp/simpos/cal-esp.tar.Z`,
ICOT 1992): an ESP application for SIMPOS alone (docs/apps_plan.md §4),
run on kl0 with the SIMPOS stand-ins.  OURS.

    python3 -I psi/cal_esp.py compile
        cal2.12's 40 ESP files (.esp and .slv) compiled by psi/espc.py into
        the package `contrainte`; the dropped, failed and refused items
        listed
    python3 -I psi/cal_esp.py run [--upto STAGE] [--png DIR] [--report]
        cal_man/users_manual.tex ch. 3 (HELD): "CAL" from the system menu,
        the windows placed, then the goals of SESSION; prints where it
        stopped (--report: one JSON line, for psi/test_cal_esp.py; --png
        DIR: a screen per stage, cal_esp_N_STAGE.png)

Held compiled code: none.  The archive's 110 members are the sources
(cal2.12/, deb2.12/), the manuals (cal_man/, cal_jman/, deb_jman/) and the
READMEs (MEASURED 2026-12-10, its tar listing): so this is espc over the
held source, as psi/gog_esp.py.

What is compiled: cal2.12/ only, the CAL processor (40 .esp/.slv files, 45
classes, no class twice).  deb2.12/ is the CAL debugger, a second system
menu item (INSTALL 12, 15: {"CAL debugger", contrainte##cal_debugger}); it
is not on the route of users_manual ch. 3 and is not compiled here (OURS
choice; the census row, psi/esp_census.py, still counts the whole archive).

The installation (INSTALL, HELD):
  1-4  the files of cal2.12/ in me:cal>cal_src (text, as psi/txtstrct.py
       puts them; deb2.12/ not placed, above);
  5-10 the packages: here every class compiled into the package
       `contrainte` and put in the machine's library before login (OURS
       time, as psi/gog_esp.py); `cal_user` (an empty package whose
       environment inherits contrainte, INSTALL 7) is not made: login.com's
       package is contrainte (OURS simplification);
  11   the public classes: every compiled class is reachable (OURS);
  14   cal.init in the home directory: INSTALL 14 says "me:cal_init", the
       held code opens "cal.init" or "me:cal.init" (control.esp
       load_init_file/2); the code's name is used (HELD code over the
       README);
  15   login.com: the item {"CAL", contrainte##cal} at the end of the
       system menu's second column (HELD line, OURS place).
Fonts: cal_op_menu opens "font:kanji_cal.font" (control.esp), not held:
its name is entered for kanji_16.font's file (OURS substitution, as
psi/gog_esp.py's kanji_28).

Third-party files: the archive is read in memory only; nothing from it is
written to the repository.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))
sys.path.insert(0, os.path.join(HERE, '..', 'asm'))

ARCHIVE = 'kbms-clp/simpos/cal-esp.tar.Z'
PACKAGE = 'contrainte'                          # INSTALL 5 (HELD)
SRC_DIR = 'cal2.12/'
ME = '>sys>user>pmpsi'                          # simpos_fs.ME
HOME = ME + '>cal>cal_src'                      # INSTALL 3 "me:cal>cal_src" (HELD)
MENU_ITEM = '{"CAL", contrainte##cal}'          # INSTALL 15 (HELD)
DEBUGGER_ITEM = '{"CAL debugger", contrainte##cal_debugger}'   # INSTALL 15 (HELD)
DEB_DIR = 'deb2.12/'
T0 = time.time()


def say(text):
    print('%6.0fs %s' % (time.time() - T0, text), file=sys.stderr, flush=True)


_FILES = None


def archive():
    """{member: bytes} of the held archive, read in memory"""
    global _FILES
    if _FILES is None:
        import ifs_sweep as X
        _FILES = dict(X.archive(ARCHIVE))
    return _FILES


def text(member):
    import espc
    return espc.esplex.decode(archive()[member])[0].replace('\x00', '')


# The one named-class call of cal2.12 (ccmenu.esp:37, context_control_menu's
# create/3, overriding its nature's): `standard_popup_menu:create(Class,
# [items_list(Items)], Menu)`.  PRINTED (ESPtex program-e.tex:1489-1504,
# "Class method call with class name specified"): the named class's method
# is run with the receiver given, here the class object of
# context_control_menu, so the inherited create/3 makes the menu.  Since
# decision F6-7 (2026-12-11) espc compiles it as a send naming the class
# and kl0 runs that class's combined method (kl0.Machine.dispatch), so the
# held text is compiled as held; until then this run rewrote the call to a
# selector of its own and modelled it (OURS, removed).
NAMED_CALL = 'standard_popup_menu:create(Class, [items_list(Items)], Menu)'


def held_text(member):
    """the held file's text as compiled here: every file as held (the
    named-class call included, NAMED_CALL)"""
    return text(member)


# The tree menu's clear/1 (astree.esp draw_tree/2, redraw_tree/2: `:clear(
# Tree)` on a tree_menu, whose natures as_tree_menu, as_graphics_menu,
# inferior_window ... give only grmenu.esp:87-92's `before` demon, so the
# primary is a SIMPOS nature's; window.md §2.3 clear/1 "clear the window").
# Not in a shared stand-in: as_graphics is a nature of windows whose
# as_output already answers clear/1, and a second primary there is ORed
# with it (TM-388 §3.4): GOG's board, backtracking into it, ran ten times
# slower (MEASURED 2026-12-10).  So the primary is this OURS class's, and
# tree_menu's clear/1 is modelled as its combined method with that primary.
TREE_CLEAR = PACKAGE + '##cal_tree_menu_clear'
TREE_CLEAR_SRC = """class cal_tree_menu_clear has
instance
:clear(W) :- W!drawings := [], :redraw(W);
end.
"""


def tree_clear(m):
    """tree_menu's clear/1: its before demon, then TREE_CLEAR's primary
    (what was drawn dropped, the window drawn again).  OURS"""
    import copy
    co = m.lib.build(PACKAGE + '##tree_menu')
    meth = m.lib.send(co, 'instance', 'clear', 1)
    prim = m.lib.send(m.lib.build(TREE_CLEAR), 'instance', 'clear', 1)
    meth = copy.copy(meth) if meth is not None else copy.copy(prim)
    meth.primaries = list(prim.primaries)
    return m.run_combined(co, meth, None)


# The context window's parsing operator pool (cwindow.esp:50, :61
# `:get_parsing_operator(Window, Op)` on a context_window, a
# standard_io_window, which add_op/1 then gives CAL's operators; window.md
# §3 lists the pair; INTERPOLATED, body OURS as pmacs_window.esp's: a pool
# made at the first ask).  Not in the shared standard_io_window stand-in: a
# slot there lengthens the shell debugger's inspector of a
# standard_io_window (test_simpos_shell test_run_error, MEASURED
# 2026-12-11).  So an OURS class keeps the pools, one per window, and the
# context window's get/set are modelled as its class methods.
POOLS = PACKAGE + '##cal_context_window_pools'
POOLS_SRC = """class cal_context_window_pools has
attribute pools := [];
:get_parsing_operator(C, W, P) :- melt(C!pools, Ps), found(Ps, W, P0), !, P = P0;
:get_parsing_operator(C, W, P) :- :create(#operator_pool, P), :set_parsing_operator(C, W, P);
:set_parsing_operator(C, W, P) :- melt(C!pools, Ps), freeze([{W, P} | Ps], F), C!pools := F;
local
found([{W1, P1} | _], W, P) :- W1 == W, !, P = P1;
found([_ | L], W, P) :- found(L, W, P);
end.
"""


def pool_method(name):
    """context_window NAME/2 (get or set the pool) as POOLS's class method
    NAME/3 with the window as its first argument.  OURS"""
    def model(m):
        import kl0 as K
        p, w = m.x[0], m.x[1]
        m.x[0], m.x[1], m.x[2] = w, p, K.ClassRef(POOLS)
        co = m.lib.build(POOLS)
        return m.run_combined(co, m.lib.send(co, 'class', name, 3), None)
    return model


def sources():
    """cal2.12's ESP files (.esp, .slv), in name order (OURS order: the
    INSTALL catalogues *.esp then *.slv, step 9, and no class is defined
    twice, so the order does not choose between definitions)"""
    return sorted(n for n in archive() if n.startswith(SRC_DIR) and n.endswith(('.esp', '.slv')))


_COMPILED = None


def compile_package():
    """-> (templates, report)"""
    global _COMPILED
    if _COMPILED is None:
        import espc
        rep = dict(dropped=[], failed={}, refused=[])
        defs = []
        for name in sources():
            d, nerr = espc.parse_text(held_text(name), name)
            for line in espc.source_refusals(d, name):
                rep['dropped'].append('%s: %s' % (name, line))
            if nerr and not any(x.startswith(name) for x in rep['dropped']):
                rep['dropped'].append('%s: %d items not parsed' % (name, nerr))
            defs += d
        ts, failed = espc.compile_classes(defs, PACKAGE)
        rep['failed'].update({'%s##%s' % (PACKAGE, c): str(e) for c, e in failed.items()})
        rep['refused'] += [(x.id, k, why, str(det)) for x in ts for k, why, det in x.refusals]
        _COMPILED = ts, rep
    return _COMPILED


_DEB = None


def compile_debugger():
    """deb2.12, the CAL debugger (INSTALL 4, 12: catalogued from
    me:cal>deb>install.esp, whose include/1 lines name every file but
    install.esp itself), compiled into contrainte -> (templates, report)"""
    global _DEB
    if _DEB is None:
        import espc
        rep = dict(dropped=[], failed={}, refused=[])
        defs = []
        for name in sorted(n for n in archive() if n.startswith(DEB_DIR) and n.endswith('.esp')
                           and n != DEB_DIR + 'install.esp'):
            d, nerr = espc.parse_text(held_text(name), name)
            rep['dropped'] += ['%s: %s' % (name, x) for x in espc.source_refusals(d, name)]
            if nerr:
                rep['dropped'].append('%s: %d items not parsed' % (name, nerr))
            defs += d
        ts, failed = espc.compile_classes(defs, PACKAGE)
        rep['failed'].update({'%s##%s' % (PACKAGE, c): str(e) for c, e in failed.items()})
        rep['refused'] += [(x.id, k, why, str(det)) for x in ts for k, why, det in x.refusals]
        _DEB = ts, rep
    return _DEB


def login_com_text(held, debugger=False):
    """this session's login.com: the CAL item after the second column's
    last, the package contrainte for the held user (OURS places)"""
    anchor = '{"(Pseudo)Multi-PSI Installer",user##multi_psi_installer}'
    pkg = 'package :- user .'
    assert held.count(anchor) == 1, 'login.com: the second column\'s last item moved'
    assert held.count(pkg) == 1, 'login.com: the package line moved'
    held = held.replace(pkg, 'package :- %s .' % PACKAGE)
    items = MENU_ITEM + (',\n           ' + DEBUGGER_ITEM if debugger else '')
    return held.replace(anchor, anchor + ',\n           ' + items)


# The table of a term's variables that gett/4 gives (S6, 2026-12-27).
# HELD USAGE: the shape CAL takes apart, control.esp:532 and :646-665 --
# `CVI == []` when the term has no variable, else `second(CVI, CVI_1)` and
# var_list/2 gathers the strings (the names) in the vector CVI_1 and in the
# stack vectors in it.  This model's own table is a list of {Name, Var}
# (kl1graph_simpos.py term_of_line, OURS), which second/2 refuses, so CAL
# could not run a goal with a capital variable.  For CAL's machine the table
# is {variables, {variables, Name, Var, ...}} (OURS but for what CAL reads),
# and get_variable/5 looks a name up in it.
def variable_tree(m):
    import kl0 as K
    LINE = ('simpos##pmacs_window', 'class', 'term_of_line', 6)
    GET = ('simpos##symbolizer', 'class', 'get_variable', 5)
    line = m.models[LINE]
    if getattr(line, 'cal_tree', False):
        return
    TAG = K.Atom('variables')

    def term_of_line(m):
        vo, m.x[4] = m.x[4], K.Var()
        got = m.x[4]
        line(m)
        out, t = [], K.deref(got)
        if isinstance(t, K.Var) or t is K.NIL:
            return None if m.unify(vo, t) else m.fail()
        while isinstance(t, K.Cons):
            out += K.deref(t.args[0]).args
            t = K.deref(t.args[1])
        return None if m.unify(vo, K.Vec([TAG, K.Vec([TAG] + out)])) else m.fail()

    def get_variable(m):
        """:get_variable(#symbolizer, ^Var, Name, Vi, ^Vo), a name in the tree"""
        name, t = K.deref(m.x[1]), K.deref(m.x[2])
        el = K.deref(t.args[1]).args[1:] if isinstance(t, K.Vec) else []
        for i in range(0, len(el), 2):
            if K.deref(el[i]).text == name.text:
                return m.proceed() if m.unify(m.x[0], el[i + 1]) and m.unify(m.x[3], t) else m.fail()
        raise K.Refusal('simpos', 'symbolizer get_variable/5: %r is not in the tree' % (name,))
    term_of_line.cal_tree = True
    m.models[LINE], m.models[GET] = term_of_line, get_variable


def install(m, debugger=False, fgcs88=False):
    """INSTALL on machine M; DEBUGGER: with steps 4 and 12, deb2.12 and
    its system-menu item (the `debugger` route, 2026-12-13; the other
    routes as before)"""
    import chal
    import mendels
    import simpos_fs as FS
    import txtstrct
    ts, rep = compile_package()
    if not hasattr(m, 'catalogue'):
        m.catalogue = {}
    for t in ts:
        m.lib.add(t)
        m.catalogue[t.id] = dict(text=None, file=None, version=None, object=True)
    for n in sorted(archive()):
        if n.startswith(SRC_DIR) and not n.endswith('/'):
            txtstrct.put_file(m, HOME, n[len(SRC_DIR):], text(n))
    if fgcs88:                      # demonstration 5B's programs, in cal.init's current_dir
        for n in FGCS88_PRINTED:
            txtstrct.put_file(m, HOME, n, fgcs88_program(n))
        txtstrct.put_file(m, HOME, 'countp.cal', fgcs88_program('count.cal', False))
    txtstrct.put_file(m, ME, 'cal.init', text(SRC_DIR + 'cal.init'))
    f = chal.file_entry(m, 'login.com')
    chal.set_text(m, f, login_com_text(FS.text_of(m.get_slot(f, 'contents').codes()), debugger))
    if debugger:
        for t in compile_debugger()[0]:
            m.lib.add(t)
            m.catalogue[t.id] = dict(text=None, file=None, version=None, object=True)
        for n in sorted(archive()):
            if n.startswith(DEB_DIR) and not n.endswith('/'):
                txtstrct.put_file(m, ME + '>cal>deb', n[len(DEB_DIR):], text(n))
    mendels.install_fonts(m)
    mendels.substitute_font(m, 'kanji_cal.font', 'kanji_16.font')
    import espc
    ts, failed = espc.compile_text(TREE_CLEAR_SRC, PACKAGE)
    assert not failed, failed
    for t in ts:
        m.lib.add(t)
    m.models[(PACKAGE + '##tree_menu', 'instance', 'clear', 1)] = tree_clear
    ts, failed = espc.compile_text(POOLS_SRC, PACKAGE)
    assert not failed, failed
    for t in ts:
        m.lib.add(t)
    for n in ('get_parsing_operator', 'set_parsing_operator'):
        m.models[(PACKAGE + '##context_window', 'instance', n, 2)] = pool_method(n)
    variable_tree(m)


# ---------------------------------------------------------------- the session
SYSTEM_MENU = (640, 560)
POS = {                         # MEASURED on the drawn screens (--png)
    'cal_item': (977, 637),
    'cal_debugger_item': (977, 653),
    'cal_window': (270, 380),       # inside the CAL window, below the context pane (cal_esp_2_cal.png)
}
# users_manual.tex ch. 3 (HELD): the keyboard cursor is in the CAL window
# (step 5; here a click selects it, OURS: this model selects the window
# shown last, the context tree's); Fig. 1's goal; then the linear solver's
# example session, ch. 7 "Examples" (lines 2121-2165, PRINTED there), goal
# by goal, after ch. 3's `solver(smplx).` (the solver whose cprint/4
# writes the answers; it also clears the context tree to its root).  The
# transcript's first goal starts `smplx:clear`; the held smplx212.slv has
# no clear/4 (its class methods: init, positive, negative, max, min,
# normalize, cprint, constr), so it is left out (FINDING: the transcript
# is of an earlier smplx; OURS route change).  After each answer CAL writes "? " and reads a key: ";" asks for
# another solution (ch. 3 "Goal Sequence"); RETURN, any other key, ends
# it (OURS key choice); ch. 3 Fig. 3's halt. ends CAL.
def goal(stage, text):
    return (stage, ['type ' + text, 'key enter', 'quiet', 'key enter', 'quiet'])


SESSION = [('select', ['click l %d %d' % POS['cal_window'], 'quiet']),
           goal('fig1', 'alg:x^2+y^2 = 2.'),
           ('solver', ['type solver(smplx).', 'key enter', 'quiet']),
           goal('smplx_constr', 'smplx:y=< -x+5, smplx:9>=x+3*y.'),
           goal('smplx_max1', 'smplx:max(x+2*y).'),
           goal('smplx_max2', 'smplx:max(2*x+y).'),
           goal('smplx_min', 'smplx:min(x+y).'),
           goal('smplx_max3', 'smplx:max(x+y).'),
           ('halt', ['type halt.', 'key enter', 'quiet'])]


def command(stage, text):
    # a command (users_manual.tex 4.4.1) answers without the "? " prompt
    return (stage, ['type ' + text, 'key enter', 'quiet'])


# users_manual.tex ch. 4.4.1 "Operations on contexts through CAL window"
# (HELD prose, no printed transcript; F6 eleventh milestone): after Fig.
# 1's goal a second algebraic goal (OURS input) makes context no2; then
# retrieve, context, save, all_clear, load and halt as 4.4.1 names them.
# The manual's syntax `context(``Context name'')`: the held exe/4 asks the
# atom's string (control.esp:293-298), so the name is typed as an atom
# (a string answers " no"); save/load take a string (:351, :364).
CONTEXTS = SESSION[:2] + [goal('alg2', 'alg:x+y=3.'),
                          command('retrieve', 'retrieve.'),
                          command('context', 'context(no1).'),
                          command('save', 'save("ctx").'),
                          command('all_clear', 'all_clear.'),
                          command('load', 'load("ctx").'),
                          command('context2', 'context(no2).'),
                          ('halt', ['type halt.', 'key enter', 'quiet'])]
# the CAL debugger (2026-12-13): its system-menu item, INSTALL 15's second
# line (HELD), one row under CAL's (MEASURED on the drawn menu); how far
# it runs is psi/readme/cal_esp.md "The CAL debugger"
DEBUGGER = []
# ESP goals typed to CAL (S6, 2026-12-27): users_manual.tex ch. 7's grammar,
# <Normal Goal> ::= ... | <ESP Goal>; the held exe_goal/6 (control.esp:560-
# 603) runs `{Goal, ...}` and `:Method(Object, ...)` by `:interpret(
# #interpreter, ...)`.  The goals themselves are OURS (the manual prints none).
# FINDING: a `:send` with goals after it always answers ` no`: the held clause
# (control.esp:565-571) unifies the receiver with its own argument Obj, the CAL
# object (`'=..'(Term,[F,Obj|List])`); so a send comes last, or in braces
ESP_GOALS = [SESSION[0],
             goal('esp_add', '{add(3,4,X)}.'),
             goal('esp_either', '{(X=1;X=2),X>1}.'),
             goal('esp_send', '{:create(#list,L),:add_last(L,cal)},:get_last(L,X).'),
             goal('esp_then_cal', '{multiply(2,3,N)},alg:x=N+1.'),
             ('halt', ['type halt.', 'key enter', 'quiet'])]
# FGCS'88 demonstration 5B (2026-12-27): four sessions of CAL 0.1 with their
# programs, goals and answers, PRINTED: docs/nonlocal/lit/fgcs/1988/
# FGCS88jp-demo/88jDEMO05b.pdf, folios 5B-2 to 5B-4.  FGCS88_PRINTED is the
# page's text (its double-struck or-sign written \/, its overbar ~);
# fgcs88_program() is the translation to the held 2.12's language, by rule:
#   - a constraint names its solver before it, not after: `L=R:alg` ->
#     `alg:L=R` (users_manual.tex ch. 7, <Constraint> ::= <Solver>:<..>);
#   - 5B-2's first program names none (0.1 took it as algebraic); 2.12 reads
#     a bare `=` as ESP's unification (control.esp exe_goal), so `alg:` is
#     written.
# The commands: 0.1 `[-'ham.cal'].`, 2.12 `["ham.cal"].` -- a string, since
# translate/4 asks string/3 (control.esp), and without `-`, which in 2.12
# opens Pmacs on the file first (users_manual.tex 4.3.2); and `solver(bool).`
# before the Boolean goals, since 2.12 writes the answer with the window's
# solver (exe_end/2), which 0.1 had no command for on the page.
FGCS88_PRINTED = {
    'ham.cal': """:- public horseandman/4.

horseandman(Men,Horses,Heads,Legs) :-
    Heads = Men + Horses,
    Legs  = 2*Men + 4*Horses.
""",
    'lag.cal': """:- public ex/3.
:- public lag/2.

ex(F,Constraint,Vars) :-
        lag(Constraint,Lag),
        difs(Vars,F,Lag).

lag([],0) :- !.
lag([L=R|Cs],Mult*(L-R)+Lag) :-
        L=R:alg,!,
        lag(Cs,Lag).

difs([],_,_) :- !.
difs([Var|Vars],F,Lag) :- !,
        dif(F,Var)=dif(Lag,Var):alg,!,
        difs(Vars,F,Lag).
""",
    'cross.cal': """:- public cross/4.

cross(X,Y,A,B) :-
        I3 = X & Y:bool,    I4 = ~X \\/ I3:bool, I5 = ~Y \\/ I3:bool,
        I8 = ~I4 \\/ I3:bool,I9 = ~I5 \\/ I3:bool,
        A = I4 & I11:bool,  I11 = I8 \\/ I9:bool,B = I5 & I11:bool.
""",
    'count.cal': """:- public circuit/8.

circuit(X1,X2,X3,X4,X5,Y1,Y2,Y3) :-
    I1=X1&X2:bool,    I2=X1\\/X2:bool,   I3=X3&X4:bool,
    I4=X3\\/X4:bool,   I5= ~I1:bool,     I6= ~I2:bool,
    I7= ~I3:bool,     I8= ~I4:bool,     I9=I1\\/I3:bool,
    I10=I1&I3:bool,   I11=I6\\/I8:bool,  I12=I6&I8:bool,
    I13= ~X5:bool,    I14=I5&I2:bool,   I15=I7&I4:bool,
    I16= ~I14:bool,   I17= ~I15:bool,   I18=I15\\/I16:bool,
    I19=I14\\/I17:bool,I20=I14\\/I15:bool,I21=I16\\/I17:bool,
    I22=I9&I4&I2&X5:bool,
    I23=I11&I7&I5&I13:bool,
    I24=X5&I18&I19:bool,
    I25=I13&I20&I21:bool,
    I26=I22\\/I10:bool,I27=I26\\/I23\\/I2:bool,
    Y1=I26:bool,      Y2= ~I27:bool,          Y3=I24\\/I25:bool.
"""}
# the page's goals and answers: (file, solver, goal, answer lines)
FGCS88_GOALS = [
    ('ham.cal', 'alg', 'ham:horse_and_man(m,h,4,10).', ['m = 3', 'h = 1']),
    ('lag.cal', 'alg', 'lag:ex(x^2+y^2,[x+y=a],[x,y]).', ['y = 1/2*a', 'x = 1/2*a']),
    ('cross.cal', 'bool', 'cross:cross(a,b,x,y).', ['y = a', 'x = b']),
    ('count.cal', 'bool', 'count:circuit(1,0,1,1,0,y1,y2,y3).', ['y1 = 0', 'y2 = 1', 'y3 = 1']),
    ('count.cal', 'bool', 'count:circuit(x1,x2,x3,x4,x5,1,0,1).',
     ['x1 = 1', 'x2 = 1', 'x3 = 1', 'x4 = 1', 'x5 = 1'])]


# FINDINGS on the page: 5B-2 calls horse_and_man/4 and lists horseandman/4;
# 5B-4 lists I27=I26\\/I23\\/I2, with which its own first answer (y2 = 1) is
# wrong: the CESP CAL's sample/bool/count.cal (IFS No.14, HELD), the same
# circuit, has I12.  The files are corrected so; countp.cal is as printed.
FGCS88_CORRECTED = {'ham.cal': ('horseandman', 'horse_and_man'), 'count.cal': (r'\/I2:', r'\/I12:')}


def fgcs88_program(name, corrected=True):
    """the printed program NAME in 2.12's language (the rules above)"""
    import re
    t = FGCS88_PRINTED[name]
    if corrected and name in FGCS88_CORRECTED:
        t = t.replace(*FGCS88_CORRECTED[name])
    if name == 'ham.cal':
        return re.sub(r'(?m)^    (?=Heads|Legs)', '    alg:', t)
    return re.sub(r'([^\s,][^:,\n]*(?:\([^)]*\)=dif\([^)]*\))?):(alg|bool)', r'\2:\1', t)


def _fgcs88_route():
    out, solver, seen = [SESSION[0]], 'alg', set()
    goals = FGCS88_GOALS + [('countp.cal', 'bool', FGCS88_GOALS[3][2].replace('count:', 'countp:'), None)]
    for i, (name, slv, text, _answer) in enumerate(goals):
        n = '%d_%s' % (i + 1, name[:-4])
        if name not in seen:
            seen.add(name)
            out.append(('load_' + n, ['type ["%s"].' % name, 'key enter', 'quiet', 'quiet']))
        if slv != solver:
            solver = slv
            out.append(('solver_' + slv, ['type solver(%s).' % slv, 'key enter', 'quiet']))
        else:                       # each session of the page starts afresh
            out.append(('clear_' + n, ['type all_clear.', 'key enter', 'quiet']))
        out.append(goal('goal_' + n, text))
    return out + [('halt', ['type halt.', 'key enter', 'quiet'])]


FGCS88 = _fgcs88_route()
ROUTES = {'start': SESSION, 'contexts': CONTEXTS, 'debugger': DEBUGGER, 'esp': ESP_GOALS, 'fgcs88': FGCS88}


def script(upto=None, route='start'):
    """[(stage, lines)] of the session ROUTE (simpos_live script lines)"""
    out = [('menu', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet'])]
    if route == 'debugger':
        out.append(('cal_debugger', ['click l %d %d' % POS['cal_debugger_item'], 'quiet']))
    else:
        out.append(('cal', ['click l %d %d' % POS['cal_item'], 'quiet']))
    out += ROUTES[route]
    if upto:
        names = [n for n, _ in out]
        if upto in names:
            out = out[:names.index(upto) + 1]
    return out


def run(upto=None, route='start'):
    """Run the session (fuzclust.run's form).  -> (session, stop, {stage:
    frame rows})"""
    import simpos_live as SL
    import tutorial
    events, t, pos, marks = [], 0, None, []
    for name, lines in script(upto, route):
        ev, t, pos = tutorial.compile_lines(lines, t, pos)
        events += ev
        marks.append((len(events), name))
    inp = SL.Input()
    sess = SL.Session(SL.Screen(None))
    install(sess.m, route == 'debugger', route == 'fgcs88')
    frames, texts = {}, {}
    sess.cal_texts = texts
    pending = list(marks)
    state = {'i': 0}

    def next_batch():
        while pending and pending[0][0] <= state['i']:
            name = pending.pop(0)[1]
            frames[name] = list(sess.dev.frame.rows)
            texts[name] = window_texts(sess.m)
            say('stage %s' % name)
        while state['i'] < len(events):
            ev = events[state['i']]
            state['i'] += 1
            if ev[1] == 'Q':
                return inp.quiet(ev[0])
            inp.take(ev)
        while pending:
            name = pending.pop(0)[1]
            frames[name] = list(sess.dev.frame.rows)
            texts[name] = window_texts(sess.m)
        return None
    stop = sess.run(next_batch)
    while pending:
        name = pending.pop(0)[1]
        frames[name] = list(sess.dev.frame.rows)
        texts[name] = window_texts(sess.m)
    return sess, stop, frames


WINDOWS = {'cal': PACKAGE + '##cal_window'}


def window_texts(m):
    """{'cal': text}: the text of the CAL window (a pmacs_window: its interpreter's
    original buffer, read from the buffer's slots without running the
    machine, so it can be read between inputs: standin/
    editor_text_buffer.esp's gap buffer, `buf` with the gap at gap ..
    gap_end, `length` codes in all); a window not on the coordinator's
    list (killed, or not made yet) is left out.  OURS"""
    import kl0 as K
    import knov
    out = {}
    found = []
    todo = [K.deref(m.get_slot(K.ClassRef('simpos##coordinator'), 'windows'))]
    while todo:
        t = todo.pop()
        while isinstance(t, K.Cons):
            w = K.deref(t.args[0])
            t = K.deref(t.args[1])
            if isinstance(w, K.Instance):
                found.append(w)
                try:
                    todo.append(K.deref(m.get_slot(w, 'inferiors')))
                except Exception:
                    pass
    for w in found:
        if w.cid == PACKAGE + '##tree_menu' and 'tree_drawings' not in out:
            try:
                d = K.deref(m.get_slot(w, 'drawings'))
            except Exception:
                continue
            n = 0
            while isinstance(d, K.Cons):
                n, d = n + 1, K.deref(d.args[1])
            out['tree_drawings'] = n
    for key, cid in WINDOWS.items():
        for w in found:
            if w.cid != cid or key in out:
                continue
            try:
                b = K.deref(m.get_slot(K.deref(m.get_slot(w, 'interpreter')), 'original_buffer'))
                buf = K.deref(m.get_slot(b, 'buf'))
                gap, end = K.deref(m.get_slot(b, 'gap')), K.deref(m.get_slot(b, 'gap_end'))
                n = K.deref(m.get_slot(b, 'length'))
            except Exception:
                continue
            codes = buf.codes() if isinstance(buf, K.Str) else []
            codes = (codes[:gap] + codes[end:])[:n]
            out[key] = knov.jis_text(codes)
    return out


def where(sess):
    import disc
    return disc.where(sess)


def main(argv):
    if argv and argv[0] == 'run':
        import tutorial
        upto = argv[argv.index('--upto') + 1] if '--upto' in argv else None
        route = argv[argv.index('--route') + 1] if '--route' in argv else 'start'
        sess, stop, frames = run(upto, route)
        print('stop:', stop)
        if '--report' in argv:
            import json
            dots = {k: sum(bin(v).count('1') for v in rows) for k, rows in frames.items()}
            r = dict(stages=list(frames), where=where(sess), dots=dots, texts=sess.cal_texts)
            print('report: ' + json.dumps(r, ensure_ascii=False))
            return 0
        for w in where(sess)[:8]:
            print('  at', w)
        if '--png' in argv:
            out = argv[argv.index('--png') + 1]
            os.makedirs(out, exist_ok=True)
            for i, name in enumerate(frames):
                tutorial.png(frames[name], os.path.join(out, '%s_%d_%s.png' % ('cal_debugger' if route == 'debugger' else 'cal_esp', i + 1, name)))
        return 0
    if argv and argv[0] == 'compile':
        ts, rep = compile_package()
        print('%d classes, %d dropped, %d failed, %d refused' % (
            len(ts), len(rep['dropped']), len(rep['failed']), len(rep['refused'])))
        for x in rep['dropped']:
            print('dropped', x)
        for c, e in rep['failed'].items():
            print('failed', c, e)
        for r in rep['refused']:
            print('refused', *r)
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
