#!/usr/bin/env python3
"""MENDELS's bind-phase drives (psi/mendels_drive.py), pinned (2026-11-28;
moved 2026-11-30, the owner's two decisions, "Go").

The owner (2026-11-28): "quickcheck style drives to exercise the system
and figure out what we need to implement".  OURS: every action sequence
here is OURS input (mendels_drive.py's head); each starts where the
scripted run stops, the `create` menu open (mendels.TOP_PICKS).  Each pin
is a stop the drives found, kept so that a change that moves it shows
(psi/readme/mendels_drives.md "The marker stop and after", the ranked list):

  - NET, the fixed net (an internal port p1, then a state s1, manual.j
    §5 :338-348): all seven actions taken, the port and the state drawn
    (NET_FRAME, docs/simpos/screens/mendels_net.png), MENDELS waits in
    piping/2's read for the next pick.  On the way: marker.esp
    read_marker/4's marker methods (as_markers.esp), its read_sense/2
    poll giving way (basic_window.esp, kl0.py process_give_way), the
    port and the state drawn on the inferior graphic window
    (as_graphics.esp), draw_graph.esp's `:string(#wildcard, ...)`
    (mendels_simpos.py);
  - POLL, the port's name typed and nothing more: MENDELS polls in
    read_marker/4 and no input comes (the 'polls' signature, not a hang);
  - MOVE, POLL then a mouse move with no button: the marker follows the
    mouse (read_sense/2 does not block until an event; MOVE_DIFF, the
    rectangle of dots that differ from POLL's frame, OBSERVED);
  - EXTERN, an extern_port named p2: past setting.esp max_other/3 (a slot
    inside a structure, espc hoist_slots, new here) to a wait in the
    extern port window's read;
  - GARNET, garnet twice then the first item of its menu: past
    path_name.esp delete_path_name/2's `:delete(#directory, ...)`
    (simpos_files.py) and med_remake.esp save_file/7, which writes
    TEMP>$current.med through the standard_output_file stand-in
    (standin/standard_output_file.esp, simpos_files.py; 2026-11-30, the
    owner's "go"; GARNET_FILE, its bytes in the simulated store), past
    bind_win.esp's :setting_refresh(#draw_graphics, ..) (compiled since
    MENDELS's next gaps, 2026-11-30: divide_with_remainder/4, a float in
    a head) and draw_graph.esp's :refresh_data(#data_main) (compiled
    since minus/2 is blt 47, 2026-11-30: display_data_manager
    start_xy_width_xy/4) back to bind's read: MENDELS waits for the next
    pick;
  - MDL, seed 75's shrunk drive (a graphic click, bind's utility, its
    third item): object_mdl.esp write_mdl/1 (`FreeMethL == []` compiled
    since 2026-11-30) writes TEMP>$current.mdl through cpro_sys.esp
    tell/2 and the standard_output_file stand-in (putl/2, putb/3, putc/2,
    putt/2; MDL_FILES), then mdl_input.esp read/3 reads it back: past
    standard_input_file get_parsing_operator/2 (stood in 2026-11-30, OURS)
    and set_op/1's operator pool (mdl_ckutil.esp set_mdl_operator/1, five
    replaced) to gett/4, which reads it with that pool (psi/esp_reader.py,
    MENDELS's operator pool, 2026-11-30); set_data/4 takes the term;
    expand_mdl/1 runs to its end (compiled since the back-quote is read
    as TM-388 p.71, 2026-11-30: mk_pipe_meth/5's `(Name/_); its junk and
    data slots set, MDL_EXPAND_SLOTS) and MENDELS waits in the phase
    window's read;
  - BAD_NAME, a state named `out?` (OURS name): gett/2 FAILS on it
    (mendels_simpos.py, the owner's decision), bind_win.esp buffer/2's
    second clause gives MENDELS's own error message, MENDELS waits for
    the next name; the signature names the text gett/2 failed on;
  - IN, an extern_port named `in!`: since 2026-12-01 (the owner's
    decision, "Yes to both") gett/2 reads it with the buffer's pool,
    where extern.esp:99-102 put `!` (xf 200), as `!(in)`, not an atom
    (extern.esp testname/2 fails on it, no gett/2 failure); extern.esp
    goes on with the name `in`, an inport, and polls in read_marker/4 for
    its place (before: gett/2 failed on `in!`, the same place);
  - OR, an or-method named `in!` then `m1` (OURS names): gett/2 fails on
    `in!` and MENDELS writes its own `ERR: 'in!' not match`, asks again;
    `m1` is placed at the mouse and drawn, a triangle (draw_polygon/5)
    painted rough_dotted (paint/5) (as_graphics.esp); MENDELS waits in
    piping/2's read;
  - MOUSE, a click in the graphic pane then the or item: MENDELS waits
    in piping/2's read again;
  - EXPAND (MENDELS's phase drives, 2026-12-01), manual.j:226-230
    《作成中のオブジェクトの修正》 with the library's example1: a click
    in the graphic pane closes the open `create` menu (OURS), [2] the
    library's first row (`library` 0, example1), [3] select (its menu's
    first item), [4] a click in the graphic editor places the part, [5]
    the part, then expand (its menu's fourth item, graph_win.esp:27-35
    subobj).  Past top_down.esp:238-246 read_load_menu/3 (`Command2 =\\=
    abort`, compiled since `=\\=` is blt 65: KNOWN-PLAINTEXT paragraph
    bar_v draw_element/8 @38c) and setting.esp:2932-2936
    compute_extmethod_line/5 (`UpF >= MaxMLnsCntF` on two floats, blt 67
    by value since the same step) and the method editor's reread of its
    PMACS buffers (med_show.esp:371-373 editor_strings/2, med_pmacs.esp
    :288-300 reread/1: a standard_input_text_buffer_accessor, the
    INFERENCE stand-in since the second EXPAND step; the buffers are
    empty here, so getl/2 fails at once) to EXPAND_STOP: MENDELS waits
    in piping/2's read with the part expanded (no loud stop).  Since the
    edit-the-expanded-object step (2026-12-01) the PARTS files are placed
    (install.e:55-58) and expand reads example1.save: past the reader's
    end-of-input term (esp_reader.py, INFERENCE), sin_cos.esp compiled
    (a negative float constant, `X * -1`), less_than on an integer and a
    float (the order of types, PRINTED TM-388 p.68) and array
    put_contents/2 with a shorter list (INFERENCE, USAGE data_meth.esp
    :406), the net is drawn with its links (EXPAND_FRAME,
    docs/simpos/screens/mendels_expand.png) and save_data/2 gives the
    held SaveL back byte for byte;
  - EDIT, manual.j:231 [6] after EXPAND: [2] an internal port p1 by
    create (§5 :338-340), [3] the BIND title's exit: MENDELS leaves the
    bind phase and waits in the Top Menu's read (EDIT_STOP);
  - REDUCE, manual.j:242-245 after EDIT: Top Menu bind, utility, reduce:
    the object was changed, so reduce asks `register?` (register.esp
    :67-78, graph_sel.esp:1899) and waits in graphic_select; the manual
    names no answer, so the drive stops there (REDUCE_STOP); REDUCE_UP,
    reduce on the expanded object unchanged, asks nothing and moves one
    level up (manual.j:557), the parent showing example1 as a subobject.
  - REGISTER (2026-12-01): `register?` answered yes (the owner's
    decision), then four OURS answers (continue? yes, the object name
    and title MENDELS offers, continue? yes; REGISTER_ASKS pins each
    stop); past file_utility copy/3 (INFERENCE), kl0's write mode (the
    TSL items kept, INFERENCE) and putt/4 naming Ans `A` (KNOWN-PLAINTEXT
    the held example*.kl1), MENDELS writes TEMP>$current.mdl/.kl1 (the
    held files), PARTS>example1.kl1 (the held file byte for byte) and
    PARTS>example1.mdl (the held one with `ports([p1([])])`), and answers
    PIMOS compile1(example1,[example1,example2,example3]).  Until the
    compile step the tape had no answer, so all waited.  Injections:
    tools/injections/mendels_register_yes.json.
  - COMPILE (2026-12-01, the compile step): the tape goes on with PIMOS's
    answer, recorded live with this drive.  mdl_compiler compiles
    PARTS>example1.kl1 ("Compile Succeeded : example1"), unloads the
    library to SYSTEM>mdllibrary.exe and answers compiled1(example1,
    [example1,example1,example2,example3],normal); MENDELS shows
    TEMP>compiler.msg (COMPILE_MSG) and asks `please return` (mdl_check
    after_KL1compiler/1, REGISTER_STOP, where the manual names nothing);
    RETURN (OURS: scroll_read/1 takes any line, the least input); the
    library entry (register.esp set_register_object/6: PARTS>example1.med
    the held file byte for byte, KNOWN-PLAINTEXT; example1.save and
    SYSTEM>tree.obj the held ones plus the port p1; tree.key the held
    file) and reduce_graphic/0, the move one level up (manual.j:242-245):
    the editor shows example1 as one object, "*: regist end" (COMPILE_STOP).
    On the way: the 64th process context (standin/context.esp, numbers of
    dead processes reused, INTERPOLATED) and menus keeping impure items
    (standin/as_menu.esp impure_items/2, OURS copy of the PRINTED rule).
    SPECIAL: manual.j:247-250 《オブジェクト多階層の移動》 [1] Top Menu
    bind (no change-phase question: already bind), [2] utility, [3]
    special_reduce; [4] asks `back to the level>` (register.esp
    read_reduce_level/1), a number the manual does not name: the strict
    stop (SPECIAL_STOP, the owner's decision).  The tape kept SPECIAL as
    its `actions` until the tsl step.  Injections:
    tools/injections/mendels_compile.json.
  - TSL (2026-12-02, the tsl step; the owner's decision 2026-12-01: leave
    SPECIAL's stop pinned, drive §4 (3) next): from COMPILE_STOP,
    manual.j:260-263 《定理証明による同期部の作成（ｔｓｌフェーズ）》 [1] Top
    Menu tsl, `Change phase ?` Yes; [2] the TSL window's `** empty **`
    (the pane under its title, `TSL clear save doit exit`, manual.j:146-151
    "こちらはドメインの設定部"; the bottom-left pane, "こちらは制約の入力部",
    is the other reading of "TSLウィンドウ中の**empty**", not taken), its
    menu's append; [3] keyboard; [4] "システムウィンドウ中でTSL式を入力":
    tsl_input.esp read_TSL/5 (:1121-1127) prompts `tsl>` (prompt 12)
    after "*: Current TSL string: empty" and waits in system_io's
    read_string/3.  The manual (manual.j, manual.e, readme.*) names no
    TSL formula, so the drive stops there (TSL_STOP, the owner's
    decision).  TSL_STEPS pins each click's stop and frame.  PIMOS is
    sent nothing: the live recording with this drive (the tape's
    `actions` since the tsl step) is the tape before plus two empty
    exchanges, and its end frame is TSL_FRAME.  No stand-in method is
    sent on this path that COMPILE does not send (OBSERVED, every send to
    a psi/standin class or a kl0 model).  Injections:
    tools/injections/mendels_tsl.json.  The tape kept TSL as its
    `actions` until the doit step.
  - DOIT (2026-12-02, the doit step; the owner's decision 2026-12-02:
    type `domain([2])`, the held comment tsl_input.esp:497, OURS input,
    in the domain pane): from TSL_STOP, [4] `domain([2])` and RETURN at
    `tsl>`; tsl_input.esp append_TSL_by_type(keyboard, ...) (:478-484)
    adds it to the pane and asks `tsl>` again (its repeat loop ends only
    when read_TSL/5 gives ""); a RETURN alone ends it (ck_TSL/5's first
    clause :651-654, `TSLString2 == ""`, then :483 `TSLString == ""`:
    OURS input dictated by the held loop, not by the manual; before kl0
    same_term took two empty strings as `==`, the blank line was a
    `grammar error ''` and `tsl>` came back); [5] (:264) "doit★により
    TSL式をタブロー法で実行": the TSL title's doit (TSL_TITLE_ITEMS):
    doit_command/2 (:366-392) writes TEMP>main_to_tab.tsl and fmnet.tsl,
    mendel_main sends PIMOS `tableau`, PIMOS runs tableau_main (reads both,
    writes TEMP>tableau.std) and creates the ESP device main_reduce,
    whose io/4 runs reduce.esp :go/5 (NFA -> DFA, renaming, Myhill-Nerode)
    in the "MENDEL Program Adjustment" io_win and asks `ok?`
    (`:tprompt`, `:input`, reduce.esp:39-41): it waits in
    as_standard_io_window's gett/2 (DOIT_STOP, DOIT_CHAIN).  The manual
    names nothing typed there ([6] names the menu after the tableau), so
    the drive stops (the owner's decision).  DOIT_STEPS pins each new
    action's stop and frame.  The tape's `actions` since the doit step.
    Injections: tools/injections/mendels_doit.json.  The tape kept DOIT
    as its `actions` until the ok step.
  - OK (2026-12-02, the ok step; the owner's decision 2026-12-02: type
    `ok.` at `ok?`, OURS input; reduce.esp :go/5 discards it): from
    DOIT_STOP, `ok.` and RETURN.  main_reduce writes TEMP>tab_to_main.std
    (OK_WRITTEN: `omega_automaton`, `methods([])`, `start_node(1)`,
    `omega_nodes([])`, no edge: the tableau's four edges are all
    invisible methods, `m(..)` in main_reduce.es trans_edge_form2/3,
    which reduce.esp takes as epsilon moves (setof_eps_act/3 :185) and
    the DFA keeps only `g(..)` transitions (:156, :227)), answers PIMOS
    `ok`, and PIMOS sends `tableau_exit`: tsl_interf.esp tableau_graph/2
    reads tab_to_main.std, data_chk/2 gives [] (list_chk2/1 refuses a
    lone start_node), and show_menu/3's first clause (:114-119) writes
    `WAR: TSL graph data not exist` (system_io.esp:288) and goes back to
    the tsl phase: no display menu (manual.j:265 [6] "メニューが現れる"),
    so [6]'s exit has nothing to click; tsl_input waits for a pick in
    the TSL windows (OK_STOP).  The tape's `actions` since the ok step.
    Injections: tools/injections/mendels_ok.json.

  - CENSUS30 (MENDELS's census-30 gaps, 2026-12-01): the shrunk drives
    of the four loud stops `census 1 100 30 --shrink` found (equal_string
    on `empty`, get_activity/2, slots_command/1, get_offsets/3) each
    past its stop; seed 40's further stops (the mouse marker, then blt
    5c searching backwards; since the census-30 seed 40 step the save
    the Top Menu bind makes, through blt 5c backwards, symbolizer
    get_variable/5 and standard_output_file putt/4, to a poll in the
    garnet window: census 30 has no loud stop).  test_key_tree_save: that
    save writes tree.key and tree.obj byte for byte as the held files.

StandIns tests standard_input_text_buffer_accessor (test_text_buffer_accessor)
and symbolizer get_variable/5 (test_symbolizer_get_variable) directly, and
the standard_output_file stand-in (create/3's
versions and failure, putl/2, putl/1, putt/2, close_output/1) and its
putt/2 text against the held example*.med files (KNOWN-PLAINTEXT, the
files MENDELS's own save_file/7 wrote); retrieve_item/3 (as_menu.esp) on the extern port window's
class directly; gett/2 failing on unreadable text while the login files'
reader (standard_input_file gett/2 with no pool) still refuses it loudly,
and fails gett/2 at it with a pool (test_pool_syntax_error_fails, the
owner's decision 2026-12-01); standard_io_buffer gett/2 with its pool
(test_gett_pool); the reader
with an operator pool (test_mdl_held_read: the held example*.mdl read with
both held pools to the shapes mdl_to_division/3 and set_data/4 take;
test_reader_operators; test_mdl_no_pool_still_loud).

Seeded generated drives: the same seed gives the same actions
(random.Random; generated() makes no `move`, so the seeds are those of
2026-11-28); SEEDS pins two seeds' outcomes.  shrink() is pinned on a
three-action sequence whose first action does not matter.

Injections, OBSERVED: psi/readme/mendels_drives.md "Editing the expanded
object" (tools/injections/mendels_edit_expanded.json), "The EXPAND drive's
accessor and census-30 seed 40" (tools/injections/mendels_expand_seed40.json),
"The marker stop and after",
"MENDELS writes a file" (tools/injections/mendels_output_file.json) and
"MENDELS's phase drives" (tools/injections/mendels_phase_drives.json),
"MENDELS's census-30 gaps" (tools/injections/mendels_census30_gaps.json;
test_menu_delete_item, test_window_activity_and_offsets, test_census30_gaps);
psi/readme/mendels_execute_plan.md "The port net" (tools/injections/
mendels_port.json; test_port_steps, test_port_live, test_port_replay);
psi/readme/mendels_drives.md "The TSL edges" (tools/injections/
mendels_edges.json; test_edges_steps, test_edges_live, and test_espc
test_vector_bracketed_comma), whose table is the OBSERVED set.
"""
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kl0 as K  # noqa: E402
import mendels  # noqa: E402
import mendels_drive as D  # noqa: E402
import windev  # noqa: E402
import fep_bridge as FB  # noqa: E402
import espc  # noqa: E402


def compile_one(text):
    ts, failed = espc.compile_text(text, 'user')
    assert not failed, failed
    (t,) = ts
    return t

# The frame pins below (sha256, dots), and the result.screen pins of the
# psi/mendels_tapes/*.json they meet, were re-pinned 2026-12-28: putl/2
# writes its newline first (docs/simpos/putl_order.md); stops, given
# counts and exchanges unchanged.
NET_STOP = 'waits: mendel##mendel_window < mendel##piping'
NET_PNG = os.path.join(HERE, '..', 'docs', 'simpos', 'screens', 'mendels_net.png')
NET_FRAME = ('3a9aad8372f9fdc7ddc114177d97c18c9600d9b75c8819e09b1238a9356fd9ab', 150026)
POLL = [('popup', 2), ('type', 'p1')]
POLL_STOP = 'polls: mendel##marker_input < mendel##bind_window < mendel##piping < mendel##mendel_main'
MOVE = POLL + [('move', 700, 400)]
# (x0, x1, y0, y1) of the dots MOVE's frame changes against POLL's: the
# port marker (164 x 110) taken off at the inside's centre and drawn
# centred on (700, 400)
MOVE_DIFF = (618, 888, 353, 463)
EXTERN = [('popup', 0), ('type', 'p2')]
EXTERN_STOP = 'waits: mendel##e_i_w_controler < mendel##bind_window'
GARNET = [('bind', 'garnet'), ('bind', 'garnet'), ('popup', 0)]
# since minus/2 (MENDELS's recommended gaps, 2026-11-30) GARNET's command
# runs to its end and MENDELS waits in bind's read for the next pick
GARNET_STOP = 'waits: mendel##bind_window < mendel##piping'
# the frame at that wait (OBSERVED 2026-11-30): it differs from the frame
# of GARNET's first two actions alone (bba1b2bd.., 153071 dots), which
# reach the same wait, so the pin shows the third action's work
GARNET_FRAME = ('81a7e14e8404acadbea8b7d98c743518c97d4b49970340ebaca34e49be9dc658', 148808)
# what GARNET writes: (full name, size in bytes, text) of each file
# standard_output_file made in the simulated store (save_file/7 of an
# empty net: no methods, one junk string, no subports, no slots)
GARNET_FILES = [('>sys>user>MENDELuser>TEMP>$current.med.1', 28, '[],[""],[],[].')]
MDL = [('graphic', 1271, 437), ('bind', 'utility'), ('popup', 2)]
# phase.esp:67-75 expand_mdl/0: write_mdl, then `:set(#mdl_input)` reads
# the .mdl back (mdl_input.esp read/3: set_op/1, mdl_check's
# set_mdl_operator/1 and five operators replaced, then gett/4), then
# `:expand_mdl(#expand_mdl)`.  Since the reader consults the file's
# operator pool (2026-11-30, MENDELS's operator pool, HELD-SOURCE tables)
# gett/4 reads the .mdl, set_data/4 takes it, expand_mdl/1 (expand_mdl.esp
# :22-45) runs to its end: :setting_refresh(#draw_graphics, Graph), its
# junk and data slots set (MDL_EXPAND_SLOTS, OBSERVED); then phase.esp
# resume_graph/5 and MENDELS waits in the phase window's read for the next
# pick.  Before (2026-11-30, MENDELS's operator pool): "no method: class
# mendel##expand_mdl:expand_mdl/1 is not in the class", espc refusing
# mk_pipe_meth/5 (expand_mdl.esp:291-296, `(Name/_) read as a division:
# "cannot put a void"); the back-quote is TM-388 p.71's since MENDELS's
# expand_mdl step.  Before that: "simpos: standard_input_file: reader:
# cannot read ';\n\ndec\n        fmeth' at 28" (psi/esp_reader.py had no `;`)
MDL_STOP = 'waits: mendel##phase_window < mendel##bind_window'
# expand_mdl's slots after expand_mdl/1: junk from mdl_input junk/1, data
# freeze([IP, OP, OM, M, ObjList, Slots]) of the empty net (OBSERVED)
MDL_EXPAND_SLOTS = ('[end,[]]', '[[],[],[],[],[],[]]')
# the operators of set_mdl_operator/1 (mdl_ckutil.esp:230-288), `;` both
# xfy and xf, and of mdl_input.esp:49-62 set_op/1 (those 57, less the 8
# entries of object, dec, body, junk and meth, plus their 5): what the
# pool holds at gett/4 (test_mdl, OBSERVED)
MDL_POOL_SIZE = 57
MDL_INPUT_POOL_SIZE = 54
# mdl_input's data slot after read/3 (its first clause sets it)
MDL_INPUT_DATA = '[[],[],[],[],[],{states,[],[]},[],[],[]]'
# the empty net's .mdl (write_mdl/3 of no states, methods or ports): its
# layout is the held example*.mdl files' (MDL_HELD_SEPARATORS); its junk
# section, junk [""], is the held example3.mdl's (MDL_HELD_JUNK) since two
# empty strings unify (2026-11-30, psi/readme/mendels_drives.md "MENDELS's recommended
# gaps": wt_string([""],_) matches the fresh [""]; before, one empty line
# more)
MDL_TEXT = ("object  '$current'([],[],[]);\n\ndec\n        fmethods([]);\n        states([],[]);\n"
            "        slots([]);\n        ports([]);\n\nbody\n\nmeth\n\njunk\n\n\nend.")
MDL_HELD_JUNK = '\n\nmeth\n\njunk\n\n\nend.'
MDL_FILES = sorted([('>sys>user>MENDELuser>TEMP>$current.mdl.1', 2 * len(MDL_TEXT),
                     MDL_TEXT.replace('\n', '<000a>'))] + GARNET_FILES)
