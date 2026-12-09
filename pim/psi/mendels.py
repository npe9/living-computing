#!/usr/bin/env python3
"""MENDELS (IFS No.61) on PIMOS and SIMPOS together: the KL1 half on
PIMOS (ref/pimm/pimm.py, from the shell's prompt), the ESP half on the
PSI (psi/kl0.py, compiled by psi/espc.py), linked as the real system
linked them, by the FEP's string I/O (fep#create_string_io, 601, and
its io, 620) to an ESP class of the package `mendel`.  OURS.

    python3 -I psi/mendels.py live PROMPT.pkl [--route doc|prompt|execute] [--answer TEXT ...]
                              [--record TAPE] [--png FILE] [--actions JSON] [--budget N]
                              [--blinks K]
        PROMPT.pkl: the machine at the shell's prompt (ref/pimm/
        ifs_sweep.py's header).  The archive's files served as
        readme.e/install.e put them; shell.com1's lines typed.  --route
        doc (default): mendel.pac served in >sys>user>MENDEL>KL1, the
        task directory set there (shell.com1:22-23), so package/2 reads
        the package name from the file; --route prompt: the sweep row's
        lines (no mendel.pac), so package.kl1's read_window asks
        `package>>` and --answer is typed there; --route execute
        (2026-12-03): doc plus the OURS relink adapter (mdl_comp.kl1,
        compiled by one typed line), the held shell.com2 as shell.com,
        the OURS take file fmnet.com and PIMOS's windows on the PSI
        (psi/readme/mendels_execute_plan.md "E2 finished, E3, E4");
        --blinks K: on the execute route, PNGs of the first K blink
        frames (watch_blinks) beside --png.  --actions JSON: a file
        holding a drive's actions (psi/mendels_drive.py; the pinned tape
        keeps its own under `actions`), given after the scripted picks;
        --budget N: PIMOS's instruction budget (200,000,000).
    python3 -I psi/mendels.py replay TAPE [--key LINE ...] [--lenient] [--png FILE]
        the PSI side alone, fed PIMOS's packets from TAPE (the user's
        lines USER_LINES, or each --key; --lenient: PIMOS sends nothing
        once the PSI's packets leave the tape's, for a shorter dialogue's
        frame, e.g. --key '>sys>user>MENDELuser' for the path dialog)
    python3 -I psi/mendels.py compile
        the package's ESP half compiled; the dropped and refused items

The link.  package.kl1's ckcreate_esp_device/2 and main.kl1's
mendel_loader/3 ask PIMOS's string_io device for `create(Name, D)`,
Name "mendel##mendel_esp_device", "mendel##mendel_loader",
"mendel##esp_utility" (package.kl1:105-117, 124-133; main.kl1:24-36):
PIMOS sends the FEP 601 with that name, and the PSI's held
pimfep##pimos_string_io_invoker makes an instance of the class it names
(psi/readme/espc_steps_3f.md "The string-I/O recipe").  Each class is an heir of
pimfep##as_pimos_string_io_device (esp_device.esp:7-8, loader.esp:7-8,
esp_util.esp:7-8) and answers io(Code, String) by its :io/4.  The bridge
(psi/fep_bridge.py's, OURS) carries 601 and every later message to such
a device.  Since the FEP store step (2026-11-28) it carries PIMOS's file
and directory devices (201-205, BRIDGED) too: the held pimos_file and
pimos_directory answer them from the PSI's tree, one store as on the
real machine (row_files places the KL1 files there).  The rest (the
timer, the shell's window, devices opened before the checkpoint) stays
ref/pimm/fep.py's.
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))
import espc  # noqa: E402
from espc import esplex  # noqa: E402
import fep_bridge as FB  # noqa: E402
import kl0 as K  # noqa: E402
import simpos_fs as FS  # noqa: E402

ARCHIVE = 'exper-apps/pimos/mendels.tar.Z'
T0 = time.time()


def say(text):
    print('%6.0fs %s' % (time.time() - T0, text), file=sys.stderr, flush=True)


# -- the ESP half -------------------------------------------------------------

def esp_sources():
    """{base name: text} of the archive's ESP files (mendels/*.esp and the
    one whose name the tar cut short, main_reduce.es), read in memory"""
    import ifs_sweep as X
    files = X.archive(ARCHIVE)
    out = {}
    for n, raw in sorted(files.items()):
        if n.startswith('mendels/') and (n.endswith('.esp') or n.endswith('.es')):
            out[os.path.basename(n)], _e = esplex.decode(raw)
    return out


def compile_package():
    """The package `mendel` (install.e Step 5-6: every ESP file catalogued
    into it) compiled as one unit.  -> (templates, report): report lists
    every item dropped by the parser and every predicate espc refuses, so
    nothing vanishes silently (espc.compile_text's rule, kept as a report
    here: the held source is not edited)"""
    defs, dropped = [], []
    for name, text in esp_sources().items():
        d, nerr = espc.parse_text(text, name)
        for line in espc.source_refusals(d, name):
            dropped.append('%s: %s' % (name, line))
        if nerr and not any(x.startswith(name) for x in dropped):
            dropped.append('%s: %d items not parsed' % (name, nerr))
        defs += d
    ts, failed = espc.compile_classes(defs, 'mendel')
    refused = [(t.id, k, why, str(detail)) for t in ts for k, why, detail in t.refusals]
    return ts, dict(dropped=dropped, failed={c: str(e) for c, e in failed.items()},
                    refused=refused)


# -- the PIM/m side -------------------------------------------------------------

LINES_DOC = ['package:define(mendel,user) .', 'setenv task:package = mendel .',
             'setenv task:directory = ">sys>user>MENDEL>KL1" .',
             'setenv task:home = ">sys>user>MENDEL>KL1" .',
             'load(">sys>user>MENDEL>mendel.exe") .',
             'relink([mendel,tableau_main,execute_main,mdl_compiler,mendel_package,esp_utility,'
             'graph,decomp,net,scc,prim])', 'mendel .']


# The execute route (MENDELS E2-E4, 2026-12-03): the doc route plus the
# relink adapter, the KL1 shell's startup file and the simulation's take
# file, and PIMOS's windows on the PSI.
#
# THE RELINK ADAPTER (OURS; the owner's decision, 2026-12-03, in-session:
# one labelled OURS KL1 adapter in MENDELS's mdl_comp.kl1 relink/4, the
# same kind as LOAD_ADAPTER; PIMOS stays as held).  The held PIMOS 4.0
# relink:do answers `normal(Loaded)` (pimos.tar.Z src/library/utility/
# relink.kl1:559 flush(...,Status) -> loader/modtbl.kl1:274-277
# check_flush, HELD-SOURCE), while MENDELS, written for PIMOS V3.0, tests
# the bare atom `normal` (pimosman Eman/e-proginfo.tex:476-477, relink:do
# answers `normal`, PRINTED).  relink/4's Result has three consumers, each
# testing the atom: execute.kl1 go/2 (:13-15), mdl_comp.kl1 compile_fmnet/2
# (:134) and mendelmain.esp:531-546 phase(execute_exit(ObjL,R)) (through
# main.kl1 call_KL1/2).  So the adapter is at their common source,
# relink/4 (mdl_comp.kl1:162-166): Result0 from relink:do reduced to the
# atom by relink_result/2.  The file is the held mdl_comp.kl1 with that one
# hunk replaced (RELINK_HELD -> RELINK_OURS, checked to apply once); it is
# compiled into the package by a typed line after mendel.exe's load
# (ADAPTER_LINE, OURS) and relinked by shell.com1:39's own relink, which
# names mdl_compiler.  The held source on disk is not changed.
RELINK_HELD = (b"        relink:do(RLinkL,STDO,STDM,Result),\n"
               b"        merge({STDO,STDM},STD).\n")
RELINK_OURS = (b"        relink:do(RLinkL,STDO,STDM,Result0),\n"
               b"        relink_result(Result0,Result),\n"
               b"        merge({STDO,STDM},STD).\n")
RELINK_RESULT = b"""
%----           OURS adapter (not in the held MENDELS; 2026-12-03)
% PIMOS 4.0 relink:do answers normal(Loaded) (relink.kl1:559,
% modtbl.kl1:274-277, HELD-SOURCE); MENDELS for PIMOS V3.0 tests the
% atom normal (e-proginfo.tex:476-477, PRINTED).  relink/4 above passes
% relink:do's Status through here.