# what every held mendels/example*.mdl and MDL_TEXT share: the newline
# before each line (standard_output_file putl/2, simpos_files.output_line)
MDL_HELD_SEPARATORS = (');\n\ndec\n        fmethods(', ';\n        states(', ';\n        slots([',
                       ';\n        ports(', '\n\nmeth\n', '\n\njunk\n\n\n')
BAD_NAME = [('popup', 5), ('type', 'out?')]
BAD_NAME_STOP = "waits: mendel##system_io < mendel##bind_window [gett/2 failed on 'out?']"
IN = [('popup', 0), ('type', 'in!')]
IN_STOP = "polls: mendel##marker_input < mendel##e_i_w_controler < mendel##bind_window < mendel##piping"
OR = [('popup', 4), ('type', 'in!'), ('type', 'm1'), ('popup', 3)]
OR_STOP = "waits: mendel##mendel_window < mendel##piping [gett/2 failed on 'in!']"
OR_FRAME = ('fb0b5bdfe5286a2e81daa159d40e1879c639be7e4d73564df20cbc483f29d92a', 149772)
MOUSE = [('graphic', 1047, 699), ('popup', 4)]
MOUSE_STOP = 'waits: mendel##mendel_window < mendel##piping'
# seed -> (signature, actions given before the stop), 8 actions each
# MENDELS's phase drives (2026-12-01): manual.j:226-230 (see the head).
# Before: "no method: class mendel##top_down:expand/3 is not in the
# class" (espc refused read_load_menu/3's `=\=`), then "built-in:
# not_less_than on 0, 3" (blt 67 on two floats, setting.esp:2933)
EXPAND = [('graphic', 1271, 437), ('library', 0), ('popup', 0), ('graphic', 700, 400),
          ('graphic', 700, 400), ('popup', 3)]
# The EXPAND drive (2026-12-01, second step): before, "simpos: send
# simpos##standard_input_text_buffer_accessor:create/3 (class class not
# loaded)"; with the INFERENCE stand-in (standin/) the method editor's
# empty PMACS buffers reread (getl/2 fails at once, close_input/1), expand
# completes and MENDELS waits in piping/2's read on the expanded part
EXPAND_STOP = 'waits: mendel##mendel_window < mendel##piping'
# The edit-the-expanded-object step (2026-12-01): with the PARTS files
# placed (mendels.HELD_FILES, install.e:55-58) expand reads example1.save
# (top_down.esp:217-219, 450-473) and draws its net: t1, t2, s0 (on) and
# the four links with their arrows (EXPAND_FRAME, the frame at
# EXPAND_STOP; docs/simpos/screens/mendels_expand.png).  Before, PARTS
# was empty and expand took load_expand_data/5's `data` clause: an empty
# object, an empty pane
EXPAND_PNG = os.path.join(HERE, '..', 'docs', 'simpos', 'screens', 'mendels_expand.png')
EXPAND_FRAME = ('c73a25b5c17e2b169db59cce51aad0d0f48dbf87d0b8e91d615321265f20d042', 155167)
# manual.j:231 [6] "一般のオブジェクトの作成の処理手順の[2]〜[6]を実行":
# the general procedure (:220-223) holds [1]-[3] only (no [4]-[6] there;
# manual.e has no such section), so [2] and [3]: [2] one creation by the
# graphic editor's create (§5 :338-340, an internal port named p1, OURS
# name and place; the create item `popup` 2 as NET), [3] the BIND title's
# exit (:223).  MENDELS leaves the bind phase and waits in the Top Menu's
# read (phase_window under mendel_main): the manual's result
EDIT = EXPAND + [('bind', 'create'), ('popup', 2), ('type', 'p1'), ('graphic', 1000, 650),
                 ('bind', 'exit')]
EDIT_STOP = 'waits: mendel##mendel_window < mendel##phase_window < mendel##mendel_main'
# the frame at EDIT_STOP (OBSERVED): example1's net with the port p1 at
# (1000, 650), the Top Menu's bind no longer reversed; without [2] the
# same wait is reached, so the frame pins that p1 was made
EDIT_FRAME = ('6a0015a7a336697ea76d831b4af4d69b9d2e7761bbc3abc093d170a6f5c5a106', 155664)
# manual.j:242-245 《オブジェクト１階層の移動》: [1] Top Menu's bind (no
# "change phase?" menu: no phase is open), [2] the graphic editor's
# title's utility (its menu: reduce, special_reduce, expand_mdl,
# method_editor), [3] reduce.  The object was changed by [6], so
# register.esp:67-78 reduce/2 asks `register?` (graph_sel.esp:1899,
# select_yes_no/3): yes or no.  The manual names no answer here, so the
# drive stops at that menu (OURS input stops where the manual does)
REDUCE = EDIT + [('top', 'bind'), ('bind', 'utility'), ('popup', 0)]
REDUCE_STOP = 'waits: mendel##graphic_select < mendel##bind_register'
# The cause checked: reduce on the expanded object UNCHANGED (EXPAND,
# then utility, reduce: :244-245, the Top Menu's bind already active)
# asks nothing (register.esp:67-71, check_data/2 true) and moves one
# level up as manual.j:557 says ("１つ上の階層へ移る"): the parent net
# shows example1 as a subobject, and MENDELS waits in piping/2's read
# (REDUCE_UP_FRAME, OBSERVED)
REDUCE_UP = EXPAND + [('bind', 'utility'), ('popup', 0)]
REDUCE_UP_STOP = 'waits: mendel##mendel_window < mendel##piping'
REDUCE_UP_FRAME = ('8035f406ba283cb3bbc8029ac15e4d8a9196f71bad8b2eebe2d2832c88d11d76', 149569)
# REDUCE answered: `register?` YES, the owner's decision (2026-12-01,
# manual.j:43: objects are registered in the parts library), OURS input
# citing it; register.esp reduce/2's third clause, regist_1/2 (:133-150).
# Then read_register/6 asks four more things the manual does not name;
# each answer is OURS (accept what MENDELS offers, the least input), not
# the owner's: (15) `continue?` after "WAR: extern-data is empty"
# (ck_extern_list/3, :300-306: example1 has no external port, p1 is
# internal; no would make read_register fail and reduce do nothing), yes;
# (16) `object name>` offering `example1` (read_object_name/1,
# current_object/1), RETURN; (17) `continue?` after "WAR: 'example1'
# already exist" (ck_object_name/2, :373-378), yes; (18) `title>`
# offering `Example No. 1`, RETURN.  Each stop is pinned
# (REGISTER_ASKS), so the strict stop (15, where the manual names
# nothing) stays pinned whatever the owner decides about 15-18
REGISTER_ASKS = [
    (REDUCE + [('popup', 0)], 'waits: mendel##graphic_select < mendel##bind_register', 15,
     ('9218d23460fafad5f4b9e161273bcd020d6a441d62a950f75e7942be4c8f6ffb', 158642)),
    (REDUCE + [('popup', 0), ('popup', 0)], 'waits: mendel##system_io < mendel##bind_register', 16,
     ('9cb15443461ffa8c7604dd77915b27f850f158ea0104e446255c7179b054e964', 158174)),
    (REDUCE + [('popup', 0), ('popup', 0), ('type', '')],
     'waits: mendel##graphic_select < mendel##bind_register', 17,
     ('119889e71d1e0c52f779ab62effe55fc0eca6a0acfee8726976061dc2eb94bf2', 158108)),
    (REDUCE + [('popup', 0), ('popup', 0), ('type', ''), ('popup', 0)],
     'waits: mendel##system_io < mendel##bind_register', 18,
     ('ff5f009bbe3c501198be538a3dc6d9c1edb701ea0f22caf834582429a19133ae', 155935)),
]
# After `title>`: regist_1/2 keeps PARTS>example1.mdl and .kl1 as
# TEMP>$current.* (mv_file_to_TEMP/3: file_utility copy/3, the INFERENCE
# stand-in), writes PARTS>example1.mdl (object_mdl.esp write_mdl/3) and
# PARTS>example1.kl1 (obj_code.esp write_object_code/1, from the .mdl it
# just wrote), says "creating MENDEL-source... creating object-code...
# compiling object-code..." and answers PIMOS's ESP-device io with
# compile1(example1,[example1,example2,example3]) (esp_device.esp
# ck_exit/1: the KL1 side's turn, main.kl1:108-118 call_KL1/2,
# mdl_compiler:compile_objectcode/3).  The tape ends before that
# exchange, so no PIMOS answered: every process waited.  Since the
# compile step (2026-12-01) the tape has PIMOS's answer (COMPILE below):
# mdl_compiler compiles and answers compiled1(...), and MENDELS stops at
# `*: please return` (mdl_check after_KL1compiler/1's scroll_read/1),
# with TEMP>compiler.msg shown in the system window (REGISTER_FRAME,
# docs/simpos/screens/mendels_register.png, moved here from the stop
# before the compile)
REGISTER = REDUCE + [('popup', 0), ('popup', 0), ('type', ''), ('popup', 0), ('type', '')]
REGISTER_STOP = 'waits: mendel##system_io < mendel##mdl_check < mendel##bind_register'
REGISTER_FRAME = ('b037c9bfe7c37669f529be4308133c281c67ef328a72ab800bb1d8ae3a84c839', 159475)
REGISTER_PNG = os.path.join(HERE, '..', 'docs', 'simpos', 'screens', 'mendels_register.png')
REGISTER_ANSWER = 'compile1(example1,[example1,example2,example3])'
# PIMOS's answer (OBSERVED live, the tape): example1 twice, as
# register.esp regist_1/2 sent it ([ObjNm|ObjNmL], mdl_comp.kl1:22) and
# saving_objects/2 kept it (every module loaded)
COMPILE_ANSWER = 'compiled1(example1,[example1,example1,example2,example3],normal)'
# `please return` answered RETURN (OURS: the manual names nothing; the
# held scroll_read/1 is getl/2 of any line): regist_2/2's library entry
# (set_register_object/6) and reduce_after/2's reduce_graphic/0, the move
# one level up (manual.j:242-245); the editor shows example1 as one
# object and "*: regist end"; MENDELS waits in piping/2's read
# (COMPILE_FRAME, docs/simpos/screens/mendels_compile.png)
COMPILE = REGISTER + [('type', '')]
COMPILE_STOP = 'waits: mendel##mendel_window < mendel##piping'
COMPILE_FRAME = ('cf98fb502f8b78c938658add2a884c4d8457627d3428fc2765449e3b5d6a4fdd', 153470)
COMPILE_PNG = os.path.join(HERE, '..', 'docs', 'simpos', 'screens', 'mendels_compile.png')
# what PIMOS wrote to TEMP>compiler.msg (mdl_comp.kl1 wt_message/1: the
# compiler's and the unloader's messages), read from the PSI's tree
COMPILE_MSG = ('Compile File : >sys>user>MENDELuser>PARTS>example1.kl1.1\n'
               '[example1.kl1@0] Compile Module : example1\n=>  :- module example1 .\n'
               'Compile Succeeded : example1\n\n"mendel:: example1" Updated\n'
               'Compilation(s) Succeeded\n'
               'Unload File : >sys>user>MENDELuser>SYSTEM>mdllibrary.exe.1\n'
               '  mendel::example1 unloaded\n  mendel::example1 unloaded\n'
               '  mendel::example2 unloaded\n  mendel::example3 unloaded\nUnload Succeeded\n')
# the next manual step, manual.j:247-251 《オブジェクト多階層の移動》: [1] the
# Top Menu's bind (already the bind phase: no `change phase?`, the frame
# unchanged), [2] the graphic editor's utility, [3] special_reduce (the
# pop-up's second row, register.esp special_reduce/0); [4] "上位へ移動する
# 階層の数をシステムウィンドウで入力": MENDELS asks `back to the level>`
# (read_reduce_level/1) and waits; the manual names no number, so the
# drive stops (SPECIAL_STOP, the owner's decision).  The tape's drive
SPECIAL = COMPILE + [('top', 'bind'), ('bind', 'utility'), ('popup', 1)]
SPECIAL_STOP = 'waits: mendel##system_io < mendel##bind_register'
SPECIAL_FRAME = ('cda0dd744540ccd7932afc5dff06cf7bf373f00161ab2a2c053e233fefe36b4a', 153027)
SPECIAL_PNG = os.path.join(HERE, '..', 'docs', 'simpos', 'screens', 'mendels_level.png')
# the tsl step (2026-12-02), manual.j:260-263 §4 (3), from COMPILE_STOP:
# [1] Top Menu tsl, `Change phase ?` Yes (its first row); [2] the TSL
# window's `** empty **` (row 0 of its domain pane, mendels_drive TSL_ROW0)
# and append (the first row of its menu: append delete modify show,
# tsl_input.esp); [3] keyboard (the second row of append's menu: file
# keyboard, tsl_input.esp:63); [4] MENDELS asks `tsl>` (read_TSL/5,
# :1121-1127) and waits; the manual names no formula (TSL_STOP).  The
# tape's drive since the tsl step
TSL = COMPILE + [('top', 'tsl'), ('popup', 0), ('tsl', 0), ('popup', 0), ('popup', 1)]
TSL_STOP = 'waits: mendel##system_io < mendel##tsl_input'
TSL_FRAME = ('0d2fe29be8909315b1749dcb9c1206ad5c2cecc180ec83734e0e6916b9f11db3', 152457)
TSL_PNG = os.path.join(HERE, '..', 'docs', 'simpos', 'screens', 'mendels_tsl.png')
# the doit step (2026-12-02), manual.j:263-264 §4 (3), from TSL_STOP:
# [4] `domain([2])` typed at `tsl>` (OURS, the owner's decision: the held
# comment tsl_input.esp:497), then a RETURN alone (the keyboard loop's
# end, :483); [5] the TSL title's doit.  PIMOS runs the tableau and the
# ESP device main_reduce asks `ok?` in the MENDEL Program Adjustment
# window (reduce.esp :go/5), which the manual does not name (DOIT_STOP).
# The tape's drive from the doit step to the ok step
DOIT = TSL + [('type', 'domain([2])'), ('type', ''), ('tsltitle', 'doit')]
DOIT_STOP = 'waits: no process is ready: <simpos##process> is suspended'
# the process that waits last: main_reduce's io/4, in reduce's go/5, in
# io_win's gett/2 (as_standard_io_window, psi/standin)
DOIT_CHAIN = ['simpos##as_standard_io_window', 'simpos##as_standard_io_window', 'mendel##reduce', 'mendel##main_reduce',
              'mendel##main_reduce:io/4']
DOIT_FRAME = ('28629ac3f9d76d8892b458169e8b88c42a36da61f07fa88d8faa04377e7f7873', 150612)
DOIT_PNG = os.path.join(HERE, '..', 'docs', 'simpos', 'screens', 'mendels_doit.png')
# each new action's stop and frame, OBSERVED: `domain([2])` in the domain
# pane and `tsl>` again; the RETURN alone: the loop ended, tsl_input waits
# for the next pick in the TSL windows
DOIT_STEPS = [
    ('waits: mendel##system_io < mendel##tsl_input',
     ('16a0c13fe47c88b7e47c7dec5473ae6a9f3bdcb8eab9b611159013f7a1727f23', 149731)),
    ('waits: mendel##mendel_window < mendel##tsl_input',
     ('4a69cbf8bc11bc77e94ed9698cd0cd74ed1ff95351f5851f35e2009255f9ae6d', 148719)),
]
# what doit wrote (OBSERVED, by name: tsl_input.esp doit_command/2
# :366-392, the domain's elements as atomic_propositions, no formula
# typed in the constraint pane; fmnet_data's net), and what PIMOS's
# tableau wrote back (tableau.kl1, the edges main_reduce reads)
DOIT_WRITTEN = {'main_to_tab.tsl.1': 'ptl.<000a>atomic_propositions([2]).<000a>formulas([]).<000a>'}
DOIT_TABLEAU = ('>sys>user>MENDELuser>TEMP>tableau.std.1', 626,
                "e(0,1,l([],[],[0,1],omg([])),unsat).<000a>e(1,2,l(['t1(example1,1)'],invisible,")
# the ok step (2026-12-02), manual.j:265 [6], from DOIT_STOP: `ok.` typed
# at `ok?` (OURS, the owner's decision); main_reduce writes an automaton
# with no edge and answers `ok`, PIMOS sends `tableau_exit`, and
# tableau_graph/2 finds no graph: `WAR: TSL graph data not exist`, back to
# the tsl phase, no display menu (OK_STOP; the live run's end frame the
# same)
OK = DOIT + [('type', 'ok.')]
OK_STOP = 'waits: mendel##mendel_window < mendel##tsl_input'
OK_FRAME = ('b7b9eea07363f8a877584e7af5d46fbc81ed8d7955325fb97a4b59790ea2ff4e', 156501)
OK_PNG = os.path.join(HERE, '..', 'docs', 'simpos', 'screens', 'mendels_ok.png')
OK_WRITTEN = ('tab_to_main.std.1',
              'omega_automaton. <000a>methods([]). <000a>start_node(1). <000a>omega_nodes([]). <000a>')

# the execute step (2026-12-02), manual.j:279-285 §4 (5) 《変換（ｅｘｅｃｕｔｅフ
# ェーズ）》, from COMPILE_STOP.  At COMPILE_STOP the current object is the
# root `****` (reduce_graphic/0 moved up a level), and phase(Class,execute)
# needs another (mendelmain.esp:476-480); at the root MENDELS says `ERR:
# Current is root` (:522-529, EXECUTE_ROOT).  So example1 is expanded
# again first: a click on it in the editor and its pop-up's expand (row 3,
# as EXPAND), then the load menu (top_down.esp read_load_menu/3, asked
# because example1 was expanded before: expand / file / buffer) answered
# `file` (OURS: PARTS>example1.save.1 as the register step wrote it; the
# manual names nothing here); then [1] the Top Menu's execute and the
# `Change phase ?` menu's Yes (OURS: as the manual says for bind and tsl,
# :226 :260; :284 names only the click).  MENDELS flattens the net
# (message 2 "*: flat..."), writes TEMP>interface.kl1 (message 3,
# interf.esp), TEMP>fmnet.dat (message 9, link_data.esp
# write_link_data/2), says "*: compiling interface-data..." (message 7),
# and the ESP device answers PIMOS's io with execute([example1])
# (esp_device.esp ck_exit/1; main.kl1:97-103 call_KL1/2 then runs
# execute_main:go/2).  The tape has no answer (it is the tsl route's), so
# every process waits (EXECUTE_STOP).  Before this step esplex split
# mendelmain.esp:480's `****` into four `*`, the clause was dropped, and
# execute said `ERR: Current is root` inside example1 too
EXECUTE_ROOT = COMPILE + [('top', 'execute'), ('popup', 0)]
EXECUTE_ROOT_STOP = 'waits: mendel##mendel_window < mendel##phase_window < mendel##mendel_main'
EXECUTE_ROOT_FRAME = ('f24f656f25b897685af5b40dbc063ab6c924f3b529ef66832e11aeb4f3b859ab', 152344)
EXECUTE = COMPILE + [('graphic', 700, 400), ('popup', 3), ('popup', 0), ('top', 'execute'), ('popup', 0)]
EXECUTE_STOP = 'waits: no process is ready: <simpos##process> is suspended'
EXECUTE_FRAME = ('a434fab14341925b9acffe1160ce3784e2c7bb2e0406a7660f657117c1e1a1a6', 158974)
SCREENS = os.path.join(HERE, '..', 'docs', 'simpos', 'screens')
EXECUTE_PNG = os.path.join(SCREENS, 'mendels_execute_stop.png')
EXECUTE_ROOT_PNG = os.path.join(SCREENS, 'mendels_execute_root.png')
# each new action's stop, frame and screen (None: not saved), OBSERVED:
# example1's pop-up open; the load menu open; example1 expanded (its
# net, p1 too: "*: expand end."); the execute click's `Change phase ?`
EXECUTE_STEPS = [
    ('waits: mendel##graphic_window < mendel##piping',
     ('92df3d9e516189dabcfd89cb621ed2b13a687e02365b83228c00a0beade9642c', 155863), None),
    ('waits: mendel##top_down',
     ('c3a3a5bf1ad0623fda66d93dcbf1b6a404eff9e3dbb6b099f0a575571a499f39', 153991), None),
    ('waits: mendel##mendel_window < mendel##piping',
     ('032b75e89602464aade8ad5631b6d380e48fc8e0d84dfbf71ca764f62a4016c6', 159703),
     os.path.join(SCREENS, 'mendels_execute_expanded.png')),
    ('waits: mendel##mendel_main',
     ('c1a502fa37dd81603b0a7fa61cecfb0a1bdbf04fae04d31733b1b3732b63ebfe', 157877),
     os.path.join(SCREENS, 'mendels_execute_click.png')),
]
# the PSI's packet no PIMOS answered: device 50's (the ESP device's) io
# answer, execute([example1]) (get_obj_list/3 of the flat net's no_tbl)
EXECUTE_ANSWER = 'execute([example1])'
# the exchange where the drive leaves the tape (exchanges 190-197 of the
# tape are empty idle ones; the PSI's 196th sends the answer)
EXECUTE_DIVERGED = 195
# E2-E4, PIMOS live (2026-12-03; psi/readme/mendels_execute_plan.md "E2
# finished, E3, E4"): the execute route (mendels.row_for('execute'): the
# doc route plus the OURS relink adapter compiled after mendel.exe's load,
# the held shell.com2 as the KL1 directory's shell.com, the OURS take file
# fmnet.com, PIMOS's windows on the PSI) recorded from PROMPT.pkl with SIM
# (psi/mendels_tapes/execute.json, mendels_drive.EXECUTE_TAPE; 324
# exchanges; PIMOS's budget 20,000,000 instructions, kept in the tape, as
# example1's run never ends by itself).  OBSERVED: "Compile Succeeded :
# mdl_compiler", "mendel:: mdl_compiler" Updated (the adapter), "Relink
# Succeeded"; then, for the EXECUTE drive, interface compiled and relinked,
# relink:do's normal([...]) reduced to `normal` by relink_result/2, so
# execute.kl1 go/2 runs shell:go(at(0,0),char(25,5),"font_13"): the window
# " Shell for pimos" (shell.kl1:225-230, getTitle1: task:user, here
# pimos; the manual's fgcs92, manual.j:285, was its writers' user, and
# :294 writes "Shell for xxx") at the top left, its prompt `Shell>>`;
# execute_exit([example1],normal) answered, and MENDELS shows "*: compile
# succeeded." (message 11) and "*: please return" (13), mendelmain.esp:
# 531-546 (SIM_SHELL_STOP: it waits in scroll_read; the PSI waits for
# input).  SIM's last action types `take "fmnet"` into the shell (selected
# since it opened, OBSERVED: a RETURN typed there goes to it; OURS order:
# the manual, :291, names nothing about MENDELS's `please return`, which is
# left waiting).  The take reads >sys>user>MENDEL>KL1>fmnet, then
# fmnet.com (shell.kl1 makeDevReq/makeDev; the first answered 5), which
# runs fmnet:go: TEMP>fmnet.dat read, fmparts's ESP device created
# ($blink-start: "*: firing methods", system_io.esp:421), and each firing
# an io on('t2(example1,0)'), on('t1(example1,0)'), ... (SIM_FIRES of them
# by the budget), each written " : fire( 't2(example1,0)' )" (message2 1,
# system_io.esp:448) and the transition lit and put back (blink_mode
# quick, fmparts.esp:13, 115-121; SIM_BLINKS, the frames at the watch)
SIM = EXECUTE + [('type', 'take "fmnet"')]
SIM_SHELL_STOP = 'waits: mendel##system_io < mendel##mendel_main'
SIM_SHELL_FRAME = ('1cea23ff7f919dc6092cdf294a5976f7ad704041a1c11862bfa2015e5c737a33', 163210)
SIM_SHELL_PNG = os.path.join(SCREENS, 'mendels_sim_shell.png')
SIM_STOP = 'waits: mendel##system_io < mendel##mendel_main'
SIM_FRAME = ('8ffe2bd052a9f6b3f0eb25a427f274eaa55ccc8b5af55136aa05843331547b4d', 163390)
SIM_PNG = os.path.join(SCREENS, 'mendels_sim_run.png')
SIM_BLINKS = [('3ca2cef8519357f6843a15f229441dca321906ff7b3d1d67d9a34153ff85346b', 162007,
               os.path.join(SCREENS, 'mendels_sim_fire_t2.png')),
              ('21e64d6994a75328b344a3aef6acadcfe18b984792113de3218bd0f8ca8db820', 161354,
               os.path.join(SCREENS, 'mendels_sim_fire_t1.png'))]
SIM_FIRES = 36
SIM_EXCHANGES = 324
SIM_INSTRUCTIONS = 20000001
SIM_BUDGET = 20000000
EXECUTE_EXIT = 'execute_exit([example1],normal)'
# TEMP>interface.kl1 as interf.esp interface_data/1 wrote it.  The header
# and the footer clause are interf.esp's literals (:46-56 write_header/1,
# :211-212 write_pool/3's empty case: HELD-SOURCE); the method clauses
# OBSERVED (check_method_header/4, call_object1/7, check_method_footer/2,
# do_method_*); the flat names quoted is standard_io_buffer putt/3's
# (INFERENCE, PIMOS's compile settles it).  NOT the held mendels/
# interface.kl1: that is a 21-line stub (a copyright head, `:- module
# interface.`, three-line clauses) which this writer writes for no net,
# not even one with no method (write_check_method/4's empty case is the
# one-line `check_method(_,_,_) :- true| true.`)
EXECUTE_INTERFACE = (
    ':- module         interface.\n'
    ':- with_macro        pimos.\n'
    ':- public\n'
    '        check_method / 3,\n'
    '        do_method / 5,\n'
    '        pool / 2.\n'
    '\n'
    '\n'
    '\n'
    "check_method('t1(example1,0)', ITknL, A) :-\n"
    '        true |\n'
    '        ITknL = [IP1],\n'
    '        example1: check_method(t1, [IP1], Ans1),\n'
    '        AL = [Ans1],\n'
    '        fmparts: check_flag(AL, A).\n'
    '\n'
    "check_method('t2(example1,0)', ITknL, A) :-\n"
    '        true |\n'
    '        ITknL = [IP1],\n'
    '        example1: check_method(t2, [IP1], Ans1),\n'
    '        AL = [Ans1],\n'
    '        fmparts: check_flag(AL, A).\n'
    '\n'
    '\n'
    '\n'
    '\n'
    "do_method('t1(example1,0)', ITknL, OTknL, Blk1, Blk2) :-\n"
    '        true |\n'
    '        ITknL = [IP1],\n'
    '        example1: do_method(t1, [IP1], [OP1]),\n'
    '        OTL = [OP1],\n'
    "        fmparts: blink_method('t1(example1,0)', OTL, OTknL, Blk1, Blk2).\n"
    '\n'
    "do_method('t2(example1,0)', ITknL, OTknL, Blk1, Blk2) :-\n"
    '        true |\n'
    '        ITknL = [IP1],\n'
    '        example1: do_method(t2, [IP1], [OP1]),\n'
    '        OTL = [OP1],\n'
    "        fmparts: blink_method('t2(example1,0)', OTL, OTknL, Blk1, Blk2).\n"
    '\n'
    '\n'
    '\n'
    '\n'
    'pool(_,_) :- true| true.')
# TEMP>fmnet.dat as link_data.esp write_link_data/2 wrote it (OBSERVED);
# its five terms are those the held runtime fmnet.kl1 reads
# (fplink_data/7, :25-35: external_type, external, method, place,
# priority).  example1 has no external port; p1 is the edit's internal
# port (`alone`)
EXECUTE_FMNET = (
    'external_type(\n'
    '        [],\n'
    '        []).\n'
    '\n'
    'external(\n'
    '        [],\n'
    '        []).\n'
    '\n'
    'method(\n'
    "        [('t1(example1,0)',[I1],[O1],exp,0),\n"
    "         ('t2(example1,0)',[I2],[O2],nor,0)]).\n"
    '\n'
    'place(\n'
    "        [('s0(example1,0)',[1],[O1,O2],[I1,I2],(state,compe),0),\n"
    "         ('p1(example1,0)',[],[],[],(port,alone),0)]).\n"
    '\n'
    'priority(\n'
    "        [exp('t1(example1,0)'),'t2(example1,0)']).")

# The port step (2026-12-04; psi/readme/mendels_execute_plan.md "The port
# net"): a net that ENDS, manual.j §4 (4)-(6).  OURS: the net and every
# name and datum typed (manual.j names none of them); the steps are the
# manual's.  From the `create` menu (mendels.TOP_PICKS):
#  - an external input port `in!` (§5 :329-331: create, extern_port, the
#    name with `!` for an input port, the place), a method `m1` (:354-356),
#    and the link in! -> m1 (:381-383: the port's pop-up `link`, then the
#    method, "please select binding-partner");
#  - the BIND title's exit (§4 (1) [3] :223);
#  - Top Menu bind, utility, reduce (§4 (2) :242-245); `register?` yes (as
#    REGISTER, the owner's decision for example1, manual.j:43); the object
#    name `pnet` and the title `Port Net` (OURS: $current has no name to
#    offer); PIMOS compiles PARTS>pnet.kl1 and answers compiled1(pnet,
#    ...,normal); `please return` answered RETURN (as COMPILE);
#  - pnet expanded again (its pop-up's expand, the load menu's `file`, as
#    EXECUTE), so the current object is not the root (mendelmain.esp:476);
#  - the data phase (§4 (4) :273-277): Top Menu data and its `Change phase ?` Yes, the EXTERN window's
#    `in!`, the format menu's `window` (row 0: window file list show,
#    extern.esp:216-220), the EXTERN title's exit;
#  - execute (§4 (5) :284): from the data phase it asks no `Change phase ?`
#    (a click there lands on the MENDELS base and raises it over the shell:
#    a full-screen save, BADSAVE, the open item in the plan)
#  - `take "fmnet"` in " Shell for pimos" (§4 (6) [1] :291); the external
#    port's window 'in(pnet,0)' opens at the top left (:292 [2]); a click
#    in it (OURS: the shell keeps the keys until another window is chosen;
#    a click selects it), the datum `a.` (OURS), m1 fires once (:293 [3]:
#    " : fire( 'm1(pnet,0)' )"), `eos.` (:294 [4]); the port's stream
#    ends, m1 terminates (net_common.kl1 ck_exist_tokens2/4 :380-385, fmnet.kl1 ck_read_window/3 :278-281),
#    fmnet's blink stream ends ($blink-end, fmparts.esp:72-77) and PIMOS
#    aborts and closes the port window's device (70, 60); a click on the
#    shell (OURS) and `exit` (:294): the shell's exit_immediately (PIMOS
#    shell.kl1:555-558) aborts and closes its window device (70, 60), and
#    no prompt follows.
# The end is shown by those packets (test_port_live), not by the stop
# string, which doc.json has mid-session too: after them every PIMOS goal
# waits, at 18,037,463 instructions, under the recording's budget of
# 100,000,000 (not reached).  The PSI waits too (PORT_STOP; MENDELS still
# at `please return`, which the manual does not name).  Both PIMOS windows
# stay in the PSI coordinator's list and on the screen after their close
# (the open item in the plan); the port window is hidden by the shell
# only because the click raises the shell.
# The data phase: extern.esp set_stdio/1 (:298-308) gives every external
# port with no format stdio, shown `window`, so the picks of `window`
# below equal the default (a data phase of Yes then exit gives the same
# frame, OBSERVED); the EXTERN click row is not discriminated
PORT_NET = [('popup', 0), ('type', 'in!'), ('graphic', 500, 300),
            ('bind', 'create'), ('popup', 3), ('type', 'm1'), ('graphic', 800, 300),
            ('graphic', 500, 300), ('popup', 1), ('graphic', 800, 300)]
PORT_REGISTER = PORT_NET + [('bind', 'exit'), ('top', 'bind'), ('bind', 'utility'), ('popup', 0),
                            ('popup', 0), ('type', 'pnet'), ('type', 'Port Net'), ('type', '')]
PORT_DATA = PORT_REGISTER + [('graphic', 808, 418), ('popup', 3), ('popup', 0),
                             ('top', 'data'), ('popup', 0), ('extern', 0), ('popup', 0), ('externtitle', 'exit')]
PORT_EXECUTE = PORT_DATA + [('top', 'execute')]
PORT = PORT_EXECUTE + [('type', 'take "fmnet"'), ('click', 60, 40), ('type', 'a.'), ('type', 'eos.'),
                       ('click', 230, 80), ('type', 'exit')]
# each prefix's stop and frame (OBSERVED; PORT_NET on doc.json, the others
# on port.json), and its screen (None: not saved)
PORT_STEPS = [
    (PORT_NET, None, 'waits: mendel##mendel_window < mendel##piping',
     ('1b8dcd74d23e5fbf8eb869618821dfeb1caf7dff349ea44613a2d8df76a033a6', 153034),
     os.path.join(SCREENS, 'mendels_port_net.png')),
    (PORT_REGISTER, D.PORT_TAPE, 'waits: mendel##mendel_window < mendel##piping',
     ('bc8c3c3797a2c67ed288402f3e8900396587f2e2a8227c8c90ea27560e95e6bf', 153095), None),
    (PORT_DATA, D.PORT_TAPE, 'waits: mendel##mendel_window < mendel##phase_window < mendel##mendel_main',
     ('02f536b06451f51fc83e7b0b67070a4e9d60b1ccdd6b3ad979629b5e728e0d5d', 154578),
     os.path.join(SCREENS, 'mendels_port_data.png')),
    (PORT_EXECUTE, D.PORT_TAPE, 'waits: mendel##system_io < mendel##mendel_main',
     ('e9502ac6bf8562b705cf7254d3ca525a2a9d888748954182a456c5df24e1ad65', 159576), None),
    (PORT[:28], D.PORT_TAPE, 'waits: mendel##system_io < mendel##mendel_main',
     ('73299c8345dc5562d1919dade8b448c7a1b7d0bc874c549e3be510377d751b6b', 158705),
     os.path.join(SCREENS, 'mendels_port_window.png')),
    (PORT[:30], D.PORT_TAPE, 'waits: mendel##system_io < mendel##mendel_main',
     ('c50da080faae578040b1b4c633767f4b80bf432f4ce0794f5b492b5781db95ce', 159682),
     os.path.join(SCREENS, 'mendels_port_run.png')),
]
PORT_STOP = 'waits: mendel##system_io < mendel##mendel_main'
PORT_FRAME = ('0ec09860be9ce0cfc895036c7ee16f24a186af7f684efce69e3a3b1d386ff7dd', 159276)
PORT_PNG = os.path.join(SCREENS, 'mendels_port_end.png')
PORT_FIRE = ('9208e92b92eb1fd4ec3b7224cf126aae322a9ef828f4281d738e6802d2390232', 158896,
             os.path.join(SCREENS, 'mendels_port_fire.png'))
PORT_EXCHANGES = 308
PORT_INSTRUCTIONS = 18037463
PORT_LIVE_STOP = 'would suspend: no process is ready: <simpos##process> is suspended'
# the devices on port.json (OBSERVED): the ESP device, fmparts's, the
# shell's window and the external port's window
PORT_DEVICES = dict(esp=58, fmparts=168, shell=153, port=170)
# what register wrote (OBSERVED, register.esp regist_1/2: object_mdl.esp
# write_mdl/3, then obj_code.esp from that .mdl).  m1's head has the
# port's variable (A, in(A)); obj_code.esp writes check_method's Ans with
# writeq/4 and gett/4's table, so it is B (kl0 input_gett4)
PORT_MDL = ("object  pnet([],[in],[]);\n\ndec\n        fmethods([]);\n        states([],[]);\n"
            "        slots([]);\n        ports([]);\n\nbody\n\nmeth\n"
            "        method(m1,[],[],[],[],[in(A)],[],nor):-\n                true |\n                true;\n"
            "\njunk\n\n\nend.")
PORT_KL1 = (":- module pnet.\n:- with_macro pimos.\n:- public\n        check_method / 3,\n"
            "        do_method / 3.\n\n\n\ncheck_method(m1,[A],B):-\n        true | B = yes.\n\n"
            "otherwise.\ncheck_method(_,_,Ans):-\n        true | Ans = no.\n\n"
            "do_method(m1,[A],B):-\n        true | B = [],true.\n\n")
# TEMP>fmnet.dat (link_data.esp, OBSERVED): the port's type stdio (the
# data phase's `window`, link_data.esp:500-522 init/1), its stream to m1
PORT_FMNET = ("external_type(\n        [stdio],\n        []).\n\nexternal(\n"
              "        [('in(pnet,0)',[I1],0)],\n        []).\n\nmethod(\n"
              "        [('m1(pnet,0)',[I1],[],nor,0)]).\n\nplace([]).\n\npriority(\n"
              "        ['m1(pnet,0)']).")

# the TSL-edges step (2026-12-04; the owner's decision 2026-12-04: an OURS
# TSL input whose automaton has a visible g(..) edge, so manual.j:265-266
# §4 (3) [6]-[7] are reached), from TSL_STOP on psi/mendels_tapes/tsl.json
# (PIMOS live from PROMPT.pkl, route doc, with EDGES).  The input, OURS
# (the manual names none): the one domain line EDGES_DOMAIN typed at
# `tsl>` ([4], the keyboard append, as DOIT's `domain([2])`), no formula.
# The held rule it relies on (HELD-SOURCE): graph_omg_pe.k (the tableau's
# graph module, compiled into mendel.exe) generate_new_node_net/6
# :209-214 asks prim:member(MID, APL) of each method the net can fire;
# generate_new_node_net2/7 :216-222 (yes) decomposes it with decomp.kl1
# d(single,AP,true) :100-101, label l([MID],[]), a visible edge, and
# :223-227 (no) labels it l([MID],invisible).  APL is main_to_tab.tsl's
# atomic_propositions, the domain's elements (tsl_input.esp
# domain_elements/2 :392-397, written :382); MID is the name fmnet_data
# gives a flat method (fmnet_data.esp put_number/3 :204-208, OBSERVED in
# TEMP>fmnet.tsl as 't1(example1,1)').  domain([2]) names no method, so
# DOIT's four edges were all invisible; this domain names t1, so t1's
# edges are l(['t1(example1,1)'],[],..) (EDGES_TABLEAU, OBSERVED) and
# main_reduce.es trans_edge_form2/3 (:79-82) makes them g(..): the
# automaton e(1,1,'t1(example1,1)') (EDGES_WRITTEN).  The quoted atom is
# what ck_only_domain/2 (:721-724, atomic_list) accepts; that the PSI's
# putt/2 writes it quoted is INFERENCE (simpos_files.unparse, OURS
# quoting), backed by tsl_interf.esp edge_chk/1, which needs the edge's
# method read back as an atom.  Then ([6]-[7], tsl_interf.esp
# tableau_graph/2): the display menu (graph, mdl, exit; show_menu/3
# :120-127) appears at the mouse; graph (row 0) draws the automaton
# (graphic/5, draw_graphics setting_refresh/2) and the menu comes back
# (display/5's repeat); exit (row 2) restores the net (resume_graphics/5)
# and leaves the tsl phase (tsl_input.esp reread_tsl/3, NextStage top):
# MENDELS waits for a Top Menu pick (EDGES_STOP).  New on the PSI side:
# simpos set (standin/set.esp), a bracketed comma in a vector as one
# element (esplex.Paren; setting.esp:1305), get_atom_string/3 failing on
# an integer (draw_graph.esp line_color/3)
# SUPERSEDED OURS input (2026-12-29): the owner adopted the printed Robot set
# (TR-792 p.24 Fig. 8) as MENDELS's TSL input, psi/test_mendels_robot.py;
# EDGES, SAVE and CONSTRAIN below stay as regression pins only
EDGES_DOMAIN = "domain(['t1(example1,1)'])"
EDGES_DOIT = TSL + [('type', EDGES_DOMAIN), ('type', ''), ('tsltitle', 'doit'), ('type', 'ok.')]
EDGES = EDGES_DOIT + [('popup', 0), ('popup', 2)]
# each prefix's stop and frame (OBSERVED on tsl.json) and its screen
# DISC's owner decision (b) (2026-12-09): a scrolling menu's inside size
# in characters; the TSL menu (tsl_menu, this class as a nature) now gets
# its width in characters in the held turn_down.esp add_item/4, so the TSL
# string wraps onto a second line instead of running past the edge (224
# more dots in each of the three frames; stops, tape and files the same)
EDGES_LIVE_SCREEN = ('0de2156643ee6f687f524b1ebecdd56eaa1f4153f0b62d6d5eefaaac26a30eb6', 155693)
EDGES_STEPS = [
    (EDGES_DOIT, 'waits: mendel##tsl_interface',
     ('72a9c9f5f93b1e813595b57ab987882be3c980cd2b1352880025ebbce27bc577', 157219),
     os.path.join(SCREENS, 'mendels_tsl_menu.png')),
    (EDGES[:-1], 'waits: mendel##tsl_interface',
     ('b3e589043c4b4cc1d7c644987b7898006f63fcecef54fde4a76d63819591f607', 160140),
     os.path.join(SCREENS, 'mendels_tsl_graph.png')),
    (EDGES, 'waits: mendel##mendel_window < mendel##phase_window < mendel##mendel_main',
     ('0de2156643ee6f687f524b1ebecdd56eaa1f4153f0b62d6d5eefaaac26a30eb6', 155693),
     os.path.join(SCREENS, 'mendels_tsl_exit.png')),
]
EDGES_STOP = EDGES_STEPS[-1][1]
EDGES_WRITTEN = {
    'main_to_tab.tsl.1': "ptl.<000a>atomic_propositions(['t1(example1,1)']).<000a>formulas([]).<000a>",
    'tab_to_main.std.1': ("omega_automaton. <000a>methods(['t1(example1,1)']). <000a>start_node(1). <000a>"
                          "omega_nodes([1]). <000a>e(1,1,'t1(example1,1)'). <000a>")}
EDGES_TABLEAU = ('>sys>user>MENDELuser>TEMP>tableau.std.1', 542,
                 "e(0,1,l([],[],[0,1],omg([])),sat).<000a>e(1,1,l(['t1(example1,1)'],[],[0,1],omg([])),sat)."
                 "<000a>e(1,2,l(['t2(example1,1)'],invisible,[0,1],omg([invisible])),sat).<000a>"
                 "e(2,1,l(['t1(example1,1)'],[],[0,1],omg([])),sat).<000a>"
                 "e(2,2,l(['t2(example1,1)'],invisible,[0,1],omg([invisible])),sat).<000a>")
EDGES_EXCHANGES = 253
EDGES_INSTRUCTIONS = 10304511
EDGES_LIVE_STOP = 'would suspend: no process is ready: <simpos##process> is suspended'

# TSL [7] mdl and [8] save (manual.j:266-267, 2026-12-09; psi/readme/
# mendels_drives.md "TSL [7] mdl and [8] save"), replayed on tsl_save.json
# (PIMOS live from PROMPT.pkl, route doc, with SAVE).  After the doit
# step's `ok.`: graph (row 0, as EDGES), mdl (row 1: tsl_interf.esp
# graphic/5 :144-154 writes the automaton as the MDL object '$current',
# state '$e1', TEMP>$current.mdl/.kl1/.med, and expands it on the
# graphic pane), exit (row 2).  [8]: the Top Menu's tsl, given TWICE: the
# first click only selects the Top Menu window (the status band's box
# basic_window/4, OBSERVED), by the OURS coordinator rule "the first click
# on a window not selected only selects it" (standin/coordinator.esp
# clicked/4, pmacs.md §4.6): `ok.` was typed in MENDELS's system window
# (mendel##io_win, then the selected window), which is removed after it,
# leaving no window selected (the coordinator's `selected` 0 from SAVE[:29]
# to SAVE[:32], traced 2026-12-09; the display menu's picks go to the
# menu, not to clicked/4); the second enters the tsl phase with no `Change
# phase ?` (OBSERVED).  Then the TSL window's save (tsl_input.esp
# save_command/0 :274-282): `file name>` at the system window
# (open_file/3 :1087-1095), the OURS name pnet.tsl, the domain line
# written to USER>pnet.tsl (write_string, no newline: the held code's),
# `*: save end` (system_io.esp:407), and tsl_input waits again.  PIMOS
# is not asked: the instruction count is EDGES's, the tape tsl.json's
# 253 exchanges and 5 empty ones (OBSERVED).  Injections OBSERVED
# 2026-12-09 (tools/injections/mendels_save.json): drive_tsl_clicked_once
# and drive_picks_graph_not_mdl fail test_save_live and test_save_steps;
# first_click_not_only_selects (coordinator clicked/4) fails test_save_steps
SAVE = EDGES_DOIT + [('popup', 0), ('popup', 1), ('popup', 2),
                     ('top', 'tsl'), ('top', 'tsl'), ('tsltitle', 'save'), ('type', 'pnet.tsl')]