relink_result(normal(_),Result) :-
        true |
        Result = normal.
relink_result(normal,Result) :-
        true |
        Result = normal.
relink_result(abnormal,Result) :-
        true |
        Result = abnormal.
"""
ADAPTER_PATH = '>sys>user>MENDEL>KL1>mdl_comp.kl1'
ADAPTER_LINE = 'compile(["mdl_comp.kl1"]) .'


def adapter_source():
    """the held mendels/mdl_comp.kl1 with relink/4's one hunk replaced and
    relink_result/2 appended (the adapter above): its raw (JIS) bytes"""
    import ifs_sweep as X
    raw = X.archive(ARCHIVE)['mendels/mdl_comp.kl1']
    if raw.count(RELINK_HELD) != 1:
        raise ValueError('mendels: the held relink/4 hunk is not found once')
    return raw.replace(RELINK_HELD, RELINK_OURS) + RELINK_RESULT


def row_for(route, answers=()):
    """the sweep row (ifs_rows.py mendels) for --route prompt, or the
    documented installation for --route doc (readme.e:18-28, install.e:
    'Copied Files'; shell.com1:20-23, 39-44); --route execute: doc plus
    the execute route's files and line (above, EXECUTE_FILES)"""
    import ifs_sweep as X
    row = dict(X.ROWS['mendels'])
    if route in ('doc', 'execute'):
        row['serve'] = [(r'^mendels/mendel\.exe$', '>sys>user>MENDEL>'),
                        (r'^mendels/mendel\.pac$', '>sys>user>MENDEL>KL1>'),
                        (r'^mendels/mdllibrary\.exe$', '>sys>user>MENDELuser>SYSTEM>')]
        row['typed'] = list(LINES_DOC)
    if route == 'execute':
        row['serve'] = row['serve'] + [ent for ent in EXECUTE_SERVE]
        row['extra'] = [(ADAPTER_PATH, adapter_source())] + list(EXECUTE_EXTRA)
        i = row['typed'].index('load(">sys>user>MENDEL>mendel.exe") .')
        row['typed'].insert(i + 1, ADAPTER_LINE)
        row['windows'] = True
    row['typed'] = list(row['typed']) + list(answers)
    return row


# the execute route's held files: shell.com2, the KL1 directory's
# shell.com (install.e "Copied Files": shell.com2.1 ( shell.com.1 ), and
# readme.e:150-185 under KL1).  The shell MENDELS opens on execute
# (execute.kl1:14, shell:go) takes home("shell.com") at its start (PIMOS
# shell.kl1:283-284 makeSTK(normal, ...)); task:home is the KL1 directory
# (shell.com1:23), so this is the file it reads: empty in the archive (0
# bytes, HELD), so the new shell does not start MENDELS again
EXECUTE_SERVE = [(r'^mendels/shell\.com2$', '>sys>user>MENDEL>KL1>shell.com')]
# the execute route's OURS files besides the adapter: the take file of
# manual.j:291 (§4 (6) [1], `take"fmnet"` typed in the "Shell for ..."
# window).  It is not held: not in the archive, not written by any held
# MENDELS code (the writers name TEMP>fmnet.dat, fmnet.tsl and fmnet.kl1
# only: link_data.esp:35, fmnet_data.esp:60, fmnet.esp:23).  PIMOS's take
# looks for it in the task directory, first as `fmnet`, then `fmnet.com`
# (shell.kl1 makeDevReq/makeDev, OBSERVED 2026-12-03: two 201s on
# >sys>user>MENDEL>KL1>fmnet and >...>fmnet.com, both answered 5, then
# "Unable to open take-file "fmnet" .").  Its one command (INFERENCE):
# fmnet.kl1's only public goal go/0, the held runtime the execute phase
# relinks (mdl_comp.kl1:164, [fmnet,common,interface|ObjNmL]), named as
# shell.com1:42 names mendel's (`mendel .`)
TAKE_PATH = '>sys>user>MENDEL>KL1>fmnet.com'
TAKE_TEXT = (b'/* OURS (INFERENCE): the take file of manual.j:291, not held */\n'
             b'fmnet .\n')
EXECUTE_EXTRA = [(TAKE_PATH, TAKE_TEXT)]


def row_files(row):
    """The row's files as the PSI's file tree holds them: [(absolute
    path, 16-bit codes)].  A file served to an absolute directory goes
    there (the doc route: install.e "Copied Files", readme.e:18-28, HELD
    placement); any other in the home directory (longrun_ipl.HOME, the
    sweep's convention).  The codes are the bytes ref/pimm/fep.py's store
    gave PIMOS for the same file (ifs_sweep: an object file byte for byte,
    a text file longrun_ipl.home_bytes of its EUC form), two bytes a code
    high byte first (simpos_fs.codes_of), so PIMOS reads what it read
    before the FEP store step (OURS: the archive is a Unix copy, the
    PSI's own words are not held)"""
    import re
    import ifs_sweep as X
    import longrun_ipl as L
    out = []
    for ent in row.get('serve', ()):
        pat, rename = ent[0], ent[1]
        files = X.archive(ent[2] if len(ent) > 2 else row['archive'])
        for n in sorted(n for n in files if re.search(pat, n)):
            raw = files[n]
            if rename and rename.startswith('>') and not rename.endswith('>'):
                path = rename           # a file served under another name
            elif rename and rename.startswith('>'):
                path = rename + os.path.basename(n)
            elif rename and rename.endswith('/'):
                raise ValueError('mendels: a served tree (%r) is not placed in the PSI tree' % rename)
            else:
                path = L.HOME + '>' + (rename or os.path.basename(n))
            data = raw if X.is_object(raw) else L.home_bytes(X.jis_to_euc(raw))
            if len(data) % 2:
                raise ValueError('mendels: %s has an odd number of bytes' % n)
            out.append((path, FS.codes_of(data)))
    for path, raw in row.get('extra', ()):
        # the execute route's OURS text files, read as a served text file
        out.append((path, FS.codes_of(L.home_bytes(X.jis_to_euc(raw)))))
    return out