SAVE_STEPS = [
    (SAVE[:31], 'waits: mendel##tsl_interface',
     ('bf8accd4c67d753b217d0957f223dd098e206b7949951532c4ee7dd2a3af61c6', 158707),
     os.path.join(SCREENS, 'mendels_tsl_mdl.png')),
    # exit after mdl: the same frame as EDGES's exit after graph
    (SAVE[:32], EDGES_STOP, EDGES_STEPS[-1][2], None),
    # the first tsl click: only the status band's box (basic_window/4)
    (SAVE[:33], EDGES_STOP,
     ('2e7f88e034730f806b35c5d22334f9aa66cc1b16bf9c4a654dd50611b673abf0', 148725), None),
    (SAVE[:34], 'waits: mendel##mendel_window < mendel##tsl_input',
     ('e1aec35eba99c9329d46392221eaef856b9003edb23414c5ef81b58051c58430', 149441), None),
    (SAVE[:35], 'waits: mendel##system_io < mendel##tsl_input',
     ('b3343c5e7f2eed32fe83db9567c695a22ef3a65945844a95e5c74aeade5ad870', 149365), None),
    (SAVE, 'waits: mendel##mendel_window < mendel##tsl_input',
     ('aabc67f0fbcb1a9c458cacf9bfaeaba330a780654fcbccaddd97089ac28d712f', 149034),
     os.path.join(SCREENS, 'mendels_tsl_save.png')),
]
# The replayed frames above follow DISC's owner decision (b) (a scrolling
# menu's inside in characters, 2026-12-09): 224 dots more each, as
# EDGES_STEPS; the tape keeps the screen it was recorded with (below)
# until it is re-recorded on the current stand-ins
SAVE_LIVE_SCREEN = ('aabc67f0fbcb1a9c458cacf9bfaeaba330a780654fcbccaddd97089ac28d712f', 149034)
SAVE_WRITTEN = {
    'pnet.tsl.1': (52, "domain(['t1(example1,1)'])"),
    '$current.mdl.1': (360, "object  '$current'([],[],[]);<000a><000a>dec<000a>        fmethods([]);<000a>"
                            "        states(['$e1'],['$e1']);<000a>        slots([]);<000a>        ports([]);"
                            "<000a><000a>body<000a>        example1([],[],[]);<000a><000a>meth<000a><000a>junk"
                            "<000a><000a><000a>end."),
    '$current.med.1': (24, '[],[],[],[].'),
}
SAVE_EXCHANGES = 258

# each click's stop (signature, frame), OBSERVED: the `Change phase ?`
# menu open (mendel_main waits for it); Yes: the tsl phase, tsl_input
# waits for a pick (Top Menu's tsl inverted); `** empty **`: its menu
# open; append: append's menu (file, keyboard) open
TSL_STEPS = [
    ('waits: mendel##mendel_main',
     ('dd069c5e25b2317f0c1153cec113f134b60287b09a80c0db5518ce927beef572', 151952)),
    ('waits: mendel##mendel_window < mendel##tsl_input',
     ('1f42e0980a5955fc26a1340e165b2df5d259f964ac239933e0c6951588683442', 153426)),
    # re-pinned 2026-12-12 (the font sweep): the `** empty **` menu drawn
    # in the fonts MENDELS gives the temporary_menu (lib_win.esp)
    ('waits: mendel##tsl_input < mendel##mendel_main',
     ('5bc9343b46c043f279f0ef304c7a5e19fdd66ade6b568ecaf3603a4dfb184093', 155201)),
    ('waits: mendel##tsl_input',
     ('d043006db282917380561c09f4561500c676c892bd246d61fa8adc108d3ee419', 154842)),
]

# MENDELS's census-30 gaps (2026-12-01): the shrunk drives of the four
# loud stops `census 1 100 30 --shrink` found on 2eb566f1 (seeds 78, 61,
# 68, 40; psi/readme/mendels_drives.md "MENDELS's census-30 gaps"), each
# with the stop it reaches now
CENSUS30 = {
    # delete_item/2 by an item id (extern.esp:167 `empty`): as_menu.esp
    'equal_string_on_empty': ([('popup', 0), ('type', 'p1'), ('popup', 0), ('popup', 1)],
                              'waits: mendel##mendel_window < mendel##piping', 4),
    # get_activity/2 on the method editor's message window (med_mesg.esp:86)
    'get_activity': ([('graphic', 643, 382), ('bind', 'utility'), ('popup', 3), ('bind', 'clear')],
                     'waits: mendel##med_window < mendel##method_editor', 4),
    # frozen/2 (blt 04) in items_to_slots/2 (med_comm.esp:407), then the
    # temporary_menu's retrieve_all_items/2, retrieve_item/3, delete_item/2
    # (its last click was ('top', 'bind'), (491, 29), which fell on the
    # method editor title's `slots` while its items were test_11's 11-dot
    # cells; in kanji_16's 16-dot cells `slots` is x 708-788 (2026-12-09,
    # the glyph commands), so the click is given there)
    'slots_command': ([('graphic', 732, 505), ('bind', 'utility'), ('popup', 3), ('click', 748, 29)],
                      'waits: mendel##med_meth_command < mendel##method_editor', 4),
    # get_offsets/3 and get_margins/5 (draw_style.esp:472-474), then
    # draw_string/6 (:225) and the superior's read_sense/6 (garnet_win.esp:743)
    'get_offsets': ([('graphic', 1210, 138), ('bind', 'garnet'), ('popup', 2)],
                    'polls: mendel##garnet_window < mendel##library_window < mendel##bind_window '
                    '< mendel##piping', 3),
    # seed 40's next stop after those (the census on this step's first
    # changes): the garnet window's mouse marker (garnet_win.esp:829-843,
    # :911 reset_mouse_marker/2) and get_mouse_position/3 (:745)
    'mouse_marker': ([('graphic', 1210, 138), ('bind', 'garnet'), ('popup', 2), ('bind', 'garnet')],
                     'waits: mendel##library_window', 4),
    # seed 40 (the census-30 seed 40 step, 2026-12-01): the Top Menu bind
    # saves the key tree (key_tree.esp save/2): pathname get_last/4's blt
    # 5c searching backwards (before: 'built-in: search_character
    # backwards 35..0: unwitnessed'), symbolizer get_variable/5 and
    # standard_output_file putt/4 (before: each 'not in the stand-in');
    # it writes tree.key and tree.obj as the held files (test_key_tree_save)
    # and polls in the garnet window again
    'search_backwards': ([('graphic', 1210, 138), ('bind', 'garnet'), ('popup', 2), ('top', 'bind')],
                         'polls: mendel##garnet_window < mendel##library_window < mendel##bind_window '
                         '< mendel##piping', 4),
}

SEEDS = {
    4: ('polls: mendel##marker_input < mendel##bind_window < mendel##piping < mendel##mendel_main', 8),
    15: ('waits: mendel##mendel_window < mendel##piping', 8),
}


def esp_device_io(path, dev=50):
    """the ESP device's (device DEV's: 50 on doc.json, 58 on the execute
    route's tape, which has the adapter compile's devices before it)
    string I/O on the tape, from the compile1 answer on: ('<', answer) for
    the PSI's, ('>', text) for PIMOS's io"""
    with open(path) as f:
        tape = json.load(f)
    out = [(x[0], x[3]) for x in mendels.strings_io(tape) if x[0] in '<>' and x[1] == dev]
    return out[out.index(('<', REGISTER_ANSWER)):]


def pimos_files(m):
    """{full name: (bytes high byte first, text)} of every file node of
    the PSI's tree under MENDELuser (PIMOS's writes reach it through the
    held pimos_file since the FEP store step)"""
    out, todo = {}, [m.get_slot(K.ClassRef('simpos##directory'), 'root')]
    while todo:
        t = K.deref(m.get_slot(todo.pop(), 'entries'))
        while isinstance(t, K.Cons):
            node = K.deref(K.deref(t.args[0]).args[1])
            t = K.deref(t.args[1])
            if node.cid == 'simpos##directory':
                todo.append(node)
                continue
            name = m.get_slot(node, 'full_name').text
            c = K.deref(m.get_slot(node, 'contents'))
            if 'MENDELuser' in name and hasattr(c, 'codes'):
                out[name] = (b''.join(bytes([x >> 8, x & 255]) for x in c.codes()), c.text)
    return out


def library_items(m):
    """the ids of the library window's items (parts_window_normal)"""
    W = K.Var()
    m.reset()
    for _ in m.solve_send(K.ClassRef('mendel##mendel_window'), 'get_window_object',
                          [K.Atom('parts_window_normal'), W, K.ClassRef('mendel##mendel_window')]):
        break
    out, t = [], K.deref(m.get_slot(K.deref(W), 'items'))
    while isinstance(t, K.Cons):
        it = K.deref(t.args[0])
        out.append(str(K.deref(it.args[2])))
        t = K.deref(t.args[1])
    return out


def written(m):
    """(full name, size, text) of every file a standard_output_file made,
    found in the store by walking it from the root"""
    outs, todo = [], [m.get_slot(K.ClassRef('simpos##directory'), 'root')]
    while todo:
        t = K.deref(m.get_slot(todo.pop(), 'entries'))
        while isinstance(t, K.Cons):
            node = K.deref(K.deref(t.args[0]).args[1])
            t = K.deref(t.args[1])
            if node.cid == 'simpos##directory':
                todo.append(node)
            elif any(node is f for f in getattr(m, 'output_files', ())):
                outs.append((m.get_slot(node, 'full_name').text, m.get_slot(node, 'size'),
                             K.deref(m.get_slot(node, 'contents')).text))
    return sorted(outs)


def held_mdl_pool():
    """[(Op, Type, Priority), ...] of the held mdl_ckutil.esp
    set_mdl_operator/1 (:230-288, HELD-SOURCE), newest first as the pool
    keeps them: read from the archive's text, not retyped"""
    import re
    src = mendels.esp_sources()['mdl_ckutil.esp']
    body = src[src.index('set_mdl_operator(StdObject) :-'):src.index('add_operator(Pool,Operator,')]
    pool = [(m.group(1), m.group(2), int(m.group(3))) for m in
            re.finditer(r"add_operator\(Pool,\( '(.*?)'\s*\),\s*(\w+)\s*,\s*(\d+)\)", body)]
    return pool[::-1]


def held_mdl_input_pool():
    """the pool mdl_input.esp:49-62 set_op/1 leaves (HELD-SOURCE): that of
    held_mdl_pool() with every entry of the five removed names gone and
    their five add_operator/4 added, newest first"""
    import re
    src = mendels.esp_sources()['mdl_input.esp']
    body = src[src.index('set_op(Obj) :-'):src.index('clear(Class) :-')]
    gone = re.findall(r':remove_operator\(Pool,(\w+)\)', body)
    added = [(m.group(1), m.group(2), int(m.group(3))) for m in
             re.finditer(r':add_operator\(Pool,(\w+),(\w+),(\d+)\)', body)]
    return added[::-1] + [e for e in held_mdl_pool() if e[0] not in gone]


# the held mendels/example*.mdl and MDL_TEXT read with that pool (OBSERVED
# 2026-11-30): the shapes mdl_ckutil.esp:39-61 mdl_to_division/3 takes,
# {object, {dec, Head, {body, Dec, ...}}}, `;` postfix before each division
MDL_READ = {
    'mendels/example1.mdl':
        '{object,{dec,{;,{example1,[],[],[]}},{body,{;,{fmethods,[]},{;,{states,[s0],[s0]},'
        '{;,{slots,[]},{;,{ports,[]}}}}},{meth,{junk,{;,{:-,{method,t1,[s0],[s0],[],[],[],[],exp},'
        '{|,true,true}},{;,{:-,{method,t2,[s0],[s0],[],[],[],[],nor},{|,true,true}}}},end}}}}}',
    'mendels/example3.mdl':
        '{object,{dec,{;,{example3,[mid],[],[]}},{body,{;,{fmethods,[mid]},{;,{states,[],[]},'
        '{;,{slots,[]},{;,{ports,[]}}}}},{meth,{;,{example2,[{/,mid,t1}],[],[]},'
        '{;,{example2,[{/,mid,t1}],[],[]}}},{junk,end}}}}}',
    'MDL_TEXT':
        '{object,{dec,{;,{$current,[],[],[]}},{body,{;,{fmethods,[]},{;,{states,[],[]},'
        '{;,{slots,[]},{;,{ports,[]}}}}},{meth,{junk,end}}}}}',
}
# the same read with mdl_input's pool (OBSERVED 2026-11-30): the shapes
# mdl_input.esp:121-180 set_data/4 takes, object(';'({_,OM,IP,OP},Tail)),
# dec(Dec), ';'(fmethods(F),Tail), ';'({ports,L},Tail), body(SubObj)
MDL_INPUT_READ = {
    'mendels/example1.mdl':
        '{object,{;,{example1,[],[],[]},{dec,{;,{fmethods,[]},{;,{states,[s0],[s0]},{;,{slots,[]},'
        '{;,{ports,[]},{body,{meth,{;,{:-,{method,t1,[s0],[s0],[],[],[],[],exp},{|,true,true}},'
        '{;,{:-,{method,t2,[s0],[s0],[],[],[],[],nor},{|,true,true}},{junk,end}}}}}}}}}}}}',
    'mendels/example3.mdl':
        '{object,{;,{example3,[mid],[],[]},{dec,{;,{fmethods,[mid]},{;,{states,[],[]},{;,{slots,[]},'
        '{;,{ports,[]},{body,{;,{example2,[{/,mid,t1}],[],[]},{;,{example2,[{/,mid,t1}],[],[]},'
        '{meth,{junk,end}}}}}}}}}}}}',
    'MDL_TEXT':
        '{object,{;,{$current,[],[],[]},{dec,{;,{fmethods,[]},{;,{states,[],[]},{;,{slots,[]},'
        '{;,{ports,[]},{body,{meth,{junk,end}}}}}}}}}}',
}


# MENDELS's rest of manual.j §4 (2026-12-27; psi/readme/mendels_drives.md
# "The TSL formula, proved and run").  Every typed name, formula, datum and
# number is OURS (the manual names none), the steps are the manual's.
#
# FORMULAS, manual.j:259-262 §4 (3) [2]-[4] on doc.json: the domain line and
# the three formulas of the one printed TSL window, SCREENSHOT FGCS'92 demo
# 18 (92jDEMO18.pdf p4, figure 2, pane [6]); that figure's net (exp92) is
# not held, so nothing is proved here: what matches is what the panes show.
# Typed with the user-interface operators, a key each: HELD-SOURCE
# med_editor.esp:50-57 gives each one a PF key that enters its JIS code.
PRINTED_DOMAIN = 'domain([init_act,append_datas,find_changes,renew_DB,trigger_klgs,eval_klgs])'
# the panes' text as printed, on 16-dot cells: a space after a prefix
# operator before `(` and between two operators, none elsewhere; a row is
# cut at the inside's characters less 2 and goes on 4 cells in
PRINTED_FORMULAS = ['□ (append_datas⇒ ○ (¬renew_DB∪find_changes))',
                    '□ (append_datas⇒ ○ (¬trigger_klgs∪renew_DB))',
                    '¬append_datas∪init_act']
SPC_APPEND = [('click', 60, 766), ('popup', 0), ('popup', 1)]
FORMULAS = TSL + [('type', PRINTED_DOMAIN), ('type', '')] + SPC_APPEND + [
    ('type', f.replace(' ', '')) for f in PRINTED_FORMULAS] + [('type', '')]
FORMULAS_STOP = 'waits: mendel##mendel_window < mendel##tsl_input'
FORMULAS_FRAME = ('1bbb98a84c3535a862ccc96b0f721ef46e0bbfb70df3670f507b7bbbe817c78a', 153949)
FORMULAS_PNG = os.path.join(SCREENS, 'mendels_tsl_formulas.png')
# LEVEL, manual.j:247-251 §4 (2) [3]-[4]: special_reduce, `back to the
# level>` answered 1 on the expanded, unchanged example1: one level up
LEVEL = EXPAND + [('bind', 'utility'), ('popup', 1), ('type', '1')]
LEVEL_FRAME = ('6b9d27958dc3e1abdf316ea67e24b15138bf2afce2eed0cea487ff99e74c09b1', 150205)
LEVEL_STOP = 'waits: mendel##mendel_window < mendel##piping'
# DETAIL, manual.j:234-235 §4 (1) 《詳細の作成》: BIND utility's
# method_editor on example1's t1; a click in the meth pane, `;` rubbed out
# (BS twice: the line's end, then `;`), `,` RETURN `true;` RETURN; check; exit
DETAIL = [('bind', 'utility'), ('popup', 3), ('click', 300, 300),
          ('type', '<0008><0008>,'), ('type', 'true;'), ('click', 1068, 30), ('click', 1204, 30)]
DETAIL_AT = [(EXPAND + DETAIL[:6], 'waits: mendel##med_window < mendel##method_editor',
              ('ad7c59101e6310b0003cc5f693946397f48ac61a0a2deca0fc995ed80714a355', 133588), os.path.join(SCREENS, 'mendels_method_editor.png')),
             (EXPAND + DETAIL, 'waits: mendel##mendel_window < mendel##piping', ('c73a25b5c17e2b169db59cce51aad0d0f48dbf87d0b8e91d615321265f20d042', 155167), None)]
DETAIL_BODY = ("        method(t1,[s0],[s0],[],[],[],[],exp):-\n                true |\n"
               "                true,\n                true;\n")
# CONSTRAIN, §4 (1)-(6) in one run on the execute route: DETAIL; the
# formula "after t1 fires it does not fire again until t2 has" on the open
# example1 (plain names, as the printed figure's; a subobject's
# 't1(example1,1)' is proved too, but object_mdl.esp loop_method_list/7
# gives the arbiter only the object's own methods); doit; `ok.`; graph, mdl,
# exit; reduce, register, compile (as COMPILE); expand; execute; take.
# PIMOS's tableau gives the automaton of the formula (CONSTRAIN_EDGES: from
# state 2, after t1, only t2 leaves), MENDELS makes it part of the program
# (CONSTRAIN_MDL: t1 takes $e1 to $e2, t2 becomes $t2_1 | $t2_2), and the
# run fires it: after each t1 the next is $t2_2, never $t2_1
# (CONSTRAIN_FIRES; example1 alone also takes turns, execute.json, so the
# arbiter's own transitions are the evidence, not the turns).
# HELD-SOURCE oddity, not ours: expand_mdl.esp:364-371 states/5 marks only
# the first initial state on, so mdl draws $e1 without its token; the .mdl
# has both.
CONSTRAIN_FORMULA = '□(t1⇒○(¬t1∪t2))'
CONSTRAIN_DOIT = EXPAND + DETAIL + [
    ('top', 'tsl'), ('popup', 0), ('tsl', 0), ('popup', 0), ('popup', 1),
    ('type', 'domain([t1,t2])'), ('type', '')] + SPC_APPEND + [
    ('type', CONSTRAIN_FORMULA), ('type', ''), ('tsltitle', 'doit'), ('type', 'ok.')]
CONSTRAIN_REGISTER = CONSTRAIN_DOIT + [
    ('popup', 0), ('popup', 1), ('popup', 2), ('top', 'bind'), ('top', 'bind'), ('bind', 'utility'), ('popup', 0),
    ('popup', 0), ('popup', 0), ('type', ''), ('popup', 0), ('type', ''), ('type', '')]
CONSTRAIN = CONSTRAIN_REGISTER + [('graphic', 700, 400), ('popup', 3), ('popup', 0),
                                  ('top', 'execute'), ('popup', 0), ('type', 'take "fmnet"')]
_N = len(CONSTRAIN_DOIT)
CONSTRAIN_STEPS = [
    (CONSTRAIN[:_N + 1], 'waits: mendel##tsl_interface', ('5cbdaeaba199a51058659d6d444774c7877d947078dae9db57a436b0a257df1a', 163035),
     os.path.join(SCREENS, 'mendels_formula_graph.png')),
    (CONSTRAIN[:_N + 2], 'waits: mendel##tsl_interface', ('c67497ec3edd30b7578047c9150f133e96dd00d84c147ead0cfb57425d3750f1', 168150),
     os.path.join(SCREENS, 'mendels_formula_mdl.png')),
]
CONSTRAIN_EDGES = [('main_to_tab.tsl.1', "ptl.\natomic_propositions([t1,t2]).\n"
                    "formulas(['**'((t1=>'@@'('$'('~~'(t1),t2))))]).\n"),
                   ('tab_to_main.std.1', "omega_automaton. \nmethods([t2,t1]). \nstart_node(1). \n"
                    "omega_nodes([2,1]). \ne(1,1,t2). \ne(2,1,t2). \ne(1,2,t1). \n")]
CONSTRAIN_MDL = [
    "states([s0,'$e1','$e2'],[s0,'$e1']);",
    "method(t1,[s0,'$e1'],[s0,'$e2'],[],[],[],[],exp):-\n                true |\n"
    "                true,\n                true;",
    "method('$t2_1',['$e1'],['$e1'],[],[],[],[],nor):-",
    "method('$t2_2',['$e2'],['$e1'],[],[],[],[],nor):-",
    "ormethod(or1,['$t2_1','$t2_2'],t2);"]
CONSTRAIN_STOP = 'waits: mendel##system_io < mendel##mendel_main'
CONSTRAIN_FRAME = ('de2640b34163a6ebd842cd66b87d9992dfe6bb430cd9e5a816041aef413d2e43', 161575)
CONSTRAIN_PNG = os.path.join(SCREENS, 'mendels_constrain_run.png')
CONSTRAIN_BLINK = ('6cb97235f8b6879d677184184e05eaeada306a913e56e017a4118052ae54be5d', 161068, os.path.join(SCREENS, 'mendels_constrain_fire_t1.png'))
CONSTRAIN_EXCHANGES = 431
CONSTRAIN_FIRES = 72
CONSTRAIN_BUDGET = 24000000
# LIST, §4 (4) [3] with `list` in place of PORT's `window` (extern.esp
# data_modify/2 asks `list>`), (6) [2] "データが設定されていれば実行開始": no
# port window opens, m1 fires once per datum and the net ends by itself
LIST_DATA = PORT_DATA[:-2] + [('popup', 2), ('type', '[a,b]'), ('externtitle', 'exit')]
LIST = LIST_DATA + [('top', 'execute'), ('type', 'take "fmnet"'), ('type', 'exit')]
LIST_STOP = 'waits: mendel##system_io < mendel##mendel_main'
LIST_FRAME = ('977dafd33e63ca490e17b2d4dada3ef64ff93ce71e8d9810b67cd305402fdcc9', 158465)
LIST_PNG = os.path.join(SCREENS, 'mendels_list_end.png')
LIST_EXCHANGES = 302
LIST_INSTRUCTIONS = 18011053