# The FEP store step (2026-11-28): PIMOS's file and directory devices are
# the PSI's.  On the real system PIM/m's FEP was the PSI, so PIMOS's
# files were SIMPOS's (docs/fep_services.md §6: 201-203 are the held
# pimfep##pimos_file's read_open/10, write_open/10, append_open/10, 204
# and 205 pimos_directory's directory/10 and make_directory/10).  Until
# this step the bridge passed only 601 to the PSI and fep.py answered the
# files from a store of its own (the sweep runner's), which did not have
# the PSI's directories: mdl_comp.kl1 del_file/3's 204 on
# >sys>user>MENDELuser>TEMP was answered 5 and PIMOS aborted the MENDELS
# job.  Now a device PIMOS makes by any of these codes is the PSI's
# (fep_bridge.BridgeFep.packet's rule, by command code: no path is
# looked at) and the held handlers answer from the PSI's tree
# (psi/simpos_fs.py, the files row_files places), through the SIMPOS
# methods psi/simpos_files.py models.  A device made before the
# checkpoint (the syslog's 203, pimos.conf ...) stays fep.py's: its
# creation was answered there (OURS)
BRIDGED = (FB.fepm.CREATE_STRING_IO, 201, 202, 203, 204, 205)


def bridged_codes(row):
    """the FEP codes whose devices are the PSI's for ROW: BRIDGED, and on
    the execute route (row['windows'], 2026-12-03) also 104, PIMOS's
    windows (fep_bridge's window M4 rule): the shell execute.kl1:14 opens
    is drawn by the held pimfep window classes on the PSI and read from its
    keyboard.  The doc route keeps BRIDGED, so doc.json re-records as
    before (checked by tools/mendels_retape.py, 2026-12-03).
    A window made before the checkpoint (the console) stays fep.py's
    (BridgeFep.packet: a known device)"""
    return BRIDGED + ((FB.fepm.CREATE_WINDOW,) if row.get('windows') else ())


class PimSide:
    """PIMOS from the prompt checkpoint; its Fep made a bridge: a device
    made by 601, and since the FEP store step by 201-205 (a file or a
    directory), is the PSI's (fep_bridge.BridgeFep.packet); the rest (the
    timer, the shell's window) as the sweep runner serves it"""

    def __init__(self, pkl, row, budget=200_000_000):
        import ifs_sweep as X
        import lockstep_shell as ls
        import longrun_ipl as L
        m, loaded, _i, kind = ls.load(pkl)
        assert kind == 'prompt'
        m.ahead = False
        m.heap_limit = X.HEAP_LIMIT
        m.gc_paths = None
        # the row's files are the PSI's (row_files), not fep.py's
        self.served = [p for p, _c in row_files(row)]
        dev = m.fep
        dev.__class__ = type('MendelsFep', (FB.BridgeFep,), dict(BRIDGED=bridged_codes(row)))
        dev.bridged, dev.to_psi = set(), []
        dev.open_file = L.kernel_file
        dev.list_dir = L.home_listing
        typed = row['typed']
        dev.script = [('getl', ln) for ln in typed]
        m.tr = X.Capped(budget)
        self.m, self.dev, self.log0 = m, dev, len(dev.log)

    def run(self):
        import pimm
        m, dev = self.m, self.dev
        skips = 0
        while True:
            try:
                m.run(limit=10 ** 12)
            except pimm.Suspend:
                pass
            if m.scsi_poll():
                skips = 0
                continue
            if m.alarm_var is not None:
                skips += 1
                if skips > 100:
                    raise pimm.Unimplemented('100 alarms in a row with nothing else to do')
                m.alarm_skip()
                continue
            skips = 0
            if dev.to_psi:
                break
            if not dev.idle():
                break
            say('pim: a typed line at %d instructions' % m.tr.instructions)
        out, dev.to_psi = dev.to_psi, []
        return out

    def window(self):
        return ''.join(t for _d, t in self.dev.log[self.log0:])


# -- the PSI side -------------------------------------------------------------

# The PSI user pmpsi registered a second time, with the password the
# prompt checkpoint's login gave PIMOS: that login was fep.py's scripted
# one, RP "" (fep.LOGIN), where fep_bridge's own run logs in through the
# PSI with RP "pmpsi" (psi/readme/boot_route.md step 3n; simpos_fs.mount registers that
# one).  The held pimos_string_io_invoker identifies the 601's user and
# password with the PSI's (as_pimos_device > simpos_user > user
# identify/4; OBSERVED 2026-11-27: with only "pmpsi" registered, 601 is
# answered 5 and get_class_object/3 is never reached).  OURS, as both
# passwords are: no source gives either
CHECKPOINT_PASSWORD = ''


# The PSI's directories that MENDELS's installation makes (install.e
# Step 1, its "Directory Structure"; readme.e:18-28): HELD placement.
# They are made empty (OURS), but for the held files HELD_FILES places in
# SYSTEM and PARTS (below); the path window checks that the user directory and its four
# subdirectories exist (init_path.esp check_pathname2/3, get_sysDIRs/3)
INSTALLED_DIRS = ['>sys>user>MENDEL', '>sys>user>MENDEL>ESP', '>sys>user>MENDEL>KL1',
                  '>sys>user>MENDELuser', '>sys>user>MENDELuser>PARTS',
                  '>sys>user>MENDELuser>SYSTEM', '>sys>user>MENDELuser>TEMP',
                  '>sys>user>MENDELuser>USER']
# What the user types into the ESP half's windows (OURS: readme.e:37-39
# "please input a parent directory of user files like
# >sys>user>MENDELuser"; then `y` to init_path.esp's "OK?(y/n)>")
USER_LINES = ['>sys>user>MENDELuser', 'y']
# The title step (2026-11-28; OURS input, as a driver clause is): the
# title screen writes "please return" and reads one code (title.esp:55-57,
# HELD), so the user's next batch is one RETURN (13), typed at the next
# moment both sides are idle after the lines above (no process ready, and
# PIMOS has nothing for the PSI) while the selected window shows that
# prompt (asks_return/1), on the coordinator's event stream, the
# path the live view's keyboard takes (tools/simpos_live.py); the
# coordinator gives a key to the selected window (coordinator.esp key/3),
# here the title screen (PsiSide.title_window records which).  No held
# document scripts it (readme.e:33-39, manual.e, install.e: the user path
# only); the screen's own prompt asks for it
TITLE_LINES = ['']
TITLE_PROMPT = 'please return'


def asks_return(m):
    """The gate for TITLE_LINES (OURS): the coordinator's selected window
    is a standard_io_window whose newest line is TITLE_PROMPT (title.esp:55
    putl/2), so the keys go to the screen that asks for them"""
    w = K.deref(m.get_slot(K.ClassRef('simpos##coordinator'), 'selected'))
    if getattr(w, 'cid', None) != 'simpos##standard_io_window':
        return False
    t = K.deref(m.get_slot(w, 'transcript'))
    return isinstance(t, K.Cons) and getattr(K.deref(t.args[0]), 'text', None) == TITLE_PROMPT


# The Top Menu's first pick (2026-11-28; OURS input, as TITLE_LINES is).
# After the title step MENDELS waits in phase.esp top_menu/0's
# :read_window(#mendel_window, ...) (:91), a read of the base's shared
# buffer (mendel_win.esp read_window/2, :1112-1126).  manual.j:127:
# "コマンドは，全てマウスクリックによって入力します．以降★はマウスの左ボタン
# によるクリック，選択を表します" (every command is a mouse click; a star is
# a left click); :158: a phase name of the Top Menu clicked moves to that
# phase.  The procedure followed (the lead's decision): manual.j §4
# (:212-294) in its printed order, its first, §4 (1) 原子オブジェクト作成
# (ｂｉｎｄフェーズ), 《一般のオブジェクトの作成》 (:215-223), step [1] (:221):
# "bindフェーズへ移動するため，Top Menuのbindを★（change faze?にはYesを★）"
# (to move to the bind phase, click bind of the Top Menu; Yes at
# "change phase?").  No "change phase?" menu comes from the top phase:
# mendel_main check_phase/2 finds check(top, Next, 1) (mendelmain.esp
# :305), and chk_shori(_, _, 1) (:348-351) sets the phase without asking
# (only Shori 2, :353-360, shows chk_phase); so no Yes is clicked.  Step
# [2] (:222) is "図形エディタのcreate等により，MENDELネットを作成（→MENDEL
# ネット作成）": make a MENDEL net, which §4 does not name, and the section
# it points to (:326-373, outside §4) names no port, method or state, no
# name to type ([2] of each: "システムウィンドウで名前を入力") and no
# position ([3]): the net is the owner's to draw (owner decision
# 2026-11-28), so the run stops at the first choice of it (below,
# BIND_CREATE_AT).  So the user's next batch is
# one left click on the Top Menu's `bind`, at its place as the held
# create_phase_window/6 lays the menu out (mendel_win.esp:522-539, a
# multi_column_menu_with_superior_input_buffer of 12 one-item columns in
# the phase window; the stand-in's look, standin/as_menu.esp: each column
# its longest item plus one cell each side): `bind` is the second column,
# x 459-524 (after "Top Menu:", 121 dots from the inside's x 338), y 22-37
# (one test_11 line plus 2), OBSERVED as the rectangle set_item_status/3
# reverses after the click; its centre (491, 29).  Typed at the next
# moment both sides are idle after the RETURN, and only while the held
# read waits (top_menu_waits/1)
MANUAL_PROCEDURE = ('manual.j:222', '§4 (1) 《一般のオブジェクトの作成》 [2] 図形エディタのcreate等により，'
                    'MENDELネットを作成: its first click, 図形エディタのcreateを★ (§5 :329 ...), '
                    'after [1] (:221) Top Menuのbindを★')
TOP_MENU_BIND_AT = (491, 29)
# The graphic editor's `create` (2026-11-28; OURS input).  Step [2]
# (manual.j:222) "図形エディタのcreate等により，MENDELネットを作成": the graphic
# editor's title is the BIND line, `BIND clear create flash garnet utility
# exit` (manual.j:135, :324: every element but a subobject is made "by the
# BIND window's title commands"), and each recipe of section 5 starts with
# the same click, "[1] 図形エディタのcreateを★" (:329, :338, :346, :354,
# :371), before it names what to create.  So the run gives that one click,
# and stops at the menu it opens (bind_win.esp:15-23, 110-115: the
# temporary_menu `create` with extern_port, extern_method, port, method,
# or, state, read by bind_window/2): the item chosen there, its name and
# its place are the net, the owner's to draw (owner decision 2026-11-28:
# the owner draws the net in the live view; agents do not choose one).
# The place: the bind title is a multi-column menu (create_bind_title/6,
# make_bind_items(normal, ...), mendel_win.esp:556-603) whose inside is
# (338, 42), 938 x 16 (OBSERVED at the bind step's stop, the stand-in's
# inside_rectangle/5); in the as_menu stand-in's look (each column its
# longest item plus one cell each side, test_11's 11-dot cell) "BIND ",
# "clear" and " " are 77, 77 and 33 dots, so `create` is x 525-612, y
# 42-57; its centre (569, 50).  Given at the next idle moment after the
# bind pick, while piping/2's read waits (bind_waits).  It reaches
# bind_window/2 only since espc compiles equal/2 (compare_name/2,
# bind_win.esp:447-452; espc.COMPARE_BUILTINS): before, espc refused
# bind_window/2 and the click was refused
BIND_CREATE_AT = (569, 50)
TOP_PICKS = [(['mouse', 'l', TOP_MENU_BIND_AT[0], TOP_MENU_BIND_AT[1]], 'top_menu'),
             (['mouse', 'l', BIND_CREATE_AT[0], BIND_CREATE_AT[1]], 'bind')]


def chain(regs, depth=80):
    """A process's registers (kl0 Machine.registers()) as the code ids of
    its instruction and continuations, innermost first"""
    pc, k = regs[0], regs[3]
    out = [getattr(pc[0], 'id', pc[0])] if pc and pc[0] != 'halt' else []
    while k and k != ('halt',) and len(out) < depth:
        out.append(getattr(k[0], 'id', k[0]))
        env = k[2]
        k = env.cont if env is not None else None
    return out


def waiting_chains(m):
    """The chains of every waiting process: the saved ones, and the one
    whose wait called the idle hook (its registers still the machine's)"""
    out = [chain(regs) for _p, regs in m.saved.values()]
    if m.pc and m.pc[0] != 'halt':
        out.append(chain(m.registers()))
    return out


def read_waits(m, caller):
    """A process waits in mendel_window's read_window (mendel_win.esp
    :1112-1126, the base's shared buffer) called from CALLER's class (its
    innermost MENDELS frames)"""
    for c in waiting_chains(m):
        own = [x for x in c if isinstance(x, str) and x.startswith('mendel##')]
        if own[:3] == ['mendel##mendel_window', 'mendel##mendel_window', caller]:
            return True
    return False


def top_menu_waits(m):
    """The gate of the Top Menu pick (OURS): the held read of the Top
    Menu, phase.esp top_menu/0's (:91) in mendel##phase_window"""
    return read_waits(m, 'mendel##phase_window')


def bind_waits(m):
    """The gate of a pick in the bind phase (OURS): the held read of
    piping.esp piping/2 (:25-27) in mendel##piping"""
    return read_waits(m, 'mendel##piping')


def bind_menu_waits(m):
    """A menu of the graphic editor's title is open and its read waits
    (bind_win.esp bind_window/2, :104-136: show/1, then read/2 of the
    temporary_menu; the create step's stop, not a gate): a process waits
    in a stream's get called from mendel##bind_window, under piping/2"""
    for c in waiting_chains(m):
        own = [x for x in c if isinstance(x, str) and x.startswith('mendel##')]
        if own[:3] == ['mendel##bind_window', 'mendel##bind_window', 'mendel##piping']:
            return True
    return False


GATES = dict(top_menu=top_menu_waits, bind=bind_waits)


# The font MENDELS opens that no held file holds: `font:kanji_16.font`
# (mendel_win.esp create_kanji_font/1, title.esp, lib_win.esp, ...) is not
# in psdpim's FONT.DIR, whose seven fonts have no kanji (simpos_fs.py's
# `font:` placement).  Without it font create/3 fails (font.esp,
# INFERENCE) and mendel_window's create_window/1 with it.  Since
# 2026-12-09 it is a real 16-dot JIS font, psi/kanji_font.py's
# file (held grape_16 glyphs, Shinonome 16 for level 2), placed in >sys>font by
# install_fonts; before, its name was entered for test_11.font's file and
# every kanji drew test_11's missing box.  SUBSTITUTE_FONTS (name entered
# for a held font's file) is now empty here; kl1graph keeps its own.
SUBSTITUTE_FONTS = []