def pane_rows(m, name):
    """the item strings of the menu in MENDELS's window slot NAME"""
    win = K.deref(m.get_slot(K.ClassRef('mendel##mendel_window'), name))
    t = K.deref(m.get_slot(win, 'items'))
    t = K.deref(t.term) if hasattr(t, 'term') else t
    out = []
    while isinstance(t, K.Cons):
        out.append(K.deref(K.deref(t.args[0]).args[0]).text)
        t = K.deref(t.args[1])
    return out


def jis_chars(text):
    """a kl0 string's text with its two-byte cells as characters"""
    return re.sub('<([0-9a-f]{4})>', lambda g: bytes(
        b | 0x80 for b in bytes.fromhex(g.group(1))).decode('euc_jp'), text)


def fires(tape):
    """the transitions fired, off the tape: the on(Name) sent to fmparts's
    device, `$t2_1(example1,0)/t2(example1,0)` as `$t2_1`"""
    out = []
    for x in mendels.strings_io(tape):
        got = re.match(r"on\('(\$?\w+)\(", x[3]) if x[0] == '>' and len(x) > 3 and x[3] else None
        if got:
            out.append(got.group(1))
    return out


class Drives(unittest.TestCase):
    def test_net(self):
        sig, given, psi = D.run(D.NET)
        self.assertEqual((sig, given), (NET_STOP, 7))
        fr = windev.device(psi.m).frame
        self.assertEqual((windev.pbm_sha256(fr), fr.count()), NET_FRAME)
        with open(NET_PNG, 'rb') as f:
            self.assertEqual(windev.png_bytes(fr), f.read())

    def test_poll(self):
        self.assertEqual(D.run(POLL)[:2], (POLL_STOP, 2))

    def test_move(self):
        sa, _ga, pa = D.run(POLL)
        sb, gb, pb = D.run(MOVE)
        self.assertEqual((sb, gb), (POLL_STOP, 3))
        fa, fb = windev.device(pa.m).frame, windev.device(pb.m).frame
        xs, ys = [], []
        for y in range(len(fa.rows)):
            d = fa.rows[y] ^ fb.rows[y]
            if d:
                ys.append(y)
                xs += [x for x in range(1280) if (d >> (1279 - x)) & 1]
        self.assertEqual((min(xs), max(xs), min(ys), max(ys)), MOVE_DIFF)

    def test_extern(self):
        self.assertEqual(D.run(EXTERN)[:2], (EXTERN_STOP, 2))

    def test_garnet(self):
        sig, given, psi = D.run(GARNET)
        self.assertEqual((sig, given), (GARNET_STOP, 3))
        self.assertEqual(written(psi.m), GARNET_FILES)
        fr = windev.device(psi.m).frame
        self.assertEqual((windev.pbm_sha256(fr), fr.count()), GARNET_FRAME)

    def test_mdl(self):
        pools = []
        orig = K.Machine.input_pool

        def spy(m, inp):
            r = orig(m, inp)
            pools.append(r)
            return r
        K.Machine.input_pool = spy
        try:
            sig, given, psi = D.run(MDL)
        finally:
            K.Machine.input_pool = orig
        self.assertEqual((sig, given), (MDL_STOP, 3))
        self.assertEqual(written(psi.m), MDL_FILES)
        # the .mdl was read once with a pool, mdl_input set_op/1's
        self.assertEqual([p for p in pools if p is not None], [held_mdl_input_pool()])
        self.assertEqual(len(pools[-1]), MDL_INPUT_POOL_SIZE)
        # read/3's first clause ran (only it sets data): set_data/4,
        # method_outmethod/2 and freeze/2 took the term, the empty net's
        # [OM,IP,OP,P,Slots,States,SO,M,OrM] (OBSERVED)
        data = psi.m.get_slot(K.ClassRef('mendel##mdl_input'), 'mendel##mdl_input$data')
        self.assertEqual(repr(data), MDL_INPUT_DATA)
        ex = K.ClassRef('mendel##expand_mdl')
        self.assertEqual(tuple(repr(psi.m.get_slot(ex, 'mendel##expand_mdl$' + s))
                               for s in ('junk', 'data')), MDL_EXPAND_SLOTS)

    def test_bad_name(self):
        self.assertEqual(D.run(BAD_NAME)[:2], (BAD_NAME_STOP, 2))

    def test_in(self):
        self.assertEqual(D.run(IN)[:2], (IN_STOP, 2))

    def test_or(self):
        sig, given, psi = D.run(OR)
        self.assertEqual((sig, given), (OR_STOP, 4))
        fr = windev.device(psi.m).frame
        self.assertEqual((windev.pbm_sha256(fr), fr.count()), OR_FRAME)

    def test_mouse(self):
        self.assertEqual(D.run(MOUSE)[:2], (MOUSE_STOP, 2))

    def test_expand(self):
        sig, given, psi = D.run(EXPAND)
        self.assertEqual((sig, given), (EXPAND_STOP, 6))
        fr = windev.device(psi.m).frame
        self.assertEqual((windev.pbm_sha256(fr), fr.count()), EXPAND_FRAME)
        with open(EXPAND_PNG, 'rb') as f:
            self.assertEqual(windev.png_bytes(fr), f.read())
        # the net read from example1.save (data_io.esp restore_data/2),
        # every link restored: save_data/2 (what register_pro/2,
        # top_down.esp:677-681, writes as SaveL) gives back the held
        # file's SaveL byte for byte (KNOWN-PLAINTEXT: the held file is
        # `[normal,0,0,SaveL]`)
        import ifs_sweep
        import simpos_files
        held = ifs_sweep.archive(mendels.ARCHIVE)['mendels/example1.save'].decode('ascii')
        self.assertTrue(held.startswith('[normal,0,0,') and held.endswith(']'))
        (r,) = K.call_class_method(psi.m, 'mendel##data_main', 'save_data', [K.Var()])
        self.assertEqual(simpos_files.unparse(K, K.resolve(r[0])), held[len('[normal,0,0,'):-1])

    def test_edit_expanded(self):
        sig, given, psi = D.run(EDIT)
        self.assertEqual((sig, given), (EDIT_STOP, 11))
        fr = windev.device(psi.m).frame
        self.assertEqual((windev.pbm_sha256(fr), fr.count()), EDIT_FRAME)

    def test_reduce(self):
        self.assertEqual(D.run(REDUCE)[:2], (REDUCE_STOP, 14))
        sig, given, psi = D.run(REDUCE_UP)
        self.assertEqual((sig, given), (REDUCE_UP_STOP, 8))
        fr = windev.device(psi.m).frame
        self.assertEqual((windev.pbm_sha256(fr), fr.count()), REDUCE_UP_FRAME)

    def test_register_yes(self):
        # `register?` yes (the owner's decision), then the four OURS
        # answers (REGISTER_ASKS), to REGISTER_STOP
        for acts, stop, given, frame in REGISTER_ASKS:
            sig, g, psi = D.run(acts)
            self.assertEqual((sig, g), (stop, given))
            fr = windev.device(psi.m).frame
            self.assertEqual((windev.pbm_sha256(fr), fr.count()), frame, given)
        sig, given, psi = D.run(REGISTER)
        self.assertEqual((sig, given), (REGISTER_STOP, 19))
        fr = windev.device(psi.m).frame
        self.assertEqual((windev.pbm_sha256(fr), fr.count()), REGISTER_FRAME)
        with open(REGISTER_PNG, 'rb') as f:
            self.assertEqual(windev.png_bytes(fr), f.read())
        # the ESP device's answers (packets the PSI sent, the tape's) and
        # PIMOS's next io to it: compile1 out, compiled1 in (and, on the
        # tape since the doit step, the DOIT drive's `tableau` out; since
        # the ok step, the OK drive's `tableau_exit` in)
        self.assertEqual(psi.unanswered, [])
        self.assertEqual(esp_device_io(D.TAPE), [('<', REGISTER_ANSWER), ('>', COMPILE_ANSWER),
                                                 ('<', 'tableau'), ('>', 'tableau_exit')])
        # the files written, against the held ones (the archive's)
        import ifs_sweep
        held = {n: ifs_sweep.archive(mendels.ARCHIVE)['mendels/example1.' + n].decode('latin-1')
                for n in ('mdl', 'kl1')}
        got = {name: text.replace('<000a>', '\n') for name, _sz, text in written(psi.m)}
        d = '>sys>user>MENDELuser>'
        self.assertEqual(sorted(got), [d + 'PARTS>example1.kl1.1', d + 'PARTS>example1.mdl.1',
                                       d + 'TEMP>$current.kl1.1', d + 'TEMP>$current.mdl.1'])
        # the copies kept in TEMP: the held files (copied from PARTS)
        self.assertEqual(got[d + 'TEMP>$current.mdl.1'], held['mdl'])
        self.assertEqual(got[d + 'TEMP>$current.kl1.1'], held['kl1'])
        # the object code: the held example1.kl1 byte for byte
        # (KNOWN-PLAINTEXT; p1 is internal, so the code is unchanged)
        self.assertEqual(got[d + 'PARTS>example1.kl1.1'], held['kl1'])
        # the MENDEL source: the held example1.mdl with the port p1 the
        # edit made (EDIT), and nothing else
        self.assertEqual(held['mdl'].count('ports([]);'), 1)
        self.assertEqual(got[d + 'PARTS>example1.mdl.1'],
                         held['mdl'].replace('ports([]);', 'ports([p1([])]);'))

    def test_compile(self):
        # the compile step (2026-12-01): PIMOS's compiled1 answered on the
        # tape; `please return` RETURN (OURS); the library entry and the
        # move one level up (COMPILE_STOP)
        sig, given, psi = D.run(COMPILE)
        self.assertEqual((sig, given), (COMPILE_STOP, 20))
        fr = windev.device(psi.m).frame
        self.assertEqual((windev.pbm_sha256(fr), fr.count()), COMPILE_FRAME)
        with open(COMPILE_PNG, 'rb') as f:
            self.assertEqual(windev.png_bytes(fr), f.read())
        self.assertEqual(psi.unanswered, [])
        import ifs_sweep
        arch = ifs_sweep.archive(mendels.ARCHIVE)
        held = lambda n: arch['mendels/' + n].decode('latin-1')
        got = {name: text.replace('<000a>', '\n') for name, _sz, text in written(psi.m)}
        d = '>sys>user>MENDELuser>'
        self.assertEqual(sorted(got), [d + 'PARTS>example1.kl1.1', d + 'PARTS>example1.mdl.1',
                                       d + 'PARTS>example1.med.1', d + 'PARTS>example1.save.1',
                                       d + 'SYSTEM>tree.key.1', d + 'SYSTEM>tree.obj.1',
                                       d + 'TEMP>$current.kl1.1', d + 'TEMP>$current.mdl.1'])
        # the library entry (set_register_object/6, method_editor
        # save_library/1, object_lib save/1): the method data and the key
        # tree the held files byte for byte (KNOWN-PLAINTEXT); the net's
        # save and the object tree the held ones with the edit's port p1
        self.assertEqual(got[d + 'PARTS>example1.med.1'], held('example1.med'))
        self.assertEqual(got[d + 'SYSTEM>tree.key.1'], held('tree.key'))
        old_save = held('example1.save')
        self.assertEqual(old_save.count('[],[],[(t1,1'), 1)
        self.assertEqual(old_save.count(')],[],[[],[]],[]]]'), 1)
        self.assertEqual(got[d + 'PARTS>example1.save.1'], old_save.replace(
            '[],[],[(t1,1', '[(p1,1,port,(662,568),4)],[],[(t1,1').replace(
            ')],[],[[],[]],[]]]', ")],[(p1,1,port,'$non')],[[],[]],[]]]"))
        old_obj = held('tree.obj')
        tail = '"Example No. 1",">sys>user>MENDELuser>PARTS>",[],[],[],[]])'
        self.assertEqual(old_obj.count(tail), 1)
        self.assertEqual(got[d + 'SYSTEM>tree.obj.1'], old_obj.replace(
            tail, tail.replace('[],[],[],[]])', '[],[],[(p1,[])],[]])')))
        # what PIMOS wrote, from the PSI's tree (its files are the PSI's
        # since the FEP store step): the compiler's messages, and the
        # library mdllibrary.exe, which is NOT the held one: four modules
        # (example1 twice) to the held three; example1, compiled here, has
        # its source path without the real FEP's node prefix `tspsi579::`
        # that the held file gives all three (example2 and example3, as
        # loaded from the held library, keep it)
        files = pimos_files(psi.m)
        self.assertEqual(files[d + 'TEMP>compiler.msg.1'][1].replace('<000a>', '\n'), COMPILE_MSG)
        lib = files[d + 'SYSTEM>mdllibrary.exe.1'][0]
        hlib = arch['mendels/mdllibrary.exe']
        self.assertEqual((len(lib), len(hlib)), (2146, 1632))
        self.assertEqual((lib[:6], hlib[:6]), (bytes.fromhex('55020004ffff'), bytes.fromhex('55020003ffff')))
        node = "#t#s#p#s#i#5#7#9!'!'".encode()
        self.assertEqual((lib.count(node), hlib.count(node)), (2, 3))
        # the library menu kept its items through the device loop's
        # backtracking (as_menu.esp impure_items/2): example1-3
        self.assertEqual(library_items(psi.m), ['example1', 'example2', 'example3'])

    def test_special_reduce(self):
        # manual.j:247-251: special_reduce asks the number of levels
        # (`back to the level>`), which the manual does not name
        # (the stop kept pinned, the owner's decision 2026-12-01; replayed
        # on the tape the TSL drive recorded, whose first 194 exchanges
        # are those SPECIAL's recording had)
        sig, given, psi = D.run(SPECIAL)
        self.assertEqual((sig, given), (SPECIAL_STOP, 23))
        fr = windev.device(psi.m).frame
        self.assertEqual((windev.pbm_sha256(fr), fr.count()), SPECIAL_FRAME)
        with open(SPECIAL_PNG, 'rb') as f:
            self.assertEqual(windev.png_bytes(fr), f.read())

    def test_tsl(self):
        # manual.j:260-263 §4 (3): tsl, Yes, `** empty **`, append,
        # keyboard; MENDELS asks `tsl>` for a TSL formula the manual does
        # not name
        n = len(COMPILE)
        for k, (stop, frame) in enumerate(TSL_STEPS, 1):
            sig, given, psi = D.run(TSL[:n + k])
            self.assertEqual((sig, given), (stop, n + k), k)
            fr = windev.device(psi.m).frame
            self.assertEqual((windev.pbm_sha256(fr), fr.count()), frame, k)
        sig, given, psi = D.run(TSL)
        self.assertEqual((sig, given), (TSL_STOP, 25))
        fr = windev.device(psi.m).frame
        self.assertEqual((windev.pbm_sha256(fr), fr.count()), TSL_FRAME)
        with open(TSL_PNG, 'rb') as f:
            self.assertEqual(windev.png_bytes(fr), f.read())
        self.assertEqual(psi.unanswered, [])
        # the files are COMPILE's: the phase change writes nothing
        self.assertEqual(len(written(psi.m)), 8)
        # the tape's drive starts with this one (the doit step's)
        with open(D.TAPE) as f:
            tape = json.load(f)
        self.assertEqual([tuple(a) for a in tape['actions']][:len(TSL)], TSL)

    def test_doit(self):
        # manual.j:263-264 §4 (3): `domain([2])` at `tsl>`, a RETURN alone,
        # doit; the tableau runs on PIMOS and reduce asks `ok?`, which the
        # manual does not name
        n = len(TSL)
        for k, (stop, frame) in enumerate(DOIT_STEPS, 1):
            sig, given, psi = D.run(DOIT[:n + k])
            self.assertEqual((sig, given), (stop, n + k), k)
            fr = windev.device(psi.m).frame
            self.assertEqual((windev.pbm_sha256(fr), fr.count()), frame, k)
        sig, given, psi = D.run(DOIT)
        self.assertEqual((sig, given), (DOIT_STOP, len(DOIT)))
        chains = [[x for x in c if isinstance(x, str)] for c in mendels.waiting_chains(psi.m)]
        # c[3:8] until the F6 sixteenth milestone (2026-12-26, decision
        # F6-28): every waiting chain now starts with two frames where it had
        # one, the stand-in's kernel_dispatch/1 ('simpos##process') and the
        # combined suspend/2 ('simpos##process:suspend/2'), in place of the
        # Syn 'suspend/2 + dispatcher'; the chain below them is unchanged
        self.assertTrue(any(c[4:9] == DOIT_CHAIN for c in chains), chains)
        fr = windev.device(psi.m).frame
        self.assertEqual((windev.pbm_sha256(fr), fr.count()), DOIT_FRAME)
        with open(DOIT_PNG, 'rb') as f:
            self.assertEqual(windev.png_bytes(fr), f.read())
        self.assertEqual(psi.unanswered, [])
        got = {n.split('>')[-1]: t for n, _sz, t in written(psi.m)}
        self.assertEqual(len(got), 10)
        self.assertEqual(got['main_to_tab.tsl.1'], DOIT_WRITTEN['main_to_tab.tsl.1'])
        self.assertIn('fmnet.tsl.1', got)
        name, size, head = DOIT_TABLEAU
        b, t = pimos_files(psi.m)[name]
        self.assertEqual((len(b), t[:len(head)]), (size, head))
        # the tape's drive starts with this one (the ok step's)
        with open(D.TAPE) as f:
            tape = json.load(f)
        self.assertEqual([tuple(a) for a in tape['actions']][:len(DOIT)], DOIT)

    def test_ok(self):
        # manual.j:265 [6]: `ok.` at `ok?`; main_reduce's automaton has no
        # edge, PIMOS sends tableau_exit and tableau_graph/2 warns `WAR:
        # TSL graph data not exist`: no display menu, back to the tsl phase
        sig, given, psi = D.run(OK)
        self.assertEqual((sig, given), (OK_STOP, len(OK)))
        fr = windev.device(psi.m).frame
        self.assertEqual((windev.pbm_sha256(fr), fr.count()), OK_FRAME)
        with open(OK_PNG, 'rb') as f:
            self.assertEqual(windev.png_bytes(fr), f.read())
        self.assertEqual(psi.unanswered, [])
        got = {n.split('>')[-1]: t for n, _sz, t in written(psi.m)}
        # DOIT's ten, tab_to_main.std (main_reduce.es write_file/3) and
        # TEMP>$current.med (`[],[],[],[].`, OBSERVED; written in
        # tableau_graph/2's save_graph/5, tsl_interf.esp:229-235, INFERENCE)
        self.assertEqual(len(got), 12)
        self.assertEqual(got[OK_WRITTEN[0]], OK_WRITTEN[1])
        # the tape keeps this drive, and its end frame is this one (the
        # live run's, recorded from PROMPT.pkl)
        with open(D.TAPE) as f:
            tape = json.load(f)
        self.assertEqual([tuple(a) for a in tape['actions']], OK)
        self.assertEqual((tape['result']['screen']['sha256'], tape['result']['screen']['dots']),
                         OK_FRAME)

    def test_execute(self):
        # manual.j:279-285 §4 (5): example1 expanded again, the Top Menu's
        # execute, Yes; MENDELS writes the interface and link data and the
        # ESP device hands execute([example1]) to the KL1 side, which the
        # tape does not answer.  At the root: `ERR: Current is root`
        sig, given, psi = D.run(EXECUTE_ROOT)
        self.assertEqual((sig, given), (EXECUTE_ROOT_STOP, len(EXECUTE_ROOT)))
        fr = windev.device(psi.m).frame
        self.assertEqual((windev.pbm_sha256(fr), fr.count()), EXECUTE_ROOT_FRAME)
        with open(EXECUTE_ROOT_PNG, 'rb') as f:
            self.assertEqual(windev.png_bytes(fr), f.read())
        self.assertEqual(psi.unanswered, [])
        self.assertEqual(len(written(psi.m)), 8)
        n = len(COMPILE)
        for k, (stop, frame, png) in enumerate(EXECUTE_STEPS, 1):
            sig, given, psi = D.run(EXECUTE[:n + k])
            self.assertEqual((sig, given), (stop, n + k), k)
            fr = windev.device(psi.m).frame
            self.assertEqual((windev.pbm_sha256(fr), fr.count()), frame, k)
            if png:
                with open(png, 'rb') as f:
                    self.assertEqual(windev.png_bytes(fr), f.read(), k)
        sig, given, psi = D.run(EXECUTE)
        self.assertEqual((sig, given), (EXECUTE_STOP, len(EXECUTE)))
        fr = windev.device(psi.m).frame
        self.assertEqual((windev.pbm_sha256(fr), fr.count()), EXECUTE_FRAME)
        with open(EXECUTE_PNG, 'rb') as f:
            self.assertEqual(windev.png_bytes(fr), f.read())
        # the stop exchange: the ESP device's answer, nothing else unanswered
        self.assertEqual(psi.diverged, EXECUTE_DIVERGED)
        shown = [FB.show(r) for r in psi.unanswered]
        self.assertEqual([p[:3] for p in shown], [[50, 0, 1]])
        self.assertEqual(FB.fepm.unjis(shown[0][3]), EXECUTE_ANSWER)
        # the files: COMPILE's eight and the two the execute phase wrote
        got = {n.split('>')[-1]: t.replace('<000a>', '\n') for n, _sz, t in written(psi.m)}
        self.assertEqual(len(got), 10)
        self.assertEqual(got['interface.kl1.1'], EXECUTE_INTERFACE)
        self.assertEqual(got['fmnet.dat.1'], EXECUTE_FMNET)
        # held anchors for what the interface calls: example1's
        # check_method/3 and do_method/3 (the held example1.kl1, which the
        # register step wrote byte for byte) and fmparts's check_flag/2 and
        # blink_method/5 (the held fmparts.kl1's public list)
        import ifs_sweep
        arch = ifs_sweep.archive(mendels.ARCHIVE)
        held = lambda nm: arch['mendels/' + nm].decode('latin-1')
        self.assertIn('check_method / 3,\n        do_method / 3.', held('example1.kl1'))
        self.assertIn('blink_method/5,\n        check_flag/2.', held('fmparts.kl1'))
        self.assertEqual(EXECUTE_INTERFACE.count('example1: check_method(t'), 2)
        self.assertEqual(EXECUTE_INTERFACE.count('example1: do_method(t'), 2)
        self.assertNotEqual(EXECUTE_INTERFACE, held('interface.kl1'))
        # the runtime's reader asks for these five terms (fmnet.kl1:31-35)
        for t in ('external_type', 'external', 'method', 'place', 'priority'):
            self.assertIn('search_fplink_data(FPLinkDtL,%s(' % t, held('fmnet.kl1'))
            self.assertIn('\n%s(\n' % t, '\n' + EXECUTE_FMNET)

    def test_execute_live(self):
        # E2 (2026-12-03): PIMOS's answer to execute([example1]), live, on
        # the execute route's tape: with the OURS relink adapter the shell
        # window opens and execute_exit(...,normal) is answered (SIM's
        # comment); the EXECUTE drive stops there, both sides waiting
        sig, given, psi = D.run(EXECUTE, D.EXECUTE_TAPE)
        self.assertEqual((sig, given), (SIM_SHELL_STOP, len(EXECUTE)))
        fr = windev.device(psi.m).frame
        self.assertEqual((windev.pbm_sha256(fr), fr.count()), SIM_SHELL_FRAME)
        with open(SIM_SHELL_PNG, 'rb') as f:
            self.assertEqual(windev.png_bytes(fr), f.read())
        io = esp_device_io(D.EXECUTE_TAPE, 58)
        self.assertEqual(io[io.index(('<', 'execute([example1])')) + 1], ('>', EXECUTE_EXIT))
        with open(D.EXECUTE_TAPE) as f:
            tape = json.load(f)
        self.assertEqual((tape['route'], tape['budget']), ('execute', SIM_BUDGET))
        self.assertEqual([tuple(a) for a in tape['actions']], SIM)
        self.assertEqual(len(tape['exchanges']), SIM_EXCHANGES)
        r = tape['result']
        self.assertEqual((r['instructions'], r['stop']),
                         (SIM_INSTRUCTIONS, 'Budget: budget of %d instructions spent' % SIM_BUDGET))
        # PIMOS's console (fep.py's window): the adapter compiled into the
        # package after the load, then shell.com1:39's relink
        w = r['window']
        for line in ('Compile File : >sys>user>MENDEL>KL1>mdl_comp.kl1.1', 'Compile Succeeded : mdl_compiler',
                     '"mendel:: mdl_compiler" Updated', 'Relink Succeeded'):
            self.assertIn(line, w)
        self.assertLess(w.index('Load Succeeded'), w.index('Compile Succeeded : mdl_compiler'))
        self.assertLess(w.index('Compile Succeeded : mdl_compiler'), w.index('Relink Succeeded'))
        self.assertNotIn('Reduction failure', w)
        # the compiler's messages, from the PSI's tree (wt_message/1)
        msg = pimos_files(psi.m)['>sys>user>MENDELuser>TEMP>compiler.msg.1'][1].replace('<000a>', '\n')
        self.assertTrue(msg.startswith('Compile File : >sys>user>MENDELuser>TEMP>interface.kl1.1\n'), msg)
        self.assertIn('Compile Succeeded : interface', msg)
        # the window is the PSI's: PIMOS made it by 104 on the bridge
        made = [FB.show(bytes.fromhex(x)) for e in tape['exchanges'] for x in e['to_psi']]
        self.assertEqual(len([p for p in made if p[2] == 104]), 1)

    def test_simulation(self):
        # E4 (2026-12-03): `take "fmnet"` typed into the shell; fmnet:go
        # runs example1's net until PIMOS's budget (SIM's comment)
        sig, given, psi = D.run(SIM, D.EXECUTE_TAPE, blinks=len(SIM_BLINKS))
        self.assertEqual((sig, given), (SIM_STOP, len(SIM)))
        # the tape is followed to its end; the PSI's answer to the last
        # firing's io is the one packet no PIMOS answers (the budget)
        self.assertEqual(psi.diverged, SIM_EXCHANGES)
        (last,) = psi.unanswered
        p = FB.show(last)
        self.assertEqual((p[:3], FB.fepm.unjis(p[3])), ([168, 0, 1], 'quick'))
        fr = windev.device(psi.m).frame
        self.assertEqual((windev.pbm_sha256(fr), fr.count()), SIM_FRAME)
        with open(SIM_PNG, 'rb') as f:
            self.assertEqual(windev.png_bytes(fr), f.read())
        # the blink watch: one frame per firing, the first two kept
        self.assertEqual(len(psi.blinks), SIM_FIRES)
        for (h, n, png), (h2, n2, path) in zip(psi.blinks, SIM_BLINKS):
            self.assertEqual((h, n), (h2, n2))
            with open(path, 'rb') as f:
                self.assertEqual(png, f.read())
        # the run history: fmparts's device (168) gets $blink-start, then
        # one on(Name) per firing, t2 and t1 in turn (net_common.kl1's
        # places and methods; example1's t1 and t2 both s0 -> s0)
        with open(D.EXECUTE_TAPE) as f:
            tape = json.load(f)
        fm = [x[3] for x in mendels.strings_io(tape) if x[0] == '>' and x[1] == 168]
        self.assertEqual(fm[0], '$blink-start')
        names = ["on('t2(example1,0)')", "on('t1(example1,0)')"]
        self.assertEqual(fm[1:], [names[k % 2] for k in range(SIM_FIRES)])
        # what the take read: the task directory's fmnet (absent), then
        # fmnet.com, the OURS take file (mendels.TAKE_PATH); then fmnet:go's
        # fplink_data/7 the link data execute/4 wrote (fmnet.kl1:25-35)
        opened = [FB.fepm.unjis(p[6]) for e in tape['exchanges'] for x in e['to_psi']
                  for p in [FB.show(bytes.fromhex(x))] if p[2] == 201 and 'fmnet' in FB.fepm.unjis(p[6])]
        self.assertEqual(opened, ['>sys>user>MENDEL>KL1>fmnet', '>sys>user>MENDEL>KL1>fmnet.com',
                                  '>sys>user>MENDELuser>TEMP>fmnet.dat'])

    def test_port_steps(self):
        # the port step's prefixes (PORT's comment): each stop, frame and
        # screen; the EXTERN window's row after the data phase
        for acts, tape, stop, frame, png in PORT_STEPS:
            with self.subTest(n=len(acts)):
                sig, given, psi = D.run(acts, tape)
                self.assertEqual((sig, given), (stop, len(acts)))
                fr = windev.device(psi.m).frame
                self.assertEqual((windev.pbm_sha256(fr), fr.count()), frame)
                if png:
                    with open(png, 'rb') as f:
                        self.assertEqual(windev.png_bytes(fr), f.read())
                if acts is PORT_REGISTER:
                    files = pimos_files(psi.m)
                    got = [files['>sys>user>MENDELuser>PARTS>pnet.%s.1' % x][1].replace('<000a>', '\n')
                           for x in ('mdl', 'kl1')]
                    self.assertEqual(got, [PORT_MDL, PORT_KL1])
                    self.assertEqual(library_items(psi.m)[0], 'pnet')
                if acts is PORT_EXECUTE:
                    files = pimos_files(psi.m)
                    fm = files['>sys>user>MENDELuser>TEMP>fmnet.dat.1'][1].replace('<000a>', '\n')
                    self.assertEqual(fm, PORT_FMNET)
                    itf = files['>sys>user>MENDELuser>TEMP>interface.kl1.1'][1].replace('<000a>', '\n')
                    self.assertIn("        pnet: do_method(m1, [IP1], []),\n", itf)

    def test_port_live(self):
        # port.json, PIMOS live from PROMPT.pkl with PORT (PORT's comment):
        # the run ends by itself, under a budget it does not reach
        with open(D.PORT_TAPE) as f:
            tape = json.load(f)
        self.assertEqual(tape['route'], 'execute')
        self.assertEqual(tape['budget'], 100000000)
        self.assertEqual([tuple(a) for a in tape['actions']], PORT)
        self.assertEqual(len(tape['exchanges']), PORT_EXCHANGES)
        r = tape['result']
        self.assertEqual((r['instructions'], r['stop']), (PORT_INSTRUCTIONS, PORT_LIVE_STOP))
        dv = PORT_DEVICES
        esp = [(x[0], x[3]) for x in mendels.strings_io(tape) if x[0] in '<>' and x[1] == dv['esp']]
        for a, b in (('compile1(pnet,[example1,example2,example3])',
                      'compiled1(pnet,[pnet,example1,example2,example3],normal)'),
                     ('execute([pnet])', 'execute_exit([pnet],normal)')):
            self.assertEqual(esp[esp.index(('<', a)) + 1], ('>', b))
        # the run history (fmparts's device): one firing, then the end
        fm = [x[3] for x in mendels.strings_io(tape) if x[0] == '>' and x[1] == dv['fmparts']]
        self.assertEqual(fm, ['$blink-start', "on('m1(pnet,0)')", '$blink-end'])
        # the windows' packets, in order: (exchange, direction, device,
        # code or answer text)
        seq = []
        for i, e in enumerate(tape['exchanges']):
            for k in ('from_psi', 'to_psi'):       # the PSI's first (each answers an earlier request)
                for x in e[k]:
                    p = FB.show(bytes.fromhex(x))
                    if p[0] in (dv['shell'], dv['port']):
                        txt = FB.fepm.unjis(p[3]) if k == 'from_psi' and len(p) > 3 else None
                        seq.append((i, k[0], p[0], p[2] if k == 'to_psi' else txt))
        port = [x for x in seq if x[2] == dv['port']]
        self.assertEqual(port[0][3], 104)                        # made by PIMOS on the bridge
        self.assertIn((port[1][0] + 1, 't', dv['port'], 130), port)   # its title next
        typed = [x for x in port if x[1] == 'f' and x[3]]
        self.assertEqual([x[3] for x in typed], ['a.', 'eos.'])
        # after eos.: $blink-end, then the port window closed (60)
        eos_at = typed[1][0]
        self.assertIn((eos_at + 1, 't', dv['port'], 60), port)
        # the shell: its prompt again after the net ended, then `exit`,
        # then abort and close (70, 60) and no prompt after
        shell = [x for x in seq if x[2] == dv['shell'] and x[0] > eos_at]
        ex = [x for x in shell if x[1] == 'f' and x[3] == 'exit']
        self.assertEqual(len(ex), 1)
        self.assertIn(111, [x[3] for x in shell if x[0] < ex[0][0] and x[1] == 't'])   # `Shell>> `
        after = [x[3] for x in shell if x[0] >= ex[0][0] and x[1] == 't']
        self.assertEqual(after, [70, 60])
        made = [FB.show(bytes.fromhex(x)) for e in tape['exchanges'] for x in e['to_psi']]
        self.assertEqual(len([p for p in made if p[2] == 104]), 2)   # the shell and the port

    def test_port_replay(self):
        # the whole drive on port.json: the tape followed to its end,
        # the end frame, the firing's blink frame
        sig, given, psi = D.run(PORT, D.PORT_TAPE, blinks=1)
        self.assertEqual((sig, given), (PORT_STOP, len(PORT)))
        self.assertIsNone(psi.diverged)
        self.assertEqual(psi.unanswered, [])
        fr = windev.device(psi.m).frame
        self.assertEqual((windev.pbm_sha256(fr), fr.count()), PORT_FRAME)
        with open(PORT_PNG, 'rb') as f:
            self.assertEqual(windev.png_bytes(fr), f.read())
        ((h, n, png),) = psi.blinks
        self.assertEqual((h, n), PORT_FIRE[:2])
        with open(PORT_FIRE[2], 'rb') as f:
            self.assertEqual(png, f.read())

    def test_edges_steps(self):
        # the TSL-edges step (EDGES's comment), replayed on tsl.json: the
        # display menu after `ok.`, the automaton drawn after graph, the
        # net back after exit; each stop, frame and screen; what doit,
        # the tableau and main_reduce wrote
        for acts, stop, frame, png in EDGES_STEPS:
            with self.subTest(n=len(acts)):
                sig, given, psi = D.run(acts, D.EDGES_TAPE)
                self.assertEqual((sig, given), (stop, len(acts)))
                self.assertIsNone(psi.diverged)
                self.assertEqual(psi.unanswered, [])
                fr = windev.device(psi.m).frame
                self.assertEqual((windev.pbm_sha256(fr), fr.count()), frame)
                with open(png, 'rb') as f:
                    self.assertEqual(windev.png_bytes(fr), f.read())
        got = {n.split('>')[-1]: t for n, _sz, t in written(psi.m)}
        self.assertEqual(len(got), 12)
        for k, v in EDGES_WRITTEN.items():
            self.assertEqual(got[k], v, k)
        name, size, text = EDGES_TABLEAU
        b, t = pimos_files(psi.m)[name]
        self.assertEqual((len(b), t), (size, text))

    def test_edges_live(self):
        # tsl.json, PIMOS live from PROMPT.pkl with EDGES: doc.json's
        # exchanges to the domain line (215 OBSERVED), the tableau asked
        # and answered, main_reduce's `ok`, then tableau_exit to the main
        # ESP device, whose io MENDELS has not answered at the stop (the
        # Top Menu waits inside it)
        with open(D.EDGES_TAPE) as f:
            tape = json.load(f)
        with open(D.TAPE) as f:
            doc = json.load(f)
        self.assertEqual(tape['route'], 'doc')
        self.assertEqual([tuple(a) for a in tape['actions']], EDGES)
        self.assertEqual(len(tape['exchanges']), EDGES_EXCHANGES)
        self.assertEqual(tape['exchanges'][:215], doc['exchanges'][:215])
        self.assertNotEqual(tape['exchanges'][215], doc['exchanges'][215])
        r = tape['result']
        self.assertEqual((r['instructions'], r['stop']), (EDGES_INSTRUCTIONS, EDGES_LIVE_STOP))
        # The tape's screen is the one recorded live on 2026-12-04, before
        # DISC's owner decision (b) (2026-12-09: a scrolling menu's inside
        # size in characters) wrapped the TSL string; EDGES_STEPS[-1] has
        # the replayed frame since.  The replay on this tape still gives
        # every exchange and diverges nowhere (test_edges_steps), so only
        # the PSI's screen moved; the tape is re-recorded when PROMPT.pkl
        # is re-made (at F4; none was on disk on 2026-12-09)
        self.assertEqual((r['screen']['sha256'], r['screen']['dots']), EDGES_LIVE_SCREEN)
        io = mendels.strings_io(tape)
        self.assertEqual(io[-5:], [('create', 143, 'mendel##main_reduce'), ('>', 143, 0, 'nothing'),
                                   ('>', 50, 0, 'tableau_exit'), ('close', 143), ('<', 143, 1, 'ok')])
        self.assertIn(('<', 50, 1, 'tableau'), io)
        # no answer to tableau_exit on the main ESP device
        self.assertFalse([x for x in io[io.index(('>', 50, 0, 'tableau_exit')):] if x[0] == '<' and x[1] == 50])

    def test_save_steps(self):
        # TSL [7] mdl and [8] save (SAVE's comment), replayed on
        # tsl_save.json: each prefix's stop and frame, the screens, and
        # what mdl and save wrote
        for acts, stop, frame, png in SAVE_STEPS:
            with self.subTest(n=len(acts)):
                sig, given, psi = D.run(acts, D.SAVE_TAPE)
                self.assertEqual((sig, given), (stop, len(acts)))
                self.assertIsNone(psi.diverged)
                self.assertEqual(psi.unanswered, [])
                fr = windev.device(psi.m).frame
                self.assertEqual((windev.pbm_sha256(fr), fr.count()), frame)
                if png:
                    with open(png, 'rb') as f:
                        self.assertEqual(windev.png_bytes(fr), f.read())
        got = {n.split('>')[-1]: (sz, t) for n, sz, t in written(psi.m)}
        for k, v in SAVE_WRITTEN.items():
            self.assertEqual(got[k], v, k)
        self.assertEqual([n for n in got if n.startswith('pnet.')], ['pnet.tsl.1'])

    def test_save_live(self):
        # tsl_save.json, PIMOS live from PROMPT.pkl with SAVE: tsl.json's
        # 253 exchanges, then only empty ones; PIMOS ran no further
        with open(D.SAVE_TAPE) as f:
            tape = json.load(f)
        with open(D.EDGES_TAPE) as f:
            tsl = json.load(f)
        self.assertEqual(tape['route'], 'doc')
        self.assertEqual([tuple(a) for a in tape['actions']], SAVE)
        self.assertEqual(len(tape['exchanges']), SAVE_EXCHANGES)
        self.assertEqual(tape['exchanges'][:EDGES_EXCHANGES], tsl['exchanges'])
        self.assertEqual(tape['exchanges'][EDGES_EXCHANGES:],
                         [{'from_psi': [], 'to_psi': []}] * (SAVE_EXCHANGES - EDGES_EXCHANGES))
        r = tape['result']
        self.assertEqual((r['instructions'], r['stop']), (EDGES_INSTRUCTIONS, EDGES_LIVE_STOP))
        self.assertEqual((r['screen']['sha256'], r['screen']['dots']), SAVE_LIVE_SCREEN)

    def frame_is(self, psi, frame, png):
        fr = windev.device(psi.m).frame
        self.assertEqual((windev.pbm_sha256(fr), fr.count()), frame)
        if png:
            with open(png, 'rb') as f:
                self.assertEqual(windev.png_bytes(fr), f.read())

    def test_formulas_printed(self):
        # FORMULAS's comment: the TSL panes against the printed screen
        sig, given, psi = D.run(FORMULAS)
        self.assertEqual((sig, given), (FORMULAS_STOP, len(FORMULAS)))
        self.frame_is(psi, FORMULAS_FRAME, FORMULAS_PNG)
        # turn_down.esp add_item2/7: the first row shows W characters, the
        # next ones 4 blanks and W - 4; the pane shows no more (as_menu.esp
        # text_right/4), so no character shows twice
        cols = {'domain': 20 - 2, 'spc': 39 - 2}
        want = {'domain': [PRINTED_DOMAIN], 'spc': PRINTED_FORMULAS}
        for pane, texts in want.items():
            rows, w = pane_rows(psi.m, pane + '_window'), cols[pane]
            exp = []
            for t in texts:
                exp.append(t[:w])
                t = t[w:]
                while t:
                    exp.append('    ' + t[:w - 4])
                    t = t[w - 4:]
            shown = [jis_chars(r)[:w].rstrip() for r in rows]
            self.assertEqual(shown, [x.rstrip() for x in exp], pane)

    def test_special_reduce_level(self):
        # LEVEL's comment: back at the level above, example1 one object
        sig, given, psi = D.run(LEVEL)
        self.assertEqual((sig, given), (LEVEL_STOP, len(LEVEL)))
        self.frame_is(psi, LEVEL_FRAME, None)

    def test_method_editor(self):
        # DETAIL's comment: the text typed is in the pane, and check writes
        # it into the object's program
        for acts, stop, frame, png in DETAIL_AT:
            with self.subTest(n=len(acts)):
                sig, given, psi = D.run(acts)
                self.assertEqual((sig, given), (stop, len(acts)))
                self.frame_is(psi, frame, png)
                got = {n.split('>')[-1]: t for n, _sz, t in written(psi.m)}
                self.assertIn(DETAIL_BODY, got['$current.mdl.1'].replace('<000a>', '\n'))

    def test_constrain_steps(self):
        # CONSTRAIN's comment: the automaton drawn, then the program made
        for acts, stop, frame, png in CONSTRAIN_STEPS:
            with self.subTest(n=len(acts)):
                sig, given, psi = D.run(acts, D.CONSTRAIN_TAPE)
                self.assertEqual((sig, given), (stop, len(acts)))
                self.frame_is(psi, frame, png)
        got = {n.split('>')[-1]: t.replace('<000a>', '\n') for n, _sz, t in written(psi.m)}
        for name, text in CONSTRAIN_EDGES:
            self.assertEqual(got[name], text)
        for text in CONSTRAIN_MDL:
            self.assertIn(text, got['$current.mdl.1'])

    def test_constrain_run(self):
        # the whole drive replayed: every firing obeys the formula, by the
        # arbiter's own transitions
        sig, given, psi = D.run(CONSTRAIN, D.CONSTRAIN_TAPE, blinks=2)
        self.assertEqual((sig, given), (CONSTRAIN_STOP, len(CONSTRAIN)))
        self.frame_is(psi, CONSTRAIN_FRAME, CONSTRAIN_PNG)
        # as test_simulation: only the last firing's answer has no reply
        self.assertEqual(psi.diverged, CONSTRAIN_EXCHANGES)
        self.assertEqual(len(psi.blinks), CONSTRAIN_FIRES)
        h, n, png = psi.blinks[1]
        self.assertEqual((h, n), CONSTRAIN_BLINK[:2])
        with open(CONSTRAIN_BLINK[2], 'rb') as f:
            self.assertEqual(png, f.read())
        with open(D.CONSTRAIN_TAPE) as f:
            tape = json.load(f)
        self.assertEqual((tape['route'], tape['budget'], [tuple(a) for a in tape['actions']]),
                         ('execute', CONSTRAIN_BUDGET, CONSTRAIN))
        self.assertEqual(len(tape['exchanges']), CONSTRAIN_EXCHANGES)
        ran = fires(tape)
        self.assertEqual(len(ran), CONSTRAIN_FIRES)
        self.assertEqual(set(ran), {'t1', '$t2_1', '$t2_2'})
        for x, y in zip(ran, ran[1:]):
            self.assertEqual(y == '$t2_2', x == 't1', (x, y))

    def test_list_format(self):
        # LIST's comment
        sig, given, psi = D.run(LIST, D.LIST_TAPE)
        self.assertEqual((sig, given), (LIST_STOP, len(LIST)))
        self.assertIsNone(psi.diverged)
        self.assertEqual(psi.unanswered, [])
        self.frame_is(psi, LIST_FRAME, LIST_PNG)
        files = pimos_files(psi.m)
        fm = files['>sys>user>MENDELuser>TEMP>fmnet.dat.1'][1].replace('<000a>', '\n')
        self.assertTrue(fm.startswith('external_type(\n        [list([a,b])],\n'), fm)
        with open(D.LIST_TAPE) as f:
            tape = json.load(f)
        self.assertEqual([tuple(a) for a in tape['actions']], LIST)
        self.assertEqual((len(tape['exchanges']), tape['result']['instructions']),
                         (LIST_EXCHANGES, LIST_INSTRUCTIONS))
        self.assertEqual(fires(tape), ['m1', 'm1'])
        blink = [x[3] for x in mendels.strings_io(tape) if x[0] == '>' and len(x) > 3
                 and x[3] and x[3].startswith('$blink')]
        self.assertEqual(blink, ['$blink-start', '$blink-end'])
        made = [FB.show(bytes.fromhex(x)) for e in tape['exchanges'] for x in e['to_psi']]
        self.assertEqual(len([p for p in made if p[2] == 104]), 1)      # the shell, no port window

    def test_execute_route(self):
        # the execute route's setup (mendels.row_for), apart from the doc
        # route, which keeps doc.json's lines and files
        doc, ex = mendels.row_for('doc'), mendels.row_for('execute')
        self.assertEqual(doc['typed'], mendels.LINES_DOC)
        self.assertNotIn('extra', doc)
        self.assertEqual(mendels.bridged_codes(doc), mendels.BRIDGED)
        self.assertEqual(mendels.bridged_codes(ex), mendels.BRIDGED + (104,))
        i = ex['typed'].index('load(">sys>user>MENDEL>mendel.exe") .')
        self.assertEqual(ex['typed'][:i + 1] + ex['typed'][i + 2:], mendels.LINES_DOC)
        self.assertEqual(ex['typed'][i + 1], 'compile(["mdl_comp.kl1"]) .')
        files = dict(mendels.row_files(ex))
        self.assertEqual(files['>sys>user>MENDEL>KL1>shell.com'], [])      # the held shell.com2: empty
        self.assertNotIn('>sys>user>MENDEL>KL1>shell.com', dict(mendels.row_files(doc)))
        # the adapter: the held mdl_comp.kl1 with relink/4's one hunk
        # replaced and relink_result/2 appended, nothing else
        import ifs_sweep as X
        held = X.archive(mendels.ARCHIVE)['mendels/mdl_comp.kl1']
        ours = mendels.adapter_source()
        self.assertEqual(ours, held.replace(mendels.RELINK_HELD, mendels.RELINK_OURS) + mendels.RELINK_RESULT)
        self.assertIn(b'relink:do(RLinkL,STDO,STDM,Result0),\n        relink_result(Result0,Result),', ours)
        for head in (b'relink_result(normal(_),Result)', b'relink_result(normal,Result)',
                     b'relink_result(abnormal,Result)'):
            self.assertEqual(ours.count(head), 1)
        self.assertIn(b'OURS adapter', ours)
        self.assertIn(b'fmnet .', mendels.TAKE_TEXT)

    def test_census30_gaps(self):
        for name, (acts, stop, given) in sorted(CENSUS30.items()):
            self.assertEqual(D.run(acts)[:2], (stop, given), name)

    def test_method_editor_title_kanji_16(self):
        # (2026-12-09) the method editor's title strip, 16 dots inside, in
        # kanji_16's 16-dot cells: its items are drawn (as_menu.esp
        # drawn_items/10 cuts the row's 2 spare dots), `slots` at x 708,
        # read back from the frame's dots against kanji_16's glyphs
        import kanji_font
        import windev
        _sig, _given, psi = D.run(CENSUS30['slots_command'][0][:3])
        rows = windev.device(psi.m).frame.rows
        self.assertEqual(kanji_font.read_text(rows, 708, 22, 5), 'ｓｌｏｔｓ')
        self.assertEqual(kanji_font.read_text(rows, 20, 22, 6), 'ＭＥＴＨＯＤ')

    def test_key_tree_save(self):
        # the census-30 seed 40 step (2026-12-01): the save the Top Menu
        # bind makes writes tree.key and tree.obj byte for byte as the
        # held mendels/tree.key and tree.obj (KNOWN-PLAINTEXT: `(root,N0)`
        # the variable get_variable/5 named, written by putt/4)
        _sig, _given, psi = D.run(CENSUS30['search_backwards'][0])
        import ifs_sweep as X
        fs = X.archive(mendels.ARCHIVE)
        got = {n.split('>')[-1]: t.replace('<000a>', '\n') for n, _sz, t in written(psi.m)}
        self.assertEqual(sorted(got), ['tree.key.1', 'tree.obj.1'])
        for n, t in got.items():
            self.assertEqual(t, fs['mendels/' + n[:-2]].decode('latin-1'), n)

    def test_library_fixed_only(self):
        # `library` clicks are fixed sequences only: generated() never
        # makes one, so the seeds' drives stay those of 2026-11-28
        # (and `tsl` clicks, 2026-12-02)
        self.assertNotIn('library', {a[0] for a in D.generated(1, 400)})
        self.assertNotIn('tsl', {a[0] for a in D.generated(1, 400)})
        self.assertNotIn('tsltitle', {a[0] for a in D.generated(1, 400)})
        self.assertEqual(D.events(('tsltitle', 'doit'), None)[0], [['mouse', 'l', 235, 520]])
        self.assertEqual(D.events(('library', 2), None)[0], [['mouse', 'l', 60, 325]])
        self.assertEqual(D.events(('tsl', 0), None)[0], [['mouse', 'l', 60, 539]])

    def test_seeds(self):
        for seed, pin in sorted(SEEDS.items()):
            sig, given, _psi = D.run(D.generated(seed, 8))
            self.assertEqual((sig, given), pin, seed)

    def test_generated(self):
        a = D.generated(7, 8)
        self.assertEqual(a, D.generated(7, 8))
        self.assertNotEqual(a, D.generated(8, 8))
        for act in D.generated(1, 200):
            k = act[0]
            self.assertIn(k, ('top', 'bind', 'popup', 'type', 'graphic'))
            if k == 'top':
                self.assertIn(act[1], D.TOP_ITEMS)
            elif k == 'bind':
                self.assertIn(act[1], D.BIND_ITEMS)
            elif k == 'popup':
                self.assertTrue(0 <= act[1] < D.POPUP_ROWS)
            elif k == 'type':
                self.assertIn(act[1], D.NAMES)
            else:
                x0, y0, x1, y1 = D.GRAPHIC
                self.assertTrue(x0 <= act[1] < x1 and y0 <= act[2] < y1)

    def test_shrink(self):
        # (GARNET's until 2026-11-30; its stop is now bind's read, which
        # its first two actions reach too)
        acts = [('bind', 'create')] + EXTERN
        self.assertEqual(D.shrink(acts), EXTERN)