def install_fonts(m):
    """>sys>font>kanji_16.font placed (psi/kanji_font.py install), then any
    SUBSTITUTE_FONTS entered: the fonts every IFS application run opens
    (MENDELS, KNOV, TXTSTRCT, the CSP)."""
    import kanji_font
    kanji_font.install(m)
    for name, held_font in SUBSTITUTE_FONTS:
        substitute_font(m, name, held_font)


def _entries(m, d):
    t, out = K.deref(m.get_slot(d, 'entries')), []
    while isinstance(t, K.Cons):
        e = K.deref(t.args[0])
        out.append((K.deref(e.args[0]).text, K.deref(e.args[1])))
        t = K.deref(t.args[1])
    return out


def substitute_font(m, name, held_font):
    """NAME entered in >sys>font for HELD_FONT's file (OURS, above)."""
    d = m.get_slot(K.ClassRef('simpos##directory'), 'root')
    for part in FS.FONT.strip('>').split('>'):
        d = dict(_entries(m, d))[part]
    f = dict(_entries(m, d))[held_font]
    m.set_slot(d, 'entries', K.Cons(K.Vec([K.Str(name), f]), m.get_slot(d, 'entries')))


# The archive's user-defined files, placed as install.e's "Copied Files"
# says (HELD placement, install.e Step 2: "example*.kl1, *.med, *.mdl,
# *.save ( DIR PARTS )", "tree.* ( DIR SYSTEM )"); the MENDEL user
# directory is the one USER_LINES types.  Their text is HELD (the
# archive's bytes, ASCII, newline 0x0a), made 16-bit JIS words as the
# PSI's text files are (simpos_fs.codes_of; OURS: the archive is a Unix
# copy, so the PSI's own words are not held).  object_lib restore/1
# reads tree.obj and tree.key at start-up (object_lib.esp:29-31, 321-325;
# obj_tree.esp:1011-1020: example1-3 are its library's objects).  The
# archive has no tree.field, so field_tree restore/2 takes its "file not
# exist" clause (field_tree.esp:446-447): HELD absence, not ours
USER_DIR = '>sys>user>MENDELuser'
# PARTS (install.e:55-58, "example*.kl1 / *.med / *.mdl / *.save ( DIR
# PARTS )"): placed since the edit-the-expanded-object step (2026-12-01),
# when the EXPAND drive's expand first read PARTS (top_down.esp:217-222
# check_file(Name, save|mdl, _)); before, expand found no file and took
# load_expand_data/5's `data` clause, an empty object.  All twelve are
# plain ASCII (checked: bytes.decode('ascii') on each).
HELD_FILES = [('mendels/tree.obj', 'SYSTEM'), ('mendels/tree.key', 'SYSTEM')] + [
    ('mendels/example%d.%s' % (n, ext), 'PARTS')
    for n in (1, 2, 3) for ext in ('kl1', 'med', 'mdl', 'save')]


def text_codes(raw):
    """The 16-bit JIS words of ASCII text RAW (espc.jis_code; 0x000a a
    newline, as simpos_fs.codes_of measured on login.com)."""
    return [0x0a if ch == '\n' else espc.jis_code(ch) for ch in raw.decode('ascii')]


def install_held_files(m):
    """HELD_FILES entered in the MENDEL user directory (above)."""
    import ifs_sweep as X
    files = X.archive(ARCHIVE)
    root = m.get_slot(K.ClassRef('simpos##directory'), 'root')
    for name, sub in HELD_FILES:
        d = root
        for part in (USER_DIR + '>' + sub).strip('>').split('>'):
            d = dict(_entries(m, d))[part]
        base = name.rsplit('/', 1)[1]
        raw = files[name]
        f = K.make_instance(m, 'simpos##binary_file')
        m.set_slot(f, 'name', K.Str(base))
        m.set_slot(f, 'version', 1)
        m.set_slot(f, 'size', len(raw))
        m.set_slot(f, 'full_name', K.Str('%s>%s>%s.1' % (USER_DIR, sub, base)))
        m.set_slot(f, 'directory', d)
        s = K.Str('')
        s.set_codes(text_codes(raw))
        m.set_slot(f, 'contents', s)
        m.set_slot(d, 'entries', K.Cons(K.Vec([K.Str(base), f]), m.get_slot(d, 'entries')))


def install_row_files(m, files):
    """FILES, [(absolute path, codes)] (row_files), entered in the PSI's
    tree, each in its directory, which must exist (INSTALLED_DIRS)."""
    root = m.get_slot(K.ClassRef('simpos##directory'), 'root')
    for path, codes in files:
        dpath, base = path.rsplit('>', 1)
        d = root
        for part in dpath.strip('>').split('>'):
            d = dict(_entries(m, d))[part]
        f = K.make_instance(m, 'simpos##binary_file')
        m.set_slot(f, 'name', K.Str(base))
        m.set_slot(f, 'version', 1)
        m.set_slot(f, 'size', 2 * len(codes))
        m.set_slot(f, 'full_name', K.Str('%s.1' % path))
        m.set_slot(f, 'directory', d)
        s = K.Str('')
        s.set_codes(codes)
        m.set_slot(f, 'contents', s)
        m.set_slot(d, 'entries', K.Cons(K.Vec([K.Str(base), f]), m.get_slot(d, 'entries')))


class PsiSide(FB.PsiSide):
    """fep_bridge's PSI side (the boot program, the held front end on two
    streams, the coordinator), no login typed, the package `mendel`
    added to the library; since the FEP store step the route's KL1 files
    (row_files) in its tree, where PIMOS reads them"""

    def __init__(self, keys=USER_LINES, max_steps=50_000_000, route='doc', then=TITLE_LINES,
                 picks=TOP_PICKS, source=None):
        ts, failed = espc.compile_text(FB.BOOT, 'simpos')
        assert not failed
        mts, self.report = compile_package()
        lib = K.load_six()
        for t in espc.standins() + ts + mts:
            lib.add(t)
        m = K.Machine(lib, max_steps=max_steps)
        saved = FS.EMPTY_DIRS
        FS.EMPTY_DIRS = list(saved) + INSTALLED_DIRS
        try:
            FS.mount(m)
        finally:
            FS.EMPTY_DIRS = saved
        install_fonts(m)
        install_held_files(m)
        install_row_files(m, row_files(row_for(route)))
        m.reset()
        U = K.ClassRef('simpos##user')
        for _ in m.solve_send(U, 'register', [K.Str(FS.USER), K.Str(CHECKPOINT_PASSWORD),
                                              K.Atom('general'), U]):
            break
        (prog,) = K.call_class_method(m, 'simpos##b3n_boot', 'create', [K.Var()])[0]
        (fi,) = K.call_class_method(m, 'simpos##stream', 'create', [K.Var()])
        (fo,) = K.call_class_method(m, 'simpos##stream', 'create', [K.Var()])
        self.fe_in, self.fe_out = fi[0], fo[0]
        m.set_slot(prog, 'fe_in', self.fe_in)
        m.set_slot(prog, 'fe_out', self.fe_out)
        self.script = dict(login=FB.key_script(*keys), shell=[])
        self.user = [FB.event(j) for j in self.script['login']]
        self.shell = [FB.event(j) for j in self.script['shell']]
        self.user_at = self.shell_at = None
        # the next batch (TITLE_LINES), given at the next idle moment
        # after the first; the exchange it was given at and the window
        # selected then (the coordinator's, which the keys go to)
        self.later = [FB.event(j) for j in FB.key_script(*then)] if then else []
        self.later_at = self.title_window = self.title_frame = self.title_log = None
        # the batches after it (TOP_PICKS), one click each, each given at
        # the next idle moment while the held read it is for waits (its
        # gate, GATES); the exchange each was given at, the frame and the
        # device log's length then
        self.picks = [(FB.event(j), gate) for j, gate in picks] if picks else []
        self.pick_at, self.pick_frames, self.pick_logs = [], [], []
        # the live view's events (tools/simpos_live.py --program mendels):
        # SOURCE() is asked for a batch at each idle moment once the
        # scripted batches are given, and answers [event] or None (the end)
        self.source = source
        self.windows, self.getl, self.exchanges = set(), False, 0
        self.m, self.prog = m, prog
        if PHASE_WATCH:
            watch_phase(m)
        self.adapted = []

    def run(self, exchange):
        """fep_bridge's run, PIMOS's packets passed through
        adapt_load_answer (below) on their way into the PSI: the tape
        keeps what PIMOS sent"""
        def adapted(from_psi):
            out = []
            for raw in exchange(from_psi):
                new = adapt_load_answer(raw) if LOAD_ADAPTER else raw
                if new != raw:
                    self.adapted.append((raw, new))
                out.append(new)
            if (not out and not self.user and self.later and self.user_at is not None
                    and asks_return(self.m)):
                # both sides idle again and the selected window asks for
                # RETURN (OURS, TITLE_LINES): the idle hook gives self.user
                # next, as it gave the first batch
                self.user, self.later = self.later, []
                self.later_at = self.exchanges + 1
                self.title_window = K.deref(self.m.get_slot(K.ClassRef('simpos##coordinator'),
                                                            'selected'))
                import windev
                self.title_frame = windev.png_bytes(windev.device(self.m).frame)
                self.title_log = len(windev.device(self.m).log)
            elif (not out and not self.user and not self.later and self.picks
                  and self.later_at is not None and GATES[self.picks[0][1]](self.m)):
                # idle again after the RETURN (or the pick before), and the
                # held read the next pick is for waits (OURS, TOP_PICKS):
                # the pick goes on the same stream
                ev, _gate = self.picks.pop(0)
                self.user = [ev]
                import windev
                self.pick_at.append(self.exchanges + 1)
                self.pick_frames.append(windev.png_bytes(windev.device(self.m).frame))
                self.pick_logs.append(len(windev.device(self.m).log))
            elif (not out and not self.user and not self.later and not self.picks
                  and self.source is not None):
                # the live view (OURS): the viewer's events, on the same
                # stream; None ends the run as the PSI waits
                b = self.source()
                if b:
                    self.user = list(b)
            return out
        return super().run(adapted)


# The load answer adapted (OURS adapter, 2026-11-28).  The KL1 half's
# call_KL1/2 for load_library passes load:do/4's Status on as it is
# (main.kl1:140-144: `Message = loaded_library(Result)`), while for
# compile1 and save_library it reduces normal(X) to a bare `normal` itself
# (main.kl1:116-120, 135-139).  The ESP half's phase/2 has clauses for
# loaded_library(normal) and loaded_library(abnormal) only
# (mendelmain.esp:382-389).  The PIMOS manual (V3.0, November 1991,
# pimosman Eman/e-proginfo.tex:494-497, PRINTED) says of load:do/4: "The
# atom normal will be returned in the argument Status if the loading
# completes normally, and the atom abnormal will be returned otherwise"
# (unload:do/5 beside it, :504-507, "normal(FullPathName)"), and install.e
# :22-24 names PIMOS 3.0 as MENDELS's OS.  The PIMOS this repository runs
# (pimosobj's 3.6 objects; the held 4.0 source, src/library/loader/
# modtbl.kl1:274-277 check_flush) answers normal(Loaded), the module list:
# OBSERVED here, `loaded_library(normal([mendel:: example1,...]))`.  No
# held source reduces it (searched: every `:- module load` and every
# caller of load:do in pimos.tar.Z and the 348 IFS/ICOT archives, the only
# other being strtgysh's unrelated vload.kl1; MENDELS's KL1 and ESP
# halves; the V3.0 English manual read; man15.ps and man30.j.ps, IFS
# manuals/pimos, searched as PostScript strings only, no load:do/4 entry
# found).  So it is a version mismatch between MENDELS (written to the
# V3.0 manual) and the loader we run; that PIMOS 3.0's loader itself
# answered a bare `normal` is INFERENCE (its code is not held).  The
# adapter puts in the PSI, in place of exactly that string, the string
# MENDELS's own held no-file branch makes PIMOS send (mdl_comp.kl1:43-54,
# `Result = normal`; OBSERVED byte for byte 2026-11-28 by a live run with
# no mdllibrary.exe: io(0, "loaded_library(normal)")).  Any other
# loaded_library(...) string is refused loudly.  The tape keeps PIMOS's
# own string (the adapter runs after the exchange)
LOAD_ADAPTER = True
LOAD_ANSWER = 'loaded_library(normal)'


def adapt_load_answer(raw):
    """RAW, a packet from PIMOS; an io (620) whose string is
    loaded_library(normal([Package:: Module, ...])) -> the same io with
    LOAD_ANSWER; any other loaded_library string but LOAD_ANSWER and
    loaded_library(abnormal) refused; every other packet as it is"""
    import re
    import struct
    p = FB.show(raw)
    if p[2] != 620 or not isinstance(p[4], bytes):
        return raw
    text = FB.fepm.unjis(p[4])
    if not text.startswith('loaded_library('):
        return raw
    if text in (LOAD_ANSWER, 'loaded_library(abnormal)'):
        return raw
    if not re.fullmatch(r'loaded_library\(normal\(\[(\w+:: \w+)(,\w+:: \w+)*\]\)\)', text):
        raise K.Refusal('mendels', 'load answer not adapted: %r' % text)
    return struct.pack('>ii', p[0], p[1]) + FB.fepm.pack_message([620, p[3], FB.fepm.jis(LOAD_ANSWER)])


# The held phase/2 failing (OURS watch, 2026-11-27).  mendel_main's exec/3
# runs `phase(Class, Current_phase)` (mendelmain.esp:242-248) on the phase
# get_phase/2 read back; phase/2's clauses (mendelmain.esp:379-568) cover
# loaded_library(normal) and loaded_library(abnormal) only (`phase(Class,_)`
# at :569 is the last body goal of the compiled1 clause above it: :568 ends
# in a comma), and the held PIMOS 4.0 load:do answers normal(Modules)
# (pimos src/library/unloader/load.kl1:57 check_status(normal(_), ...);
# MENDELS's own no-file branch, mdl_comp.kl1:43-54, answers the bare
# `normal`), so loaded_library(normal([mendel::example1, ...])) matches no
# clause.  exec/3, esp_go/3 and esp_control/2 then fail, and call_esp/3's
# `repeat` (esp_device.esp:31-42) retries with Inst!message unchanged: the
# whole of create/1 and resume/0 runs again (OBSERVED 2026-11-27 before
# this watch: create_window/1's re-entry clause, mendel_win.esp:110-148).
# That retry backtracks over everything create/1 and resume/0 bound, and
# the stand-ins keep pure data in slots (menu items, text rows), which the
# ESP manual forbids ("The slot can contain only atomic data and inpure
# data. Pure data has its value released by backtracking", program-e.tex
# :1899, PRINTED): their items come back unbound (OBSERVED: every menu of
# the zone) and the second pass is not evidence about MENDELS.  So the run
# stops where phase/2 fails, before anything is undone.  The watch fires
# whenever phase/2 fails as a whole; its text says "has no clause for"
# because that is this run's case (phase/2's heads read, mendelmain.esp:
# 379-568): a failure in the last clause's body would be worded the same.
PHASE_WATCH = True