class StandIns(unittest.TestCase):
    def test_retrieve_item(self):
        psi = mendels.PsiSide()
        m = psi.m
        m.reset()

        def s(text):
            x = K.Str('')
            x.text = text
            return x

        def item(label, value):
            return K.Vec([s(label), K.Atom('common'), value, K.Var()])

        items = K.Cons(item('Yes', K.Atom('yes')), K.Cons(item('pi!', s('pi!')), K.NIL))
        opts = K.Cons(K.Vec([K.Atom('items_list'), items]), K.NIL)
        (r,) = K.call_class_method(m, 'simpos##essential_scrolling_menu_with_superior_input_buffer',
                                   'create', [opts, K.Var()])
        menu = K.deref(r[1])

        def retrieve(key):
            regs = [key, K.Var(), menu]
            return [K.deref(K.deref(regs[1]).args[0]).text
                    for _ in m.solve_send(menu, 'retrieve_item', regs)]
        self.assertEqual(retrieve(K.Atom('yes')), ['Yes'])
        self.assertEqual(retrieve(s('pi!')), ['pi!'])       # a new string
        self.assertEqual(retrieve(K.Atom('no')), [])
        self.assertEqual(retrieve(s('pj!')), [])

    def test_gett_pool(self):
        # standard_io_buffer gett/2 reads with the buffer's operator pool
        # once one was asked for (the owner's decision, 2026-12-01, "Yes to
        # both"; HELD-SOURCE extern.esp:99-102 adds `!`, `?` xf 200 and `$`
        # xfx 200): `in!` reads as !(in), `out?` as ?(out), a plain name
        # as before; a buffer whose pool was never asked for still fails
        # on `in!`
        psi = mendels.PsiSide()
        m = psi.m
        m.reset()

        def buffer():
            (r,) = K.call_class_method(m, 'simpos##standard_io_buffer', 'create', [K.Var()])
            return K.deref(r[0])

        def send(b, sel, *args):
            regs = list(args) + [b]
            return [list(regs) for _ in m.solve_send(b, sel, regs)]

        def s(text):
            x = K.Str('')
            x.text = text
            return x
        b = buffer()
        ((pool, _b),) = send(b, 'get_parsing_operator', K.Var())
        pool = K.deref(pool)
        for op, typ in (('!', 'xf'), ('?', 'xf'), ('$', 'xfx')):
            self.assertEqual(len(send(pool, 'add_operator', K.Atom(op), K.Atom(typ), 200)), 1)

        def read(b, text):
            send(b, 'reset')
            send(b, 'putl', s(text))
            got = send(b, 'gett', K.Var())
            return repr(K.deref(got[0][0])) if got else None
        self.assertEqual(read(b, 'in!'), '{!,in}')
        self.assertEqual(read(b, 'out?'), '{?,out}')
        self.assertEqual(read(b, 'p1'), 'p1')
        self.assertEqual(read(buffer(), 'in!'), None)

    def test_menu_delete_item(self):
        # MENDELS's census-30 gaps (2026-12-01): delete_item/2 removes by
        # label when given a string (TM-125 p15), by item id otherwise
        # (INFERENCE, USAGE extern.esp:167, med_comm.esp:401-403); none
        # matching, it succeeds and keeps the menu.  The temporary_menu
        # also answers retrieve_all_items/2 and retrieve_item/3
        psi = mendels.PsiSide()
        m = psi.m
        m.reset()

        def s(text):
            x = K.Str('')
            x.text = text
            return x

        def item(label, value):
            return K.Vec([s(label), K.Atom('common'), value, K.Var()])

        for cid in ('simpos##essential_scrolling_menu_with_superior_input_buffer',
                    'simpos##temporary_menu'):
            items = K.Cons(item('** empty **', K.Atom('empty')),
                           K.Cons(item('pi!', s('pi!')), K.Cons(item('Yes', K.Atom('yes')), K.NIL)))
            opts = K.Cons(K.Vec([K.Atom('items_list'), items]), K.NIL)
            (r,) = K.call_class_method(m, cid, 'create', [opts, K.Var()])
            menu = K.deref(r[1])

            def send(sel, *args):
                regs = list(args) + [menu]
                return [list(regs) for _ in m.solve_send(menu, sel, regs)]

            def labels():
                (got,) = send('retrieve_all_items', K.Var())
                out, t = [], K.deref(got[0])
                while isinstance(t, K.Cons):
                    out.append(K.deref(K.deref(t.args[0]).args[0]).text)
                    t = K.deref(t.args[1])
                return out
            self.assertEqual(len(send('retrieve_item', K.Atom('empty'), K.Var())), 1, cid)
            self.assertEqual(len(send('delete_item', K.Atom('empty'))), 1, cid)
            self.assertEqual(labels(), ['pi!', 'Yes'], cid)
            self.assertEqual(send('retrieve_item', K.Atom('empty'), K.Var()), [], cid)
            self.assertEqual(len(send('delete_item', K.Atom('empty'))), 1, cid)   # none: kept
            self.assertEqual(len(send('delete_item', s('Yes'))), 1, cid)          # by label
            self.assertEqual(labels(), ['pi!'], cid)
            self.assertEqual(len(send('delete_item', K.Atom('pi!'))), 1, cid)     # an atom: no id is it
            self.assertEqual(labels(), ['pi!'], cid)

    def test_menu_status_and_top(self):
        # 2026-12-27 (as_menu.esp): an item added with four elements comes
        # back with five, its status (HELD-SOURCE MENDELS med_show.esp
        # :286-345, EUODHILOS ruled2.esp:561-588); the status set shows in
        # it (MENDELS graph_sel.esp:1757); change_top_item/2 takes an id
        # and fails on one no item has
        psi = mendels.PsiSide()
        m = psi.m
        m.reset()

        def item(name, *status):
            t = K.Str('')
            t.text = name
            return K.Vec([t, K.Atom('common'), K.Atom(name), K.Var()] + list(status))
        items = K.Cons(item('a'), K.Cons(item('b', K.Atom('on')), K.Cons(item('c', K.Atom('off')), K.NIL)))
        opts = K.Cons(K.Vec([K.Atom('items_list'), items]), K.NIL)
        (r,) = K.call_class_method(m, 'simpos##essential_scrolling_menu_with_superior_input_buffer',
                                   'create', [opts, K.Var()])
        menu = K.deref(r[1])

        def send(sel, *args):
            regs = list(args) + [menu]
            return [list(regs) for _ in m.solve_send(menu, sel, regs)]

        def status():
            (got,) = send('retrieve_all_items', K.Var())
            out, t = [], K.deref(got[0])
            while isinstance(t, K.Cons):
                e = K.deref(t.args[0]).args
                out.append((len(e), K.deref(e[2]).name, K.deref(e[4]).name))
                t = K.deref(t.args[1])
            return out
        self.assertEqual(status(), [(5, 'a', 'off'), (5, 'b', 'on'), (5, 'c', 'off')])
        send('set_item_status', K.Atom('a'), K.Atom('on'))
        send('set_item_status', K.Atom('b'), K.Atom('off'))
        self.assertEqual(status(), [(5, 'a', 'on'), (5, 'b', 'off'), (5, 'c', 'off')])
        self.assertEqual(len(send('change_top_item', K.Atom('c'))), 1)
        self.assertEqual(int(K.deref(m.get_slot(menu, 'menu_top'))), 2)
        self.assertEqual(send('change_top_item', K.Atom('nosuch')), [])
        send('clear_items')
        self.assertEqual(int(K.deref(m.get_slot(menu, 'menu_top'))), 0)

    def test_tsl_operators(self):
        # 2026-12-27: a two-byte operator is a token of its own (a name
        # stops at it), and is written as printed (PRINTED_FORMULAS); the
        # same cell with no such operator in the pool stays a letter
        import esp_reader
        import simpos_files
        pool = [(espc.jis_text(o), t, p) for o, t, p in (
            ('□', 'fy', 50), ('○', 'fy', 50), ('¬', 'fy', 50), ('∪', 'xfy', 70), ('⇒', 'xfy', 150))]
        for f in PRINTED_FORMULAS:
            typed = ''.join(c if c.isascii() else espc.jis_text(c) for c in f.replace(' ', ''))
            (t,) = esp_reader.read_terms(K, typed + ' .', pool=pool)
            ops = esp_reader.op_table(pool)
            self.assertEqual(jis_chars(simpos_files.unparse(K, t, ops=ops)), f)
        self.assertEqual(esp_reader.tokens_ops('a<2240>b'), [('atom', 'a<2240>b')])
        self.assertEqual(esp_reader.tokens_ops('a<2240>b', ops={'<2240>': {}}),
                         [('atom', 'a'), ('atom', '<2240>'), ('atom', 'b')])

    def test_text_buffer_accessor(self):
        # MENDELS's EXPAND drive (2026-12-01): standard_input_text_buffer_
        # accessor (standin/, INFERENCE, USAGE MENDELS med_pmacs.esp:
        # 222-300, euod def.esp:851-880, papyrus my_reader.esp.1:21-37)
        # reads its buffer from the start, a line per getl/2 without its
        # code 10 (16-bit), the last line the rest of the text, then getl/2
        # fails; end_of_input/1 true once every code is read; the buffer's
        # point not moved
        psi = mendels.PsiSide()
        m = psi.m
        m.reset()

        def s(text):
            x = K.Str('')
            x.text = text
            return x

        def lines(text):
            (r,) = K.call_class_method(m, 'simpos##editor_text_buffer', 'new_buffer',
                                       [s(''), K.Var()])
            b = K.deref(r[1])
            if text:
                self.assertEqual(len(list(m.solve_send(b, 'insert_string', [s(text), b]))), 1)
            point = m.get_slot(b, 'point')
            (r,) = K.call_class_method(m, 'simpos##standard_input_text_buffer_accessor',
                                       'create', [b, K.Var()])
            acc = K.deref(r[1])
            out = []
            while True:
                regs = [K.Var(), acc]
                if not list(m.solve_send(acc, 'getl', regs)):
                    break
                line = K.deref(regs[0])
                ends = len(list(m.solve_send(acc, 'end_of_input', [acc])))
                out.append((line.text, line.type, ends))
                self.assertLess(len(out), 10)
            self.assertEqual(len(list(m.solve_send(acc, 'end_of_input', [acc]))), 1)
            self.assertEqual(len(list(m.solve_send(acc, 'close_input', [acc]))), 1)
            self.assertEqual(m.get_slot(b, 'point'), point)
            self.assertEqual({w for _t, w, _e in out} | {16}, {16})
            return [(t, e) for t, _w, e in out]

        lf = '<000a>'           # code 10, the line end (key#lf)
        self.assertEqual(lines(''), [])
        self.assertEqual(lines('ab' + lf + 'cd'), [('ab', 0), ('cd', 1)])
        self.assertEqual(lines('ab' + lf + 'cd' + lf), [('ab', 0), ('cd', 1)])
        self.assertEqual(lines(lf + lf + 'x'), [('', 0), ('', 0), ('x', 1)])

    def test_symbolizer_get_variable(self):
        # the census-30 seed 40 step (2026-12-01): get_variable/5 gives the
        # variable a name already has in the table, else a new entry
        # {Name, Var} (INFERENCE, USAGE MENDELS key_tree.esp:884-893, cal-esp
        # dmenu.esp:992-994 and :806-809); a name taken by another value
        # fails (dmenu.esp do_input/6's warning bell)
        psi = mendels.PsiSide()
        m = psi.m
        m.reset()

        def s(text):
            x = K.Str('')
            x.text = text
            return x

        def get(var, name, table):
            out = K.Var()
            r = list(K.call_class_method(m, 'simpos##symbolizer', 'get_variable',
                                         [var, s(name), table, out]))
            return (K.deref(r[0][3]), K.deref(r[0][0])) if r else None

        t1, a = get(K.Var(), 'N0', K.NIL)
        self.assertIsInstance(a, K.Var)
        t2, b = get(K.Var(), 'N1', t1)
        t3, a2 = get(K.Var(), 'N0', t2)
        self.assertEqual(repr(a2), repr(a))        # the same variable
        self.assertEqual(repr(t3), repr(t2))       # the table unchanged
        self.assertNotEqual(repr(b), repr(a))
        n, t = 0, t3
        while isinstance(t, K.Cons):
            n, t = n + 1, K.deref(t.args[1])
        self.assertEqual(n, 2)
        # a name bound to a value: that value, or failure for another
        t4, _c = get(1, 'X', K.NIL)
        self.assertEqual(get(1, 'X', t4)[1], 1)
        self.assertIsNone(get(2, 'X', t4))

    def test_window_activity_and_offsets(self):
        # MENDELS's census-30 gaps (2026-12-01): get_activity/2 is 0 before
        # activate/1 and after deactivate/1, 1 between (INFERENCE, USAGE
        # MENDELS and knov cg.esp:158); get_offsets/3 the inside's inset
        # (border + margin, border + label + margin) and get_margins/5 the
        # margin (INFERENCE, USAGE kwic inEditor1.esp:54-56, MENDELS
        # draw_style.esp:470-476)
        psi = mendels.PsiSide()
        m = psi.m
        m.reset()
        (r,) = K.call_class_method(m, 'simpos##essential_window_with_superior_input_buffer',
                                   'create', [K.NIL, K.Var()])
        w = K.deref(r[1])

        def send(sel, *args):
            regs = list(args) + [w]
            return [[K.deref(x) for x in regs] for _ in m.solve_send(w, sel, regs)]
        self.assertEqual(send('get_activity', K.Var())[0][0], 0)
        send('activate')
        self.assertEqual(send('get_activity', K.Var())[0][0], 1)
        send('deactivate')
        self.assertEqual(send('get_activity', K.Var())[0][0], 0)
        (bw,) = send('get_border_width', K.Var())
        (lh,) = send('get_label_height', K.Var())
        ((ox, oy, _w),) = send('get_offsets', K.Var(), K.Var())
        ((lm, rm, hm, tm, _w),) = send('get_margins', K.Var(), K.Var(), K.Var(), K.Var())
        self.assertEqual((bw[0], lh[0] > 0, lm, rm, hm, tm), (2, True, 1, 1, 1, 1))
        self.assertEqual((ox, oy), (bw[0] + lm, bw[0] + lh[0] + hm))
        ((iw, ih, _w),) = send('get_inside_size', K.Var(), K.Var())
        ((ww, wh, _w),) = send('get_size', K.Var(), K.Var())
        self.assertEqual((ww - iw, wh - ih), (2 * ox, ox + oy))   # kwic's sizing
        # get_mouse_position/3 in inside units (window.md §2, IPSJ 36239
        # p5), get_mouse_marker/2 1 until reset_mouse_marker/2 (USAGE
        # MENDELS garnet_win.esp:745, :829-843)
        send('activate')
        send('set_inside_units', 8, 16)
        c = K.ClassRef('simpos##coordinator')
        m.set_slot(c, 'mouse_x', 100)
        m.set_slot(c, 'mouse_y', 100)
        ((dx, dy, _w),) = send('get_mouse_dot_position', K.Var(), K.Var())
        ((ux, uy, _w),) = send('get_mouse_position', K.Var(), K.Var())
        self.assertEqual((ux, uy), (dx // 8, dy // 16))
        self.assertEqual(send('get_mouse_marker', K.Var())[0][0], 1)
        send('reset_mouse_marker', 17)
        self.assertEqual(send('get_mouse_marker', K.Var())[0][0], 17)

    def test_gett_fails(self):
        # standard_io_buffer gett/2 FAILS on text the reader cannot read
        # (the owner's decision, 2026-11-30), and keeps the text on the
        # machine; a readable term after reset/1 still reads
        psi = mendels.PsiSide()
        m = psi.m
        m.reset()
        (r,) = K.call_class_method(m, 'simpos##standard_io_buffer', 'create', [K.Var()])
        b = K.deref(r[0])

        def send(sel, *args):
            regs = list(args) + [b]
            return [list(regs) for _ in m.solve_send(b, sel, regs)]

        def s(text):
            x = K.Str('')
            x.text = text
            return x
        for text in ('out?', 'in!'):
            self.assertEqual(len(send('reset')), 1)
            self.assertEqual(len(send('putl', s(text))), 1)
            self.assertEqual(send('gett', K.Var()), [], text)
        self.assertEqual([t for t, _why in m.unread], ['out?', 'in!'])   # putl: no newline in an empty buffer
        send('reset')
        send('putl', s('p1'))
        (got,) = send('gett', K.Var())
        self.assertEqual(K.deref(got[0]), K.Atom('p1'))

    def test_wildcard(self):
        # :string(#wildcard, Pattern, Strings, ^Matching), mendels_simpos.py
        psi = mendels.PsiSide()
        m = psi.m
        m.reset()

        def s(text):
            x = K.Str('')
            x.text = text
            return x

        def match(pat, names):
            lst = K.NIL
            for n in reversed(names):
                lst = K.Cons(s(n), lst)
            regs = [s(pat), lst, K.Var(), K.ClassRef('simpos##wildcard')]
            (r,) = [K.resolve(regs[2]) for _ in m.solve_send(regs[3], 'string', regs)]
            out, t = [], K.deref(r)
            while isinstance(t, K.Cons):
                out.append(K.deref(t.args[0]).text)
                t = K.deref(t.args[1])
            return out
        self.assertEqual(match('$e*', ['$e1', 's1', 'x$e', '$e']), ['$e1', '$e'])
        self.assertEqual(match('sys_*', ['p1', 's1']), [])

    def test_warp_mouse(self):
        # coordinator.esp warp_mouse/3 moves the coordinator's mouse
        psi = mendels.PsiSide()
        m = psi.m
        m.reset()
        K.call_class_method(m, 'simpos##coordinator', 'warp_mouse', [123, 45])
        co = K.ClassRef('simpos##coordinator')
        self.assertEqual((m.get_slot(co, 'mouse_x'), m.get_slot(co, 'mouse_y')), (123, 45))

    def test_output_file(self):
        # the standard_output_file stand-in (simpos_files.py): create/3
        # makes a new version in the store, the text written on close
        psi = mendels.PsiSide()
        m = psi.m
        m.reset()

        def s(text):
            x = K.Str('')
            x.text = text
            return x

        def create(path):
            regs = [K.Var(), s(path), K.ClassRef('simpos##standard_output_file')]
            return [K.deref(regs[0]) for _ in m.solve_send(regs[2], 'create', regs)]

        def send(o, sel, *args):
            regs = list(args) + [o]
            return len(list(m.solve_send(o, sel, regs)))

        def files(path):
            node = m.fs_lookup(m.get_slot(K.ClassRef('simpos##directory'), 'root'), path, 0)
            return (m.get_slot(node, 'full_name').text, m.get_slot(node, 'size'),
                    K.deref(m.get_slot(node, 'contents')).text)
        d = '>sys>user>MENDELuser>TEMP>'
        (o,) = create(d + 'out.kl1')
        self.assertEqual(files(d + 'out.kl1'), (d + 'out.kl1.1', 0, ''))   # empty until closed
        self.assertEqual(send(o, 'putl', s(':- module x.')), 1)
        self.assertEqual(send(o, 'putl'), 1)
        t = K.Vec([K.Atom(','), K.Cons(K.Vec([K.Atom(','), K.Atom('a'), 1]), K.NIL), K.Atom('b')])
        self.assertEqual(send(o, 'putt', t), 1)
        self.assertEqual(send(o, 'putt', K.Atom('.')), 1)
        self.assertEqual(send(o, 'close_output'), 1)
        # putl/2 on the empty file: no newline; putl/1 a newline, before
        # its empty line (simpos_files.output_line, the held .mdl files)
        text = ':- module x.<000a>[(a,1)],b.'
        self.assertEqual(files(d + 'out.kl1'), (d + 'out.kl1.1', 46, text))
        with self.assertRaises(K.Refusal):
            send(o, 'putl')                                   # after close
        (o2,) = create(d + 'out.kl1')                          # a new version
        send(o2, 'close_output')
        self.assertEqual(files(d + 'out.kl1')[:2], (d + 'out.kl1.2', 0))
        self.assertEqual(create('>sys>user>no_such>x.kl1'), [])  # no parent: fails
        # putb/3 (the first Len characters), putc/2 (one character), putl/1
        # and putl/2 after text (a newline first)
        (o3,) = create(d + 'b.mdl')
        self.assertEqual(send(o3, 'putl'), 1)
        self.assertEqual(send(o3, 'putb', s('object  x'), 8), 1)
        self.assertEqual(send(o3, 'putc', 0x214a), 1)        # JIS `(`
        self.assertEqual(send(o3, 'putt', K.Atom('$current')), 1)
        self.assertEqual(send(o3, 'putl', s('dec')), 1)
        self.assertEqual(send(o3, 'putl'), 1)
        self.assertEqual(send(o3, 'putb', s('end.'), 4), 1)
        with self.assertRaises(K.Refusal):
            send(o3, 'putb', s('ab'), 3)                      # beyond the string
        with self.assertRaises(K.Refusal):
            send(o3, 'putc', K.Atom('a'))
        send(o3, 'close_output')
        self.assertEqual(files(d + 'b.mdl')[2], "object  ('$current'<000a>dec<000a>end.")

    def test_file_utility_copy(self):
        # MENDELS's register-yes drive (2026-12-01): file_utility copy/3
        # (simpos_files.utility_copy, INFERENCE; HELD-SOURCE register.esp
        # mv_file_to_TEMP/3, cal-esp file.esp:290-304): To a new version
        # holding From's contents; a missing source or a missing parent
        # fails; the list form refuses
        psi = mendels.PsiSide()
        m = psi.m
        m.reset()

        def s(text):
            x = K.Str('')
            x.text = text
            return x

        def copy(a, b):
            regs = [a, b, K.ClassRef('simpos##file_utility')]
            return len(list(m.solve_send(regs[2], 'copy', regs)))

        def files(path):
            node = m.fs_lookup(m.get_slot(K.ClassRef('simpos##directory'), 'root'), path, 0)
            return None if node is None else (m.get_slot(node, 'full_name').text, m.get_slot(node, 'size'),
                                              K.deref(m.get_slot(node, 'contents')).text)
        p, t = '>sys>user>MENDELuser>PARTS>', '>sys>user>MENDELuser>TEMP>'
        src = files(p + 'example1.kl1')
        self.assertTrue(src[2].startswith(':- module example1.'))
        self.assertEqual(copy(s(p + 'example1.kl1'), s(t + 'c.kl1')), 1)
        self.assertEqual(files(t + 'c.kl1'), (t + 'c.kl1.1', src[1], src[2]))
        self.assertEqual(copy(s(p + 'example2.kl1'), s(t + 'c.kl1')), 1)     # a new version
        self.assertEqual(files(t + 'c.kl1')[0], t + 'c.kl1.2')
        self.assertEqual(files(t + 'c.kl1')[2], files(p + 'example2.kl1')[2])
        self.assertEqual(files(t + 'c.kl1.1')[2], src[2])                    # the old one kept
        self.assertEqual(files(p + 'example1.kl1'), src)                     # the source unchanged
        self.assertEqual(copy(s(p + 'nothing.kl1'), s(t + 'd.kl1')), 0)       # no source: fails
        self.assertIsNone(files(t + 'd.kl1'))
        self.assertEqual(copy(s(p + 'example1.kl1'), s('>sys>no_such>d.kl1')), 0)  # no parent
        with self.assertRaises(K.Refusal):
            copy(K.Cons(s(p + 'example1.kl1'), K.NIL), K.Cons(s(t + 'e.kl1'), K.NIL))

    def test_putt4_names(self):
        # MENDELS's register-yes drive (2026-12-01): putt/4 names a
        # variable the table does not name, `A` first (KNOWN-PLAINTEXT the
        # held example*.kl1, obj_code.esp ck_method/2's Ans), then `B` ...
        # (INFERENCE), skipping a name the table has; VarsOut adds them
        psi = mendels.PsiSide()
        m = psi.m
        m.reset()

        def s(text):
            x = K.Str('')
            x.text = text
            return x
        regs = [K.Var(), s('>sys>user>MENDELuser>TEMP>v.kl1'), K.ClassRef('simpos##standard_output_file')]
        (o,) = [K.deref(regs[0]) for _ in m.solve_send(regs[2], 'create', regs)]
        a, b, n = K.Var(), K.Var(), K.Var()
        eq = lambda x, y: K.Vec([K.Atom('f'), x, y])
        term = K.Cons(eq(a, K.Atom('yes')), K.Cons(b, K.Cons(n, K.Cons(a, K.NIL))))
        table = K.Cons(K.Vec([s('A'), n]), K.NIL)          # n is named `A`
        out = K.Var()
        regs = [term, table, out, o]
        self.assertEqual(len(list(m.solve_send(o, 'putt', regs))), 1)
        regs = [o]
        list(m.solve_send(o, 'close_output', regs))
        node = m.fs_lookup(m.get_slot(K.ClassRef('simpos##directory'), 'root'),
                           '>sys>user>MENDELuser>TEMP>v.kl1', 0)
        self.assertEqual(K.deref(m.get_slot(node, 'contents')).text, '[f(B,yes),C,A,B]')
        names = []
        t = K.deref(out)
        while isinstance(t, K.Cons):
            e = K.deref(t.args[0])
            names.append((K.deref(e.args[0]).text, K.deref(e.args[1])))
            t = K.deref(t.args[1])
        self.assertEqual([x for x, _v in names], ['B', 'C', 'A'])
        self.assertTrue(names[0][1] is a and names[1][1] is b and names[2][1] is n)

    def test_io_buffer_putt(self):
        # standard_io_buffer putt/2 writes simpos_files.unparse's text
        # (2026-11-30, one writer for both classes): the comma term bare at
        # the top and bracketed in a list, a symbol atom bare, a functor
        # that is no plain name quoted (OURS), so gett/2 reads it back
        import mendels_simpos
        t = K.Vec([K.Atom(','), K.Cons(K.Vec([K.Atom(','), K.Atom('a'), 1]), K.NIL), K.Atom('.')])
        self.assertEqual(mendels_simpos.write(K, t), '[(a,1)],.')
        t = K.Vec([K.Atom('::'), K.Atom('mendel'), K.Atom('example1')])
        self.assertEqual(mendels_simpos.write(K, t), "'::'(mendel,example1)")

    def test_mdl_held_layout(self):
        # the held example*.mdl (KNOWN-PLAINTEXT, write_mdl/3's own files)
        # and MDL_TEXT share the newline-before-the-line layout: no newline
        # first or last
        import ifs_sweep
        files = ifs_sweep.archive(mendels.ARCHIVE)
        mdls = sorted(n for n in files if n.endswith('.mdl'))
        self.assertEqual(len(mdls), 3)
        for text in [files[n].decode('euc-jp') for n in mdls] + [MDL_TEXT]:
            self.assertTrue(text.startswith('object  ') and text.endswith('\nend.'), text[:20])
            for sep in MDL_HELD_SEPARATORS:
                self.assertIn(sep, text)
        # example3.mdl (junk [""], no meth) and MDL_TEXT end alike
        ex3 = files['mendels/example3.mdl'].decode('euc-jp')
        self.assertTrue(ex3.endswith(MDL_HELD_JUNK) and MDL_TEXT.endswith(MDL_HELD_JUNK))

    def test_putt_known_plaintext(self):
        # putt/2's text (simpos_files.unparse) is the held example*.med
        # files', byte for byte, each read back by psi/esp_reader.py
        import esp_reader
        import ifs_sweep
        import simpos_files
        files = ifs_sweep.archive(mendels.ARCHIVE)
        meds = sorted(n for n in files if n.endswith('.med'))
        self.assertEqual(len(meds), 3)
        for n in meds:
            text = files[n].decode('euc-jp')
            (t,) = esp_reader.read_terms(K, text)
            self.assertEqual(simpos_files.unparse(K, t) + '.', text, n)

    def test_reader_end_of_input(self):
        # the edit-the-expanded-object step (2026-12-01; esp_reader.py
        # module doc, INFERENCE, HELD-SOURCE register_pro/2 and read_file/2,
        # KNOWN-PLAINTEXT the held .save files): the end of the input ends
        # the last term as `.` would; a last clause that does not read is
        # still refused (no pool) or ends the terms (a pool)
        import esp_reader
        self.assertEqual(repr(esp_reader.read_terms(K, '[a,(0,-1)]')), '[[a,{,,0,-1}]]')
        self.assertEqual(repr(esp_reader.read_terms(K, 'a. [b] ')), '[a, [b]]')
        with self.assertRaises(ValueError):
            esp_reader.read_terms(K, 'a. (')
        terms, err = esp_reader.read_terms(K, 'a. (', [], upto_error=True)
        self.assertEqual((repr(terms), err is not None), ('[a]', True))

    def test_mixed_compare(self):
        # less_than / not_less_than on an integer and a float: the order
        # of types, every integer below every float (PRINTED TM-388 p.68
        # (iv); kl0.py Machine._ordered); MENDELS sin_cos.esp my_atan/2
        # `X > 0` holds for a negative float too, so atan2/2 runs on it
        t = compile_one('''class cmpx has
:lt(C, X, Y) :- X < Y;
:ge(C, X, Y) :- X >= Y;
end.''')
        m = K.Machine(espc.library([t]))

        def ok(sel, x, y):
            return len(K.call_class_method(m, 'user##cmpx', sel, [x, y])) == 1
        f = K.Flt.of
        self.assertTrue(ok('lt', 0, f(-5.0)))
        self.assertFalse(ok('lt', f(-5.0), 0))
        self.assertTrue(ok('ge', f(-5.0), 7))
        self.assertTrue(ok('lt', f(1.0), f(2.0)))
        self.assertTrue(ok('lt', 1, 2))
        m2 = mendels.PsiSide().m
        m2.reset()
        (r,) = K.call_class_method(m2, 'mendel##mathematical_functions_jba', 'atan',
                                   [f(-0.6357), K.Var()])
        self.assertEqual(K.resolve(r[1]).value, 0.0)
        (r,) = K.call_class_method(m2, 'mendel##mathematical_functions_jba', 'atan',
                                   [f(0.6357), K.Var()])
        self.assertEqual(K.resolve(r[1]).value, 33.0)

    def test_negative_float_and_immediate(self):
        # espc (the edit-the-expanded-object step): `-0.001` is a float
        # constant (INFERENCE, as a negative integer); `X * -1` and
        # `X + -300` put the negative integer in a register (OURS layout);
        # `X + 300` likewise since T5 (below);
        # MENDELS sin_cos.esp compiles whole
        t = compile_one('''class negf has
:f(C, X) :- X = -0.5;
:m(C, X, Y) :- Y is X * -1;
:a(C, X, Y) :- Y is X + -300;
end.''')
        self.assertEqual(t.refusals, [])
        m = K.Machine(espc.library([t]))
        (r,) = K.call_class_method(m, 'user##negf', 'f', [K.Var()])
        self.assertEqual(K.resolve(r[0]).value, -0.5)
        (r,) = K.call_class_method(m, 'user##negf', 'm', [7, K.Var()])
        self.assertEqual(K.resolve(r[1]), -7)
        (r,) = K.call_class_method(m, 'user##negf', 'a', [7, K.Var()])
        self.assertEqual(K.resolve(r[1]), -293)
        # since T5 (2026-12-03, the TM-134 tutorial's `Ch-#"0"`) `X + 300`
        # takes the register form too, as a negative immediate does (until
        # then it refused, `arithmetic immediate`: no witnessed immediate
        # above 255)
        wide = compile_one('''class wide has
:a(C, X, Y) :- Y is X + 300;
end.''')
        self.assertEqual(wide.refusals, [])
        m2 = K.Machine(espc.library([wide]))
        (r,) = K.call_class_method(m2, 'user##wide', 'a', [7, K.Var()])
        self.assertEqual(K.resolve(r[1]), 307)
        ts, rep = mendels.compile_package()
        self.assertEqual([x for x in rep['refused'] if 'mathematical_functions_jba' in x[0]], [])

    def test_array_put_contents_shorter(self):
        # the array stand-in (standin/array.esp, INFERENCE from USAGE
        # data_meth.esp:541-544 and :406-408): a list shorter than the
        # array puts its elements from index 0 and keeps the rest; a
        # longer one fails
        m = mendels.PsiSide().m
        m.reset()
        (r,) = K.call_class_method(m, 'simpos##array', 'create', [K.Var(), 4])
        a = K.deref(r[0])

        def send(sel, *args):
            regs = list(args) + [a]
            return [list(regs) for _ in m.solve_send(a, sel, regs)]

        def lst(*xs):
            t = K.NIL
            for x in reversed(xs):
                t = K.Cons(x, t)
            return t
        self.assertEqual(len(send('put_contents', lst(1, 2, 3, 4))), 1)
        self.assertEqual(len(send('put_contents', lst(7, 8))), 1)
        (got,) = send('get_contents', K.Var())
        self.assertEqual(repr(K.resolve(got[0])), '[7,8,3,4]')
        self.assertEqual(send('put_contents', lst(1, 2, 3, 4, 5)), [])

    def test_putt_save(self):
        # a second KNOWN-PLAINTEXT check of putt/2's text (MENDELS's next
        # gaps, owner decision 2026-11-30): the held example*.save, read by
        # psi/esp_reader.py (a negative integer `-1` in them) and written
        # by simpos_files.unparse, are their own text; they end with no `.`
        import esp_reader
        import ifs_sweep
        import simpos_files
        files = ifs_sweep.archive(mendels.ARCHIVE)
        saves = sorted(n for n in files if n.endswith('.save'))
        self.assertEqual(len(saves), 3)
        for n in saves:
            text = files[n].decode('euc-jp')
            self.assertIn(',-1)', text)
            (t,) = esp_reader.read_terms(K, text + '.')
            self.assertEqual(simpos_files.unparse(K, t), text, n)
        (t,) = esp_reader.read_terms(K, '[-12,(0,-1),{"a",-3}].')
        self.assertEqual(K.deref(t.args[0]), -12)
        self.assertEqual(simpos_files.unparse(K, t), '[-12,(0,-1),{"a",-3}]')

    def test_pool_syntax_error_fails(self):
        # a standard_input_file read with an operator pool FAILS gett/2 at
        # a term that does not read, after the terms before it (the
        # owner's decision, 2026-12-01, "Yes to both"; HELD-SOURCE
        # mdl_check.esp:65-76 ck_gett/4's second clause, its own syntax
        # message; kl0.py input_terms); end_of_input/1 is not true there;
        # the same file with no pool asked for is still refused loudly
        psi = mendels.PsiSide()
        m = psi.m
        m.reset()

        def s(text):
            x = K.Str('')
            x.text = text
            return x

        def send(o, sel, *args):
            regs = list(args) + [o]
            return [[K.deref(x) for x in regs] for _ in m.solve_send(o, sel, regs)]
        path = '>sys>user>MENDELuser>TEMP>bad.mdl'
        out = K.ClassRef('simpos##standard_output_file')
        ((o, _p, _c),) = send(out, 'create', K.Var(), s(path))
        send(o, 'putl', s('a. b c. d.'))
        send(o, 'close_output')

        def open_input():
            c = K.ClassRef('simpos##standard_input_file')
            ((i, _p, _c),) = send(c, 'create', K.Var(), s(path))
            return i
        i = open_input()
        ((pool, _i),) = send(i, 'get_parsing_operator', K.Var())
        send(pool, 'add_operator', K.Atom('!'), K.Atom('xf'), 200)
        m.unread = []
        ((t, _i),) = send(i, 'gett', K.Var())
        self.assertEqual(repr(t), 'a')
        self.assertEqual(send(i, 'gett', K.Var()), [])          # fails at `b c`
        self.assertEqual([w for w, _e in m.unread], ['standard_input_file'])
        self.assertEqual(send(i, 'end_of_input'), [])
        i = open_input()
        with self.assertRaises(K.Refusal):
            send(i, 'gett', K.Var())
            send(i, 'gett', K.Var())

    def test_login_reader_still_loud(self):
        # the login files' reader (standard_input_file gett/2, kl0.py
        # input_gett, the same psi/esp_reader.py) is unchanged: a file it
        # cannot read is still refused loudly
        import esp_reader
        with self.assertRaises(ValueError):
            esp_reader.read_terms(K, 'out?')

    def test_mdl_held_read(self):
        # the held example*.mdl (KNOWN-PLAINTEXT, write_mdl/3's own files)
        # and MDL_TEXT read with set_mdl_operator/1's pool (HELD-SOURCE) to
        # the shapes mdl_to_division/3 takes (psi/esp_reader.py module doc)
        import esp_reader
        import ifs_sweep
        files = ifs_sweep.archive(mendels.ARCHIVE)
        pool = held_mdl_pool()
        self.assertEqual(len(pool), MDL_POOL_SIZE)
        texts = dict((n, files[n].decode('euc-jp')) for n in MDL_READ if n in files)
        texts['MDL_TEXT'] = MDL_TEXT
        self.assertEqual(sorted(texts), sorted(MDL_READ))
        for n, text in sorted(texts.items()):
            (t,) = esp_reader.read_terms(K, text, pool)
            self.assertEqual(repr(t), MDL_READ[n], n)
        # example2.mdl is example1.mdl with its name, [t1] and the two
        # methods swapped
        (t,) = esp_reader.read_terms(K, files['mendels/example2.mdl'].decode('euc-jp'), pool)
        self.assertIn('{object,{dec,{;,{example2,[t1],[],[]}}', repr(t))
        self.assertIn('{meth,{junk,{;,{:-,{method,t2,', repr(t))
        # and with mdl_input set_op/1's pool, as read/3 reads it
        pool = held_mdl_input_pool()
        self.assertEqual(len(pool), MDL_INPUT_POOL_SIZE)
        for n, text in sorted(texts.items()):
            (t,) = esp_reader.read_terms(K, text, pool)
            self.assertEqual(repr(t), MDL_INPUT_READ[n], n)

    def test_mdl_no_pool_still_loud(self):
        # without a pool (the login files, standard_io_buffer) the reader
        # is the one before: the .mdl's `;` refused
        import esp_reader
        with self.assertRaises(ValueError):
            esp_reader.read_terms(K, MDL_TEXT)
        # and step 3o's prefix `:` and `#` read as before (a pool's reader
        # has no such prefixes unless the pool holds them)
        self.assertEqual(repr(esp_reader.read_terms(K, ':f(a). #c.')), '[{:,{f,a}}, {#,c}]')

    def test_reader_operators(self):
        # the operator-precedence parse with a pool (OURS, esp_reader.py
        # module doc): yfx to the left, xfy to the right, priorities,
        # `-N` after an operand an infix minus, prefix or atom, postfix
        import esp_reader
        pool = held_mdl_pool()

        def rd(text):
            (t,) = esp_reader.read_terms(K, text, pool)
            return repr(t)
        self.assertEqual(rd('a-b-c.'), '{-,{-,a,b},c}')
        self.assertEqual(rd('a-1.'), '{-,a,1}')
        self.assertEqual(rd('f(-1).'), '{f,-1}')
        self.assertEqual(rd('a->b->c.'), '{->,a,{->,b,c}}')
        self.assertEqual(rd('a+b*c.'), '{+,a,{*,b,c}}')
        self.assertEqual(rd('x=a:-b,c.'), '{:-,{=,x,a},{,,b,c}}')
        self.assertEqual(rd('f(-,a).'), '{f,-,a}')
        self.assertEqual(rd('- a.'), '{-,a}')
        self.assertEqual(rd('a;b;.'), '{;,a,{;,b}}')
        self.assertEqual(rd('[a|b].'), '[a|b]')
        self.assertEqual(rd('x++ .'), '{++,x}')
        with self.assertRaises(ValueError):
            esp_reader.read_terms(K, 'a = b = c.', pool)
        # the newest entry of a name and kind wins (the pool newest first)
        (t,) = esp_reader.read_terms(K, 'a&&b&&c.', [('&&', 'xfy', 100), ('&&', 'yfx', 100)])
        self.assertEqual(repr(t), '{&&,a,{&&,b,c}}')


if __name__ == '__main__':
    unittest.main()