def watch_phase(m):
    """m.fail wrapped: phase/2 of mendel##mendel_main failing as a whole
    (the failure leaves it: the choice point taken is not one of its
    clauses) is a refusal, raised before the unwind (OURS)."""
    import bisect
    orig, keys = m.fail, {}

    def pred(pc):
        code = pc[0] if pc else None
        if not hasattr(code, 'preds'):
            return None, None
        ks = keys.get(code.id)
        if ks is None:
            ks = keys[code.id] = sorted(code.preds)
        i = bisect.bisect_right(ks, pc[1]) - 1
        return code.id, (code.preds[ks[i]].name if i >= 0 else None)

    def fail():
        here = pred(m.pc)
        # a choice point left above phase/2's entry barrier (B0) by a goal
        # of its body (a send that left alternatives, e.g. the menus' in
        # set_item_status/3) keeps the failure inside the call: Prolog
        # retries it, then phase's next clause (MENDELS's execute step,
        # 2026-12-02: phase(Class,execute) at the root fails at
        # mendelmain.esp:480 `ObjName \== ****` with such choice points
        # above it, and :522's `ERR: Current is root` follows).  OURS
        if here == ('mendel##mendel_main', 'phase') and len(m.stack) <= int(m.b0):
            alt = pred(m.stack[-1].alt) if m.stack else (None, None)
            if alt != here:
                raise K.Refusal('mendels', 'held mendel##mendel_main phase/2 has no clause for %s '
                                '(call_esp/3 would retry the same message)' % (K.resolve(m.x[1]),))
        orig()
    m.fail = fail


# The blink watch (OURS, MENDELS's simulation step, 2026-12-03).  fmparts
# (fmparts.esp:13) starts in blink_mode `quick` and nothing held changes it
# (set_blink_mode/2, :24-32, has no caller in the archive), so each firing
# is one io from fmnet's blinking/4 (fmnet.kl1:118-124) and blink_graphic/3
# (fmparts.esp:115-121) turns the method on and off inside it: a frame
# taken when both sides are idle never shows a lit transition.  The watch
# takes the frame at the moment display_com's cancel_change_method/4
# (dis_com.esp:477-498, the "off") is entered, i.e. with the method as
# change_color_method/4 (:297-327) drew it; it changes nothing in the run
BLINK_PRED = ('mendel##display_com', 'cancel_change_method', 4)


def watch_blinks(m, keep=0):
    """m.trace wrapped: at each entry of BLINK_PRED, (frame sha256, dots,
    PNG bytes or None) appended to the returned list (PNG kept for the
    first KEEP entries).  OURS."""
    import windev
    cid, name, arity = BLINK_PRED
    out, entries = [], {}
    orig = m.trace

    def tr(code, c):
        if orig:
            orig(code, c)
        if getattr(code, 'id', None) != cid:
            return
        ent = entries.get(id(code))
        if ent is None:
            ent = entries[id(code)] = {off for off, p in code.preds.items()
                                       if p.name == name and p.arity == arity}
        if m.pc[1] in ent:
            fr = windev.device(m).frame
            out.append((windev.pbm_sha256(fr), fr.count(),
                        windev.png_bytes(fr) if len(out) < keep else None))
    m.trace = tr
    return out


def live(pkl, route='doc', answers=(), record=None, actions=None, budget=200_000_000, blinks=0):
    """PIMOS live from PKL with the PSI side.  ACTIONS (2026-12-01,
    MENDELS compile step): a drive's actions (psi/mendels_drive.py
    Drive), given one at each idle moment after the scripted picks, as a
    replayed drive gives them; the recording keeps them (`actions`), so
    tools/mendels_retape.py re-records the same run.  OURS input.
    BLINKS: the blink watch's frames kept as PNG (watch_blinks; psi.blinks).
    A BUDGET other than the default is kept in the recording (`budget`):
    the execute route's simulation never ends by itself (2026-12-03)."""
    pim = PimSide(pkl, row_for(route, answers), budget=budget)
    source = None
    if actions is not None:
        import mendels_drive
        source = mendels_drive.Drive([tuple(a) for a in actions]).source
    psi = PsiSide(route=route, source=source)
    psi.blinks = watch_blinks(psi.m, keep=blinks) if route == 'execute' else []
    tape = []
    try:
        stop = psi.run(pim_exchange(pim, tape))
        stop = '%s: %s' % (stop.cause, stop.detail) if stop else None
    except Exception as e:      # the PIM/m side's stop (a FepError, the budget)
        stop = '%s: %s' % (type(e).__name__, e)
    result = dict(route=route, answers=list(answers), stop=stop, where=psi.where(),
                  window=pim.window()[-4000:], instructions=pim.m.tr.instructions,
                  exchanges=len(tape), title_at=psi.later_at, picks_at=psi.pick_at, screen=FB.screen(psi))
    if record:
        rec = dict(route=route, answers=list(answers), exchanges=tape, result=result)
        if actions is not None:
            rec = dict(route=route, answers=list(answers), actions=[list(a) for a in actions],
                       exchanges=tape, result=result)
        if budget != 200_000_000:
            rec = dict(rec, budget=budget)
            rec['exchanges'] = rec.pop('exchanges')     # last, as before
            rec['result'] = rec.pop('result')
        with open(record, 'w') as f:
            json.dump(rec, f, indent=1)
    return result, psi, pim


def replay(path, tape=None, keys=USER_LINES, lenient=False, then=TITLE_LINES,
           picks=TOP_PICKS, source=None, blinks=None):
    """the PSI side alone, fed the tape's packets from PIMOS; each packet
    the PSI sends checked against the live run's.  KEYS: the user's lines
    (the tape's run typed USER_LINES).  LENIENT: where the PSI's packets
    differ from the tape's, or the tape has no more, PIMOS is taken to
    send nothing (for a screen of a shorter dialogue, KEYS a prefix of the
    tape's); the run then ends as the PSI waits.  THEN: the next batch of
    lines (TITLE_LINES), typed at the next idle moment; () none.
    -> (stop, psi, left)"""
    if tape is None:
        with open(path) as f:
            tape = json.load(f)
    psi = PsiSide(keys=keys, route=tape.get('route', 'doc'), then=then, picks=picks, source=source)
    psi.blinks = watch_blinks(psi.m, keep=blinks) if blinks is not None else []
    left = list(tape['exchanges'])
    if os.environ.get('MENDELS_TRACE'):
        trail = psi.trail = []

        def tr(code, c):
            cid = getattr(code, 'id', code)
            if not trail or trail[-1] != cid:
                trail.append(cid)
                del trail[:-400]
        psi.m.trace = tr

    stop = psi.run(tape_exchange(psi, left, lenient))
    return stop, psi, left


def tape_exchange(psi, left, lenient):
    """PIMOS played from LEFT, a tape's exchanges (taken from it as they
    are used): replay()'s exchange (its LENIENT above; psi.diverged the
    exchange where the tape was left)"""
    psi.diverged = None
    # OURS bookkeeping (MENDELS's register-yes drive, 2026-12-01): the
    # packets the PSI sends once the tape is left, which no PIMOS answers
    # (test_mendels_drive.py reads the ESP device's last answer from them)
    psi.unanswered = []

    def exchange(from_psi):
        if lenient and (psi.diverged is not None or not left
                        or [r.hex() for r in from_psi] != left[0]['from_psi']):
            if psi.diverged is None:
                psi.diverged = psi.exchanges
            psi.unanswered.extend(from_psi)
            return []
        if not left:
            raise AssertionError('the PSI asks for an exchange the tape does not have')
        e = left.pop(0)
        got = [r.hex() for r in from_psi]
        if got != e['from_psi']:
            raise AssertionError('the PSI sent %r, the live run %r'
                                 % ([FB.show(r) for r in from_psi],
                                    [FB.show(bytes.fromhex(r)) for r in e['from_psi']]))
        return [bytes.fromhex(r) for r in e['to_psi']]
    return exchange


def pim_exchange(pim, tape):
    """PIMOS run live (PIM, a PimSide): live()'s exchange; each exchange
    appended to TAPE"""
    def exchange(from_psi):
        for raw in from_psi:
            say('psi > pim %r' % (FB.show(raw),))
            pim.dev.from_psi(raw)
        to_psi = pim.run()
        for raw in to_psi:
            say('pim > psi %r' % (FB.show(raw),))
        tape.append(dict(from_psi=[r.hex() for r in from_psi], to_psi=[r.hex() for r in to_psi]))
        return to_psi
    return exchange


def strings_io(tape):
    """The string-I/O messages of a tape, in order: ('>', dev, code, text)
    for PIMOS's io (620) to an ESP device, ('<', dev, status, text) for the
    PSI's answer to it; 601 creates as ('create', dev, name) and closes as
    ('close', dev)"""
    out, ios, made = [], set(), set()
    for e in tape['exchanges']:
        for h in e['to_psi']:
            p = FB.show(bytes.fromhex(h))
            if p[2] == 601:
                made.add(p[0])
                out.append(('create', p[0], FB.fepm.unjis(p[6])))
            elif p[2] == 620:
                ios.add(p[0])
                out.append(('>', p[0], p[3], FB.fepm.unjis(p[4])))
            elif p[2] == 60 and p[0] in made:
                # since the FEP store step the files' and directories'
                # devices are the PSI's too: their closes are files_io's
                out.append(('close', p[0]))
        for h in e['from_psi']:
            p = FB.show(bytes.fromhex(h))
            if p[0] in ios and len(p) > 3:
                out.append(('<', p[0], p[2], FB.fepm.unjis(p[3]) if isinstance(p[3], bytes) else p[3]))
    return out


def files_io(tape):
    """The file and directory devices of a tape (the FEP store step,
    2026-11-28: 201-205 are the PSI's), in the order PIMOS made them:
    (device, code, path, the PSI's status for the creation, [[command,
    its status] for each later request (231 with its wildcard; 70, the
    abort, has no reply: docs/fep_services.md 6.7)], bytes read by 210 in
    all, bytes written by 111 in all).  A device's replies come in the
    order of its requests."""
    devs, order = {}, []
    for e in tape['exchanges']:
        for h in e['to_psi']:
            p = FB.show(bytes.fromhex(h))
            if p[2] in BRIDGED[1:] and p[0] not in devs:
                d = devs[p[0]] = dict(row=[p[0], p[2], FB.fepm.unjis(p[6]), None, [], 0, 0], wait=[])
                d['wait'].append(d['row'])
                order.append(p[0])
            elif p[0] in devs:
                d = devs[p[0]]
                req = [p[2], FB.fepm.unjis(p[3])] if p[2] == 231 else [p[2]]
                d['row'][4].append(req)
                if p[2] == 111:
                    d['row'][6] += len(p[3])
                if p[2] != 70:
                    d['wait'].append(req)
        for h in e['from_psi']:
            p = FB.show(bytes.fromhex(h))
            if p[0] not in devs or not devs[p[0]]['wait']:
                continue
            d = devs[p[0]]
            req = d['wait'].pop(0)
            if req is d['row']:
                req[3] = p[2]
                continue
            req.append(p[2])
            if req[0] == 210 and len(p) > 3 and isinstance(p[3], bytes):
                d['row'][5] += len(p[3])
    return [tuple(devs[k]['row']) for k in order]


def png(psi, path):
    import windev
    with open(path, 'wb') as f:
        f.write(windev.png_bytes(windev.device(psi.m).frame))


def main(argv):
    if len(argv) > 2 and argv[1] == 'replay':
        keys = [argv[i + 1] for i, a in enumerate(argv) if a == '--key'] or USER_LINES
        stop, psi, left = replay(argv[2], keys=keys, lenient='--lenient' in argv)
        if '--png' in argv:
            png(psi, argv[argv.index('--png') + 1])
        print('stop: %s: %s' % (stop.cause, stop.detail) if stop else 'stop: none')
        print('where: %r' % (psi.where(),))
        print('exchanges left: %d' % len(left))
        if getattr(psi, 'trail', None):
            print('trail: ' + ' > '.join(map(str, psi.trail[-150:])))
        return 0
    if len(argv) > 2 and argv[1] == 'live':
        route = argv[argv.index('--route') + 1] if '--route' in argv else 'doc'
        answers = [argv[i + 1] for i, a in enumerate(argv) if a == '--answer']
        rec = argv[argv.index('--record') + 1] if '--record' in argv else None
        actions = None
        if '--actions' in argv:
            with open(argv[argv.index('--actions') + 1]) as f:
                actions = json.load(f)
        budget = int(argv[argv.index('--budget') + 1]) if '--budget' in argv else 200_000_000
        nb = int(argv[argv.index('--blinks') + 1]) if '--blinks' in argv else 0
        result, psi, _pim = live(argv[2], route, answers, rec, actions, budget, blinks=nb)
        for k, v in result.items():
            print('%s: %r' % (k, v))
        if psi.blinks:
            print('blinks: %d, the first %r' % (len(psi.blinks), psi.blinks[0][:2]))
            for i, (_h, _n, png_) in enumerate(psi.blinks):
                if png_ is not None and '--png' in argv:
                    with open('%s.blink%d.png' % (argv[argv.index('--png') + 1], i), 'wb') as f:
                        f.write(png_)
        if '--png' in argv:
            png(psi, argv[argv.index('--png') + 1])
        return 0
    if len(argv) > 1 and argv[1] == 'compile':
        ts, rep = compile_package()
        print('classes compiled: %d; failed: %d' % (len(ts), len(rep['failed'])))
        print('items dropped by the parser: %d' % len(rep['dropped']))
        for d in rep['dropped']:
            print('  ' + d[:200])
        print('predicates refused: %d' % len(rep['refused']))
        if '-v' in argv:
            for r in rep['refused']:
                print('  %s %s/%d: %s (%s)' % (r[0], r[1][0], r[1][1], r[2], r[3][:100]))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
