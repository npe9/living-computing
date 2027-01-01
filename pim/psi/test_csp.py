#!/usr/bin/env python3
"""Milestone P5b steps 1 and 2 (2026-12-02): the Pseudo PIM/m console
processor `pimmcsp.ptf` against kl0.py, and the held facts the boundary
write-up (docs/simpos/csp_boundary.md) rests on.  OURS.

    python3 -I psi/test_csp.py          the tests (~10 s)

  - Census: kl0's census of pimmcsp (kl0.census_csp, stand-ins loaded,
    every receiver by new/2), ranked by psi/csp_scan.py's categories.
    These totals move whenever a stand-in changes (the stand-ins are
    shared with the FEP and MENDELS work); the move is to be explained
    row by row in the comment, as test_espc.py test_fep_census does.
  - Scan: the static scan of every predicate of the 281 classes, which
    does not depend on the stand-ins: the cells kl0 has no handler for,
    the machine built-ins (csp_scan.MACHINE) and the sends to SIMPOS's
    process and memory classes.
  - Held: the cells behind the boundary document's conclusions, each
    asserted on the held listing (psi/fepread/ptfread.py).

Injections, OBSERVED (2026-12-02, `python3 tools/inject_run.py
tools/injections/csp_census.json`, 4 of 4 caught, each the set expected):
  time_set_value_scale (standin/time.esp * 125 * 8 -> * 125):
      test_set_value_count
  time_set_value_removed (set_value/5 renamed): test_boot_path_first_stops,
      test_categories, test_mixin_artefacts, test_set_value_count, test_totals
  machine_as_opcode (csp_scan.category files machine opcodes as 'opcode'):
      test_categories
  machine_row_82_dropped (blt 82 out of csp_scan.MACHINE): test_machine
      (and test_unnamed before P5b step 3 gave blt 82 a handler; re-run
      2026-12-02, 4 of 4 caught)
"""
import collections
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'fepread'))
sys.path.insert(0, os.path.join(HERE, '..', 'asm'))
import csp_scan as S  # noqa: E402
import kl0 as K  # noqa: E402
import ptfread as R  # noqa: E402

_CLASSES = None


def classes():
    global _CLASSES
    if _CLASSES is None:
        _CLASSES = {c.name: c for c in R.load('pimmcsp')}
    return _CLASSES


def listing(cls, pred):
    """The listing lines of CLS's predicate PRED ('kind name/n')."""
    c = classes()[cls]
    for p in c.preds:
        if '%s %s/%d' % (R.KINDS.get(p.kind), p.name, p.arity) == pred:
            return R.listing(c, p)[1:]
    raise KeyError((cls, pred))


def cells(cls, pred):
    """[(cell, text)] of a listing, the text without its cell number."""
    out = []
    for line in listing(cls, pred):
        n, _s, rest = line.strip().partition('  ')
        out.append((int(n, 16), rest.strip()))
    return out


def sends(cls, pred):
    return [t.split()[1] for _n, t in cells(cls, pred) if t.startswith('selector ')]


class Census(unittest.TestCase):
    rows = None

    @classmethod
    def setUpClass(cls):
        cls.m = K.fep_machine()
        cls.rows = K.census_csp(cls.m)

    def test_totals(self):
        # 2026-12-02, P5b step 1, on master 39132ab0's stand-ins: 9,922
        # rows, 2,852 success, 1,014 failure, 6,033 refused, 23 step limit.
        # The four classes with no row are the four with no method at all
        # (L 16: csp_boot_choice_window, csp_break_scrolling_menu,
        # csp_schedule_rule_menu, pseudo_pe), so 277 of 281 classes.
        # Then time set_value/5 (standin/time.esp, INTERPOLATED): 1,840
        # rows passed it; 3,106 / 1,088 / 5,702 / 26 (most rows that go on
        # stop at the census's slot constants, see test_categories).
        # P5b step 3 (2026-12-02, row by row against the step-2 tree):
        # 3,160 / 1,152 / 5,584 / 26.  The moves: list put_contents/2 (124
        # rows: 38 now succeed, 30 fail, the rest stop later), kl0's 32-bit
        # shift_left (141 rows past area_address/3's 10 << 28: 121 stop at
        # csp_pe's read/8 on a slot constant, 16 at write/7, 4 fail),
        # stop_watch create/2 (28 loader rows now fail, past init/1),
        # stream_set (8 succeed), sound_generator get/2 (7 succeed),
        # monogyny_hash_index create/3 (26 stop later), blt e7 (9 stop
        # later), list_stack create/2
        # P5b step 5 (2026-12-02): 9,923 rows, one more refused: the
        # process stand-in's new class method create_core/4, inherited by
        # pseudo_pe_process (a row of its own, refused when run alone)
        # kl1graph K1 (2026-12-02): 9,934, 11 new inherited rows, no row
        # changes outcome: set_name/2 and name/2 on fep_window,
        # pimos_physical_window and fep_monitor_window, set_name/2 on
        # csp_schedule_rule_temporary_superior_window, gett/4 on the first
        # three (pmacs_window.esp), csp_eyecon draw_graph/5 (as_graphics)
        out = collections.Counter(r[3] for r in self.rows)
        # kl1graph K1: +4 success (set_name/2), +4 failure (name/2, draw_graph/5), +3 refused (gett/4)
        # The Librarian step (2026-12-02, row by row against 0d6cbe9f): 21
        # new inherited rows, no row changes outcome: expand_definition/5 of
        # the 16 pimmcsp *_macro classes (nature esp_macro_expander, now a
        # stand-in), refused; pseudo_pe_process's 5 new process methods,
        # get_package/2 and set_library_environment/3 success,
        # get_/check_library_environment/3 failure, throwing_hook/7 refused
        # P5b step 5 continued (2026-12-03, row by row against b7d8e862):
        # 9,964, 9 new inherited rows (yield_trap_handler's 6 as_program
        # methods through the new as_trap_program stand-in; pseudo_pe_process's
        # get_process/3, create_name/1, set_status/2): 5 success, 2 failure,
        # 2 refused; 2 rows change refused -> success (invocation_counter
        # create/2, external_reference create/7: list_stack pop/2 now stood in)
        # P1 (2026-12-03, row by row against bd2704f8): 2 new inherited
        # rows, no row changes outcome: written/3 (standard_editor.esp's
        # echo of a save, now a method) on fep_editor and
        # pimos_window_editor, failure.  Merged with P5b step 5 (2026-12-03,
        # recomputed on the combined tree, row by row against master
        # bb2258b1: the 2 written/3 rows, nothing else): 9,966 rows
        # kl1graph K2 (2026-12-03): 9,966, 2 new inherited rows from
        # basic_window.esp, on csp_schedule_rule_temporary_superior_window:
        # activate/2 success, double_click/3 failure.  Merged with P1/T5
        # (master f426ac3e; recomputed on the combined tree, row by row
        # against K2's tree: the 2 written/3 rows, nothing else): 9,968
        # F3 family (C), the goal packet into the PE (2026-12-06, row by row
        # against 68939bbc): 9,969, 1 new inherited row, pseudo_pe_process
        # alive/1 (the process stand-in's new instance method), success; no
        # row changes outcome or cause (28 differ only in variable names)
        # F6 third milestone, owner decision 6 (2026-12-08, row by row
        # against 6f15ff25): one row changes refused -> exception:
        # random_scheduler next_pe/3, called with unbound arguments, reaches
        # divide_with_remainder 0 / 0, which refused (a zero divisor
        # unwitnessed) and now traps integer_zero_division as the held
        # divide words do (kl0.Trapped; INFERENCE for blt 44, MEASURED for
        # blt 43 / 49 in ref/psi3/kl0_check.py --synth)
        # CHAL (IFS No.15, 2026-12-08, row by row against aae9fed4): 9,993,
        # 24 new inherited rows, 8 on each of fep_window,
        # fep_monitor_window and pimos_physical_window from the pmacs_window
        # stand-in's new methods (get/set_parsing_operator, clear_buffer
        # success; putb, putc, putf, putl, putt refused, the census's
        # unbound arguments or no interpreter); 10 rows change cause or
        # outcome: write_packet/3 and write_received_packet/3 refuse at
        # standard_io_buffer size/2 (was putf/3, now a model);
        # (pseudo_)multi_psi_csp_manager get_csp_manager/2 succeeds and
        # goal/1, invoke/1 refuse at directory retrieve/3 (was library
        # make_class_object/2, now a model); (pseudo_)csp_main_program
        # wake_up_csp/1 fails at symbolizer is_object/2 after
        # csp_manager_resource get_csp_manager/2 (was make_class_object);
        # 12 refusals name one missing ancestor fewer (with_click_information
        # is a stand-in now), nothing else differs.
        # txtstrct (IFS No.49, 2026-12-08): 10,004, 11 new inherited rows,
        # pmacs_window putf/2 on fep_window, fep_monitor_window and
        # pimos_physical_window, and standard_editor goto_end/1,
        # delete_character_forward/1, delete_character_backward/1,
        # kill_line_forward/1 on its two subclasses here; all artefacts
        # (test_categories), all refused (refused 5,615 -> 5,626); the totals move by those rows only (not
        # compared row by row).  KNOV (2026-12-09; row by row against
        # 65d39f73): 10,020, 16 new inherited rows from the pmacs_window
        # stand-in's new methods, expose/1 4 and unquote_atom/1 3 success,
        # gett/2, getc/2, putt/4 3 each refused; 18 rows change cause or
        # outcome: 15 that stopped at blt 81 (level/1, now a row) refuse at
        # a slot constant further on (read_console/2, getc/2, getc/3 of five
        # classes), and set_input_position/1 of fep_window,
        # fep_monitor_window and pimos_physical_window success -> refused
        # (it now reads the editor's buffer, a slot constant here)
        # Utter (2026-12-09; row by row against 2ab4c87a): 10,348 rows of
        # 278 classes, 328 new inherited rows (220 success, 41 failure, 67
        # refused): the new stand-ins menu (csp_break_menu,
        # csp_inspector_com_menu, csp_schedule_rule_menu, which had no row
        # before: 278 classes) and essential_window
        # (csp_boot_redio_back_window), pmacs_window's create_with_input/4,
        # /5, set_label_font/2, background/2 (fep_window, fep_monitor_window,
        # pimos_physical_window), process standard_output/2,
        # standard_input/2, set_standard_output/2 (pseudo_pe_process); 7
        # rows change: set_menu_title/2 of csp_break_menu and
        # csp_inspector_com_menu and inspector_menu1/1, inspector_menu2/1
        # refused -> success (set_title/2, clear_items/1 through menu);
        # csp_boot_redio_back_window create/3 refuses further on (directory
        # retrieve/3, no file system); state_pe stop/3 refused -> success
        # and run/3 on to an unbound receiver (blt 63 now a row)
        # DISC (2026-12-09, row by row against the tree without the three
        # new stand-in classes superior_window, choice_window_with_no_execute
        # and menu_with_superior_input_buffer): the four pimmcsp classes
        # built on them get rows, 161 new (csp_break_superior_window 63,
        # csp_inspector_menu 62, csp_boot_choice_window 18, which had no
        # row before: 279 classes, csp_break_choice_menu 18); 12 rows
        # change: 9 sends that refused at csp_break_superior_window (the
        # class not loaded) now stop at directory retrieve/3 (no file
        # system: csp_command, csp_default_pes, csp_micro_break, csp_pe,
        # csp_pes and the pseudo_ ones), 3 at a slot constant
        # (csp_break_superior_window, csp_inspector_menu activate/1, read)
        # DISC's owner decisions (2026-12-09, row by row against the tree
        # with the three stand-ins as at 75cedd90): 14 new rows, the two new
        # basic_window methods get_inside_dots/3 and get_font/2 of the seven
        # pimmcsp window classes built on it; no row changes outcome (299
        # differ only in a fresh variable's name)
        # ICOTEXT (2026-12-09, row by row): with_icon's close/1 and
        # set_icon/2 on csp_boot_choice_parent_window, 2 new rows (close/1
        # refused at deactivate/1, the class's natures not loaded;
        # set_icon/2 success); no row changes
        # GRAPE (fuzclust, 2026-12-09, row by row against 30397203,
        # variable names normalised): 324 new rows (221 success, 49
        # failure, 54 refused).  312 are the stand-in multiple_select_
        # scrolling_menu's: the inherited methods of the three held CSP
        # menus built on it (csp_mbreaked_menu, csp_spying_menu,
        # csp_inspecting_menu) and of csp_break_scrolling_menu (no rows
        # before, its nature not loaded); 12 are basic_window
        # set_border_width/2 (8), standard_editor word_processor_mode/2 (2)
        # and standard_io_window putf/3, putf/2 on the classes built on
        # them.  12 held methods that refused at the missing class now run
        # (7 success, 5 failure: get_on_items/2, state_off/1, ...); no other
        # row changes outcome
        # GRAPE's loopback route (2026-12-10, row by row against the tree
        # before it): 84 rows more.  labeled_superior_window is a
        # stand-in now, so pimmcsp's csp_boot_choice_parent_window runs
        # its methods (73 rows for its 1, close/1 among them); and 12 rows
        # on 8 csp menu and window classes for the new methods they
        # inherit: item_at/4 (7), set_help_font/2 (4), background/2 (1)
        # GRAPE past the title window (2026-12-10, row by row against the
        # tree before it): 22 rows more, all methods new in the stand-ins
        # that held classes inherit: read_with_click/3 and /4 on 9
        # pimmcsp menu and window classes (18) and
        # read_click_with_position/4 and /5 on
        # csp_boot_choice_parent_window (as_mouse_input is a nature of
        # labeled_superior_window now), all 20 refusing at get/2 to a slot
        # constant; pseudo_pe_process post/1 (success) and wait/1 (would
        # suspend).  2 rows change: yield_trap_handler goal/1 and invoke/1
        # move from "boot_process:wait/1 not in the stand-in" to "would
        # suspend: process suspend/2 on post: the process is not under the
        # supervisor" (held CSP code sends process wait/1: USAGE)
        # GOG (2026-12-10; row by row against the commit before): 10 rows
        # more, all inherited new stand-in methods: as_input_buffer read/2,
        # read_with_click/3,4, see_buffer/2 on csp_schedule_rule_temporary_
        # superior_window (refused, get/2 to a slot constant);
        # get_inside_units/3 on csp_eyecon (success); draw_line/5,6,7 and
        # draw_rectangle/5,7 on csp_boot_redio_back_window (4 success, 1
        # failure).  21 rows of the remote_csp_* classes move past "time
        # plus/3 not in the stand-in" (now stood in): 18 to later refusals
        # (unbound receiver, slot constant), 3 to the step limit
        # GOG's game (2026-12-10; row by row against the commit before):
        # 8 rows more, all inherited new stand-in methods, none changed:
        # pmacs_window get_text_window/2 on fep_window,
        # pimos_physical_window and fep_monitor_window (refused, a top
        # window: not_stood_in); standard_editor execute_command/2 and
        # recenter/1 on fep_editor and pimos_window_editor (refused, a slot
        # constant); as_output get_cursor_position/3 on
        # csp_boot_redio_back_window (success)
        # PAPYRUS (2026-12-10; row by row against e4342c6c): 23 rows more,
        # all inherited new stand-in methods, all success, none gone:
        # as_menu background/2 (7) and enable_menu_help_click/1 (3);
        # pmacs_window get_label_height/2, set_echo_font/2,
        # get_unparsing_operator/2, set_unparsing_operator/2 (3 each);
        # with_bell beep/1 (1).  114 rows stop later: they stopped at
        # standard_io_buffer get_unparsing_operator/2 (not in the stand-in),
        # now refused further on (80 no slot, 28 a slot constant receiver,
        # 6 no method)
        # EUODHILOS (2026-12-10; row by row against e6efcefe, variable
        # names normalised): 1 row more, none changed or gone: as_markers
        # set_marker_type/3 (new, TM-125 p17) inherited by
        # csp_boot_redio_back_window, refused (unbound receiver, slot shown),
        # as its draw_marker/2 and set_marker_position/4 rows are
        # PAPYRUS's second milestone (2026-12-10; row by row against
        # f695f4ad, and again merged with F6 fifth against master 3f9f448b,
        # nothing changed or gone): 16 rows more, inherited new
        # stand-in methods: basic_window input_buffer/2 (12, failure: these
        # windows have no buffer) and as_superior read_with_code/3 (4,
        # refused: get/2 on the buffer, a slot constant)
        # the shell and debugger (2026-12-10; row by row against master
        # 220bcd2c, variable names normalised): 43 rows more, all as_program
        # get_arguments/2 (added for the shell's commands, inherited by every
        # as_program class), all success; none gone, none changed
        # ICOTEXT's semantic-structure window (2026-12-10; row by row against
        # 3f9f448b's stand-ins): 2 rows more, both inherited new as_graphics
        # methods on csp_boot_redio_back_window: draw_filled_ellipse/8
        # (success) and copy/9 (refused, graphics_refused/2: the receiver's
        # arguments are not ICOTEXT's form); none changed
        # Pmacs's documented features and M-x catalogue_and_save
        # (2026-12-11; row by row against master df033175's stand-ins): 102
        # rows more, all inherited new methods, none gone, none changed:
        # 86 refused (43 standard_editor instance methods on fep_editor and
        # pimos_window_editor, `receiver a slot constant`), 6 success
        # (romaji_mode/1, word_processor_mode/1, class put_whiteboard/2 on
        # the two editors), 10 failure (class whiteboard/2 and
        # from_whiteboard/1 on the two editors; pmacs_window's
        # set_text_cells/3 and show_hidden_view/1 on fep_window,
        # pimos_physical_window and fep_monitor_window)
        # CAL in ESP (2026-12-10, re-observed 2026-12-11 on the tree merged
        # with master 795c71ae, row by row against master's stand-ins,
        # variable names normalised): 17 rows more, all inherited new
        # stand-in methods, none gone: basic_window get_inside_pixel_size/3
        # (12, success); pmacs_window read/2
        # (3) and standard_editor move_to_input_position/1 (2), refused (a
        # slot constant receiver).  4 rows changed: csp_eyecon get_position/3 refused
        # (not_stood_in) -> success (a top window not drawn yet answers its
        # position); pimos_local_login_requester initiate/1, goal/1,
        # invoke/1 move past get_position/3 to directory retrieve/3 (no
        # file system mounted)
        # GRAPE past the average tree (2026-12-12, row by row against
        # origin/master aa5a06dd's stand-ins, variable names normalised): 8
        # rows more, all inherited from the as_mouse_input nature added to
        # the superior_window stand-in, none gone, none changed:
        # read_click_with_position/4,5 and read_with_click/3,4 on
        # csp_break_superior_window and csp_inspector_menu, all refused
        # (`receiver a slot constant`)
        # GRAPE past the fuzzy clustering (2026-12-12, later; the census's
        # rows listed on the merged tree): 12 rows more, all the new
        # basic_window regrow_menu/1 (OURS, GRAPE's menu_regrow switch)
        # inherited by twelve csp menus and windows, all success; the
        # other categories unchanged
        # Pmacs's kana-kanji conversion (2026-12-12; the census's rows
        # listed): 2 rows more, the new standard_editor convert_region/1
        # inherited by fep_editor and pimos_window_editor, both refused
        # (get_interpreter/2 to a slot constant)
        # The CAL debugger (2026-12-13; the census's rows listed): 1 row
        # more, the new process catch_for_specified_throw/6 inherited by
        # pseudo_pe_process, refused (refute/3 to an unbound receiver)
        # window clean-up milestone (2026-12-13, rows listed): 4 rows more,
        # as_superior inferior_on_top/2 (OURS) inherited by
        # csp_schedule_rule_temporary_superior_window,
        # csp_boot_choice_parent_window, csp_inspector_menu and
        # csp_break_superior_window, all failure (the probe's fresh window
        # is not a shown inferior); none gone, none changed
        # (merged with the CAL debugger 2026-12-13: 11,200 + 4)
        # live fault (g), a Pmacs program's own buffer pool (2026-12-14,
        # rows listed): 2 rows more, the new standard_editor buffer_pool/2
        # (OURS) inherited by fep_editor and pimos_window_editor, both
        # success (the system's pool); none gone, none changed
        # CIL follow-ups (2026-12-16, row by row against master 9075bf6c's
        # stand-ins, variable names normalised): 15 rows more, the new
        # pmacs_window set_key_assign/4, get_insert_code/2, input_window/2,
        # change_input_window/2 (success) and get1/2 (refused, buffer/2
        # to a slot constant) inherited by fep_window,
        # pimos_physical_window and fep_monitor_window; none gone, none
        # changed (basic_window set_size/3's new ch() clause takes no
        # unbound argument)
        # The performance meter (2026-12-18, rows listed): 4 rows more, the
        # new as_graphics draw_filled_polygon/5 and execute_graphics_command/2
        # (success), save_full_color_image/6 (step limit: unbound sizes) and
        # restore_full_color_image/6 (trap, subtract on an unbound Y)
        # inherited by csp_boot_redio_back_window; none gone
        # HARDCOPY (2026-12-27, rows listed): 3 rows more, standard_io_window
        # hardcopy/1, /2 and /5 inherited by csp_eyecon (failure: no pane)
        # PIMOS applications with an ESP front end (2026-12-27, row by row
        # against master 7516255a's stand-ins): 9 rows more, the new
        # standard_io_window drop_kept/1, putt/2, assign_window/2,
        # middle_click/3, double_click/3 (success), putb/3, read_click_with_
        # position/4, draw_polygon/5 (refused: unbound arguments) inherited
        # by csp_eyecon, and as_output change_font/2 (success) by
        # csp_boot_redio_back_window; none gone, none changed
        # examds (2026-12-27, row by row against master 8ada926d): 58 rows
        # more, the selectors new in the shared window stand-ins, inherited
        # (alive/1, set_mouse_marker/2, add_item/4, add_items/4, put_line/2,
        # set_margin_flag/2, and the choice window's activate/2, add_item/3,
        # add_items/3, clear_items/1, get_position/3, hide/1, show/1,
        # retrieve_all_items/2); none gone, none changed
        # MENDELS's rest of manual §4 (2026-12-27, rows listed against
        # the tree before it): 11 rows more, the new as_menu
        # change_top_item/2 inherited by seven break, spying, inspecting
        # and schedule-rule menus and the new editor_waits/1 (OURS) by
        # fep_window, pimos_physical_window, fep_monitor_window and
        # csp_eyecon, all failure; none gone, none changed
        # seqanal, sme and celplace beside the above: 101 more of these (argus_v to
        # celplace; row by row against 672e9141, variable names normalised):
        # 110 rows more, the methods new in basic_window, as_graphics,
        # as_superior, standard_choice_window, as_output and with_icon as
        # their pimmcsp heirs have them (103 answer or fail, 6 refuse on an
        # unbound argument, one on a style), none gone; 2 changed,
        # fep_monitor_window write_packet/3 and write_received_packet/3, past
        # the buffer's getb/3 to the next send (a slot constant)
        # Co-HLEX (2026-12-27, row by row against its parent commit; the last two here before it): 5 rows
        # more, menu warp_mouse/3 inherited by three csp menus (success),
        # essential_window set_margins/5 (success) and set_label_height/2
        # (failure: an unbound height) by csp_boot_redio_back_window; none
        # gone, none changed
        # cbcdss (2026-12-27; alone, row by row against 7516255a: 100 rows more,
        # its new stand-in methods inherited: basic_window never_activated/1,
        # superior_up/1, get_maximum_size/3, set_margins/5 (12 each), as_menu
        # delete_items/2, add_item/4, add_items/4, retrieve_all_strings/2 (7
        # each), set_label_position/2 6, clear/1 4, read_with_code/4 4,
        # set_superior/2 3 and seven single ones; none gone.  Its editors:
        # labeled_sash get_title/2, 6 rows more, all success).  Beside the
        # above, row by row against that tree: 67 rows more (39 of its
        # methods were there already), none gone
        # ICOTEXT past LAX (2026-12-26, rows listed): 4 rows more, the new
        # as_superior do_forcing_input/2 (INFERENCE) inherited by the four
        # superior windows named above, all refused (the probe's slot 0 for
        # the buffer); none gone
        # 2026-12-26 (GRAPE, 11,225 -> 11,239): basic_window dot_set/4 on
        # the 12 held window classes, as_graphics get_point_value/4 and
        # as_output put_line/2 on csp_boot_redio_back_window; each runs
        # and fails on the census's arguments (failure 1,399 -> 1,413); 13
        # rows beside the above (integrate-2), put_line/2 being examds's row
        # TXTSTRCT's structure display (2026-12-27, row by row against
        # 249903ec's stand-ins, variable names normalised): 15 rows more,
        # the new (OURS) basic_window redraw_rows/2 inherited by 12 csp
        # windows and menus (success: not on the screen), as_output
        # draw_rows/2 by csp_boot_redio_back_window (failure) and
        # standard_editor stops_on_last_line/1 by fep_editor and
        # pimos_window_editor (refused, get_interpreter/2 to a slot
        # constant); none gone, none changed
        # EUODHILOS's sheet of thought (2026-12-26, row by row against
        # master 95ab25e5, variable names normalised): 19 rows more, none
        # gone, none changed: the new labeled_sash get_title/2 (6, success)
        # and as_menu retrieve_all_strings/2 (7, success) on the csp menus;
        # as_superior read_with_code/4 (4, refused: get/2 to the slot
        # constant 0, as read_with_code/3's rows); as_markers
        # get_marker_type/3 and reshape_marker/7 (2, refused, unbound
        # receiver) on csp_boot_redio_back_window
        # KWIC's editor (2026-12-26, row by row against d15b041b):
        # standard_editor is_word_processor_mode/1 (2, failure) on
        # pimmcsp##fep_editor and pimos_window_editor
        # LIA-net (2026-12-27; row by row against 5471d881): 11 rows more, the
        # methods remote_device_manager inherits from as_server_program (10)
        # and process get_program_name/2; 2 changed (as_fep_receiver and
        # as_remote_sender go on: network_type/3, nline connect/3), none gone
        # TCP/IP (2026-12-27: pmacs_window resign_window/1, alarm_watch
        # on_after/4 and the messenger's vector): 2 rows more
        # the printer system (2026-12-27, row by row against cloud/
        # integrate-1 5471d881): 44 rows more, new stand-in methods
        # inherited: basic_window inside_dots/3 and middle_click/4 (12
        # each), warp_mouse/3 8, as_resource assign/2 3, with_lock locked/2 2,
        # and one each of as_graphics hardcopy/1, /2, /5, expand/9,
        # draw_graph/2, process parent/2, as_output text_into/3; none gone,
        # none changed
        # EUODHILOS (2026-12-28): 39 rows more, three new methods of
        # basic_window inherited by 13 classes: takes_middle/3,
        # disable_abort_key/1, disable_help_key/1
        self.assertEqual((len(self.rows), len({r[0] for r in self.rows})), (11719, 280))
        # Utter, less_than with an unbound operand (2026-12-09, row by row
        # against the tree before it, variable names normalised: 69 rows,
        # nothing else): blt 66 / 67 take an unbound operand as the less
        # (TM-388 p.68, PRINTED; kl0.Machine._unbound_least).  64
        # dec_to_hex/3 rows (not_less_than on 255 and an unbound
        # argument), packet set_size/2 and random_set/3 refused -> failure;
        # paint/5 refused -> success; transfer/8 and get_point_value/4 stop
        # later (window_pane graphics_refused/2, standin)
        # DISC (above): 3,530 / 1,296 / 5,656
        # DISC's owner decisions (above): 3,544 / 1,296 / 5,656
        # ICOTEXT (above): 3,545 / 1,296 / 5,657
        # GRAPE's loopback route (above): 3,828 / 1,368 / 5,710
        # GRAPE past the title window (above, test_totals' 22 rows):
        # 3,829 / 1,368 / 5,731 (post/1 a success; the 20 refusing
        # inherited rows and wait/1's would-suspend refused)
        # GOG (above, test_totals' 10 new and 21 moved rows): 3,834 / 1,369
        # / 5,732, step limit 29
        # GOG's game (above, the 8 new rows): 3,835 / 1,369 / 5,739
        # PAPYRUS (above, the 23 new rows, all success): 3,858 / 1,369 / 5,739
        # F6 fifth milestone (owner decision 2026-12-10, kl0.py: a
        # non-number operand of blt 40-49 traps 'illegal_input', W16 2, as
        # the held syspsi words): 31 rows refused 'unbound argument' ->
        # exception (an unbound operand of add 13, subtract 8, multiply 7,
        # divide_with_remainder 3; csp_eyecon's draw_* 13, the music
        # classes 7, performance_meter 3, the create/8 of six csp_* classes,
        # csp_dummy_master_pe init/3, pseudo_pe_process initiate/4); row by
        # row against the tree before it, nothing else moved.  Re-observed
        # on the tree merged with GOG's game (row by row, the rule restored
        # in-process): the same 31 rows, 3,835 / 1,369 / 5,708, exception 32.
        # Re-observed on the tree merged with PAPYRUS (row by row against
        # master f695f4ad's kl0.py, 2026-12-10): the same 31 rows and
        # nothing else (kl0's other owner decisions of 2026-12-10 move no
        # row): 3,858 / 1,369 / 5,708, exception 32
        # EUODHILOS (2026-12-10; the 1 new row, refused; on the tree
        # merged with master 220bcd2c): 3,858 / 1,369 / 5,709, exception 32
        # PAPYRUS's second milestone, merged with F6 fifth (row by row
        # against master 3f9f448b, 2026-12-10): the 16 new rows only,
        # input_buffer/2 12 failures, read_with_code/3 4 refused:
        # 3,858 / 1,381 / 5,712, exception 32
        # the shell and debugger (2026-12-10): success +43 (get_arguments/2)
        # ICOTEXT (2026-12-10): success +1 (draw_filled_ellipse/8), refused +1
        # (copy/9), the two new rows of test_totals' count above
        # F6 sixth milestone (kl0 rows blt e5, e9, f3, pmi 31; row by row
        # with and without them, 2026-12-10): is_control_command/3 of
        # csp_command_table and csp_command_parser refused -> success; the
        # three command/7 rows stay refused, now on a slot constant (2) and
        # 'no method' (1) instead of the opcode; with EUODHILOS's row
        # F6 seventh milestone (kl0.py's blt f4 / f5 compare as blt 66 / 67,
        # 2026-12-11): one row refused -> success (3,861 / 5,706)
        # merged with F6 sixth+seventh (2026-12-11), re-observed on the
        # merged tree: refused -> success 3 (the F6 rows above)
        # merged with origin/master 57eeb9be (ICOTEXT) on the F6 sixth to
        # eighth branch (2026-12-11), re-observed on the merged tree: the two
        # ICOTEXT rows (success +1, refused +1) on top of the F6 totals
        # Pmacs's features (2026-12-11): the 102 new rows above, success +6,
        # failure +10, refused +86; merged with origin/master 964113cd
        # (2026-12-11), row by row on the merged tree: master's totals plus
        # the 102 new rows, none changed
        # CAL in ESP (above, test_totals' 17 new and 4 changed rows):
        # success +13, refused +4
        # GRAPE past the average tree (2026-12-12, the 8 new rows above):
        # refused +8
        # GRAPE past the fuzzy clustering (the 12 regrow_menu/1 rows
        # above): success +12
        # F6 eleventh milestone (decision F6-18): two rows that refused at
        # symbolizer get_atom_string/3 on an unbound atom now fail:
        # refused -2, failure +2: pimmcsp##csp_command_table and
        # csp_command_parser is_system_command/3, whose atom is the
        # census's own fresh argument (the probe, OURS), not a held
        # binding (injection symbolizer_unbound_refuses, kl0_f6_eleventh)
        # Pmacs's kana-kanji conversion (2026-12-12, the 2 convert_region/1
        # rows above): refused +2; the CAL debugger (2026-12-13, catch_for_specified_throw/6 on pseudo_pe_process): refused +1
        # window clean-up milestone: failure +4 (inferior_on_top/2, above)
        # live fault (g) (2026-12-14): success +2 (buffer_pool/2, above)
        # the whiteboard (2026-12-14): success -2, failure +2: class
        # put_whiteboard/2 on the two editors now writes the coordinator's
        # whiteboard, whose write/2 refuses the census's unbound argument
        # (DERIVED, cal-esp dmenu.esp:862, standin/whiteboard.esp); row by
        # row against origin/master 841191de's stand-ins (2026-12-15): those
        # two rows (fep_editor, pimos_window_editor), nothing else
        # merged with master 36fbf0d3 (live fault (g)): both, 3,936 / 1,399
        # CIL follow-ups (2026-12-16, test_totals' 15 rows): success +12,
        # refused +3
        # the performance meter (2026-12-18, test_totals' 4 rows): success
        # +2, step limit +1, exception +1
        # Kappa-II (2026-12-26; row by row against 95ab25e5): blt 7d has a
        # row now (kl0_opcodes.tsv), so mpsi_csp_main_program and its
        # pseudo_ sister's get_mpc_debugger/2 run past @194 and fail on an
        # unbound argument: refused -2, failure +2; nothing else
        # cbcdss (2026-12-27, test_totals' 100 rows and test_categories' 19):
        # success +102, failure +8, refused -12, exception +2; its editors:
        # success +6 (get_title/2) and -5, failure +5 (basic_window
        # right_click/3, now an input, on windows never shown); beside the
        # above: success +58 +12 -5, failure +5, refused +7 -12, exception +2
        # F6 seventeenth (2026-12-26): the kernel's new is kl0.py's default
        # (blt 1e and set_slot/3 for every new/2), so rows that make objects
        # take more instructions: 30 rows refused -> step limit within the
        # census's 20,000 (19 'no slot', 7 'receiver a slot constant', 4
        # simpos).  MEASURED: run again at 40,000 steps, all 30 end as they
        # did with class_new (the same refusal)
        # TXTSTRCT (the 15 rows above): success +12, failure +1, refused +2
        # F6 eighteenth (2026-12-27, decision F6-40): the census's budget is
        # 40,000 steps (kl0.fep_machine): those 30 rows reach their refusal
        # again, 5,783 -> 5,813 and step limit 60 -> 30, the figures before
        # the kernel's new
        # EUODHILOS's sheet of thought (2026-12-26, test_totals' 19 rows):
        # success +13, refused +6
        # KWIC's editor (2026-12-26, test_totals' 2 rows): failure +2
        # gap G1 (2026-12-27, kl0.METHOD_CUT: a primary's cut goes back to the
        # send; row by row): no new row, 14 changes, all through the pseudo
        # CSP's csp_mm_reg/3, whose first clause `avoid_reg(Name), !, fail`
        # the census's unbound Name meets: its 4 rows success -> failure, and
        # 10 rows of pseudo_csp_pe that ask it (get_packet/4, get_goal_args/3,
        # ..) refused (receiver a slot constant) -> failure
        # the printer system (test_totals' 44 new rows): success +25, failure
        # +13, refused +3, step limit +2, exception +1
        # F6-47 (2026-12-20, a7a0's change; every changed row listed on
        # cloud/integrate-3, 2026-12-27): 990 rows now stop on the store of an
        # unbound variable, each the census's own argument: success -859,
        # refused -126, failure -5; every other row ends as it did
        # with_lock locked/2 fails on an object not locked (KWIC's held lock/3,
        # cloud/integrate-3; every changed row listed): 2 rows, success ->
        # failure, nothing else
        # EUODHILOS (test_totals' 39 new rows): success +24, failure +15
        self.assertEqual(dict(out), {'success': 3364, 'failure': 1495, 'refused': 5802, 'step limit': 32,
                                     'exception': 1026})

    def test_categories(self):
        cats, keys = S.ranked(self.rows)
        # baseline (before set_value/5): run 3,866, artefact 3,582, standin
        # 2,119 (1,840 at time set_value/5, the slot initialiser of
        # csp_communicate slot time/1 @1e-2b, inherited through csp_pes),
        # machine 155, simpos 89, files 83, opcode 28
        # step 2 (before P5b step 3): run 4,194, artefact 5,010, standin
        # 313, machine 164, simpos 110, files 91, opcode 40
        # P5b step 5: the two get_common_heap_area/3 rows move from simpos
        # to standin (area is a stand-in class now; the method is the PSI
        # model's, absent from the census), and create_core/4's row is an
        # artefact
        # kl1graph K1: its 11 rows, run +8 (set_name/2, name/2,
        # draw_graph/5), artefact +3 (gett/4)
        # the Librarian step: its 21 rows, 17 artefacts and 4 run
        # P5b step 5 continued (2026-12-03): run 4,333, artefact 5,246,
        # standin 184, simpos 32 (the new rows and stand-ins, test_totals)
        # P1 (2026-12-03): its 2 written/3 rows, run (recomputed on the
        # combined tree: run 4,335)
        # kl1graph K2 (2026-12-03): its 2 rows, run; with P1's, recomputed
        # on the combined tree: run 4,337
        # F3 (C), the goal packet into the PE: alive/1's row, run 4,338
        # F6 third milestone (decision 6): random_scheduler next_pe/3 traps
        # (an exception runs to completion), artefact -> run: run 4,339
        # CHAL (2026-12-08): the 24 rows above, run +13, artefact +15; the
        # make_class_object and putf rows leave simpos (-8) for run and
        # files (+4: directory retrieve/3)
        # txtstrct (2026-12-08): its 11 rows (test_totals), artefact +11
        # KNOV (2026-12-09): its 16 rows and 18 changes (test_totals):
        # machine -15 (blt 81), artefact +27, run +4
        # Utter (2026-12-09): its 328 rows and 7 changes (test_totals): run
        # +266, artefact +43, simpos +16, standin +4, files +1, opcode -2
        # (blt 63)
        # Utter's less_than with an unbound operand (2026-12-09, the 69 rows
        # in test_totals): run +67, artefact -69, standin +2
        # DISC (2026-12-09): the 161 rows and 12 changes of test_totals:
        # run +138, artefact +12, standin +2, files +9
        # DISC's owner decisions (2026-12-09): the 14 rows of test_totals,
        # run +14
        # ICOTEXT (2026-12-09): the 2 rows of test_totals, run +1,
        # artefact +1
        # GRAPE (fuzclust, 2026-12-09): the 324 rows of test_totals: run
        # +282, artefact +27, simpos +16, standin -1
        # GRAPE's loopback route (2026-12-10, test_totals): run +73,
        # artefact +7, simpos +4
        # GRAPE past the title window (2026-12-10, test_totals): artefact
        # +23, run +1, standin -2
        # GOG (2026-12-10, test_totals): run +6, artefact +25, standin -21
        # (time plus/3 stood in)
        # GOG's game (2026-12-10, test_totals): run +1, artefact +4,
        # standin +3
        # PAPYRUS (2026-12-10, test_totals): run +23 (the new rows),
        # standin -114 and artefact +114 (the rows past standard_io_buffer
        # get_unparsing_operator/2, now stood in)
        # F6 fifth milestone (kl0.py's illegal_input trap; the 31 rows of
        # test_totals): artefact -> run, 31 (with GOG's game, measured on
        # the merged tree; again with PAPYRUS's)
        # EUODHILOS (2026-12-10, test_totals): artefact +1 (the new row)
        # PAPYRUS's second milestone (test_totals, merged with F6 fifth,
        # row by row against master 3f9f448b): run +12 (input_buffer/2),
        # artefact +4 (read_with_code/3)
        # the shell and debugger (2026-12-10, test_totals): run +43
        # ICOTEXT (2026-12-10, test_totals): run +1 (draw_filled_ellipse/8),
        # artefact +1 (copy/9)
        # F6 sixth milestone (the four kl0 rows, the five rows of
        # test_totals): opcode -> run 2, opcode -> artefact 3
        # F6 seventh milestone (blt f4 / f5 as blt 66 / 67, the row of
        # test_totals): artefact -> run 1
        # merged with F6 sixth+seventh (2026-12-11), re-observed on the
        # merged tree: run +3, artefact +2, opcode -5 (the F6 moves above)
        # merged with origin/master 57eeb9be (ICOTEXT) on the F6 sixth to
        # eighth branch (2026-12-11), re-observed on the merged tree: the
        # ICOTEXT rows (run +1, artefact +1) on top of the F6 categories
        # Pmacs's features (2026-12-11, test_totals): run +16 (the 6
        # success and 10 failure rows), artefact +86 (the refused rows);
        # merged with origin/master 964113cd: master's categories plus these
        # CAL in ESP (test_totals' 17 new and 4 changed rows): run +13,
        # artefact +5, files +3 (directory retrieve/3), standin -4
        # GRAPE past the average tree (2026-12-12, test_totals' 8 new rows):
        # artefact +8 (the refused rows)
        # GRAPE past the fuzzy clustering (test_totals' 12 new rows): run +12
        # F6-18 (test_totals' two rows, refused -> failure): artefact -2,
        # run +2
        # Pmacs's kana-kanji conversion (test_totals' 2 new rows): artefact +2
        # The CAL debugger (test_totals' 1 new row): artefact +1
        # window clean-up milestone (test_totals' 4 new rows): run +4
        # live fault (g) (test_totals' 2 new rows): run +2
        # CIL follow-ups (test_totals' 15 new rows): run +12, artefact +3
        # The performance meter (test_totals' 4 new rows): run +3, artefact +1
        # Kappa-II (test_totals' 2 rows, opcode -> failure): opcode -2, run +2
        # HARDCOPY (test_totals' 3 new rows): run +3
        # PIMOS applications (test_totals' 9 new rows): run +6, artefact +2,
        # standin +1
        # examds (test_totals' 58 new rows): run +56, artefact +2
        # MENDELS (test_totals' 11 new rows): run +11
        # the linked applications (test_totals' 110 new and 2 changed rows)
        # Co-HLEX (test_totals' 3 new rows here): run +3
        # cbcdss (test_totals' 100 new rows: run +93, artefact +7), and 19
        # rows refused -> run: set_superior/2's clause for the screen (12
        # succeed), change_item/3's attribute list (7 fail); get_title/2 +6
        # (alone; beside the above, the 67 new and 17 changed rows)
        # F6 seventeenth (2026-12-26, test_totals' 30 rows refused -> step
        # limit, the kernel's new): artefact +4, files -4
        # ICOTEXT past LAX (test_totals' 4 new rows): artefact +4
        # TXTSTRCT (test_totals' 15 new rows): run +13, artefact +2
        # F6 eighteenth (2026-12-27, F6-40's 40,000 steps): both back
        # EUODHILOS's sheet of thought (test_totals' 19 new rows): run +13,
        # artefact +6
        # KWIC's editor (test_totals' 2 new rows): run +2
        # LIA-net (test_totals' 11 new and 2 changed rows): run +10,
        # artefact +2, standin -1
        # gap G1 (2026-12-27): test_totals' 10 refused rows, artefact -> run
        # TCP/IP (test_totals' 2 new rows): run +2; one row standin -> artefact
        # the printer system (test_totals' 44 new rows): run +39, artefact +5
        # The garbage collector (S13, 2026-12-27): memory_manager is now a
        # stand-in, so the one send of it no model answers is `standin`, not
        # `simpos` (the rows are the same but for that refusal's words)
        # F6-47 (test_totals' 990 rows): run +126, artefact -120, files -6
        # EUODHILOS (test_totals' 39 new rows): run +39
        self.assertEqual(dict(cats), {'run': 5885, 'artefact': 5563, 'standin': 55, 'machine': 8,
                                      'simpos': 60, 'files': 126, 'opcode': 22})
        self.assertNotIn('simpos##time:set_value/5', keys['standin'])
        self.assertNotIn('simpos##list:put_contents/2', keys['standin'])
        self.assertEqual(keys['standin'].most_common(1),
                         [('pimmcsp##csp_eyecon:graphics_refused/2', 9)])
        # the machine rows: the built-ins (no model attached in the census:
        # they refuse as before).  Step 2 had area_address/3's 10 << 28 too
        # (141 rows), which kl0's 32-bit shift_left runs since step 3
        # blt 81 (15 rows) has a handler since KNOV (2026-12-09: level/1)
        self.assertEqual(dict(keys['machine']), {'blt 72': 7, 'blt 78': 1})
        # blt e7 (csp_pes get_pe/3 @34c, 9 rows) has a handler since step 3
        # blt 63 (state_pe @114, 2 rows) has a handler since Utter (2026-12-09)
        # pmi 31 (5 rows) has a handler since the F6 sixth milestone
        self.assertEqual(dict(keys['opcode']), {'pmi 00': 22})

    def test_mixin_artefacts(self):
        # 'no method' and 'no slot' stops: the method or slot is supplied
        # by a pimmcsp class that inherits the one the census ran alone
        # (MEASURED, csp_scan.supplied)
        # (baseline 1,759 of 1,784)
        # (P5b step 2: 2,063 of 2,032; step 3, 2026-12-02: rows that stop
        # later meet more of them)
        # PAPYRUS (2026-12-10): (2,176, 2,143), the 114 rows past
        # get_unparsing_operator/2 meeting more 'no slot' / 'no method'
        # stops (80 + 6) a pimmcsp subclass supplies
        # F6 sixth milestone: (2,177, 2,144), csp_command_processor
        # command/7's new 'no method' stop
        # F6 seventeenth (2026-12-26): (2,158, 2,125), the 19 'no slot' rows
        # that reach the step limit first under the kernel's new (test_totals)
        # F6 eighteenth (2026-12-27, F6-40's 40,000 steps): (2,177, 2,144) again
        # F6-47: (2,171, 2,138), six such rows stop at a store before it
        self.assertEqual(S.supplied(self.m, self.rows), (2171, 2138))

    def test_boot_path_first_stops(self):
        # the first stop of each boot-path method run alone (directed by
        # the census's own rows; the ranking in csp_boundary.md §5)
        by = {(r[0].split('##')[1], r[2]): (r[3], r[5]) for r in self.rows}
        # (step 2: refused at stop_watch create/2; since step 3 they get
        # past init/1 and fail, the cause not traced; the whole load_kl0/2
        # runs from impl/1 in test_csp_impl.py)
        for sel in ('load_micro/2', 'load_kl0/2', 'load_kl1/2'):
            self.assertEqual(by[('csp_micro_loader', sel)], ('failure', ''))
        # (baseline: time set_value/5)
        self.assertEqual(by[('pseudo_csp_pes', 'impl/3')],
                         ('refused', 'send get_contents_with_key/2 to 0 (a slot constant)'))
        # (step 2: list put_contents/2; the census mounts no file system,
        # test_csp_impl.py does; since F6-47, 2026-12-20, it stops before
        # that, storing the census's unbound window)
        self.assertEqual(by[('pseudo_csp_pes', 'create/5')],
                         ('exception', "('illegal_input', 'an unbound variable stored in a slot win')"))
        # (step 2: stream_set create/2)
        self.assertEqual(by[('pseudo_mpsi_csp_main_program', 'go/1')],
                         ('refused', 'send simpos##date:now/2 (class class not loaded)'))
        # (P5b step 5: area is a stand-in class, its method the model's;
        # psi/test_csp_pmp.py runs create/8 with the model attached)
        self.assertEqual(by[('pseudo_multi_psi', 'create/8')],
                         ('refused', 'send simpos##area:get_common_heap_area/3 (not in the stand-in)'))


class TimeSetValue(unittest.TestCase):
    def test_set_value_count(self):
        # standin/time.esp set_value/5 (INTERPOLATED, P5b step 1): hours,
        # minutes, seconds, milliseconds (gog-kl1 LOGOUT.ESP:163) to the
        # millisecond count get_count/2 reads
        m = K.fep_machine()
        t = K.call_class_method(m, 'simpos##time', 'create', [K.Var()], limit=1)[0][0]
        self.assertTrue(any(True for _ in m.solve_send(t, 'set_value', [1, 2, 3, 4, t])))
        v = K.Var()
        self.assertTrue(any(True for _ in m.solve_send(t, 'get_count', [v, t])))
        self.assertEqual(K.resolve(v), ((1 * 60 + 2) * 60 + 3) * 1000 + 4)


class Scan(unittest.TestCase):
    s = None

    @classmethod
    def setUpClass(cls):
        cls.s = S.scan()

    def test_unnamed(self):
        c = collections.Counter(r[3] for r in self.s['unnamed'])
        # 97 before the second reading of the unnamed cells (2026-12-02):
        # blt 91, 93, c1, c3, c4 (8 cells) moved to csp_scan.MACHINE; 89
        # before P5b step 3 gave blt 18 new_atom, e7 if_bound and the table
        # cd02 rows (kl0_opcodes.tsv; 4 cells)
        # 84 since P5b step 5 continued (2026-12-03): pmi 48
        # unify_integer_word (pseudo_memory write_kl1_heap_limit/3 @200)
        # 82 since KNOV (2026-12-09): blt 52 and pmi da rows
        # (kl0_opcodes.tsv; 2 cells)
        # 72 since Utter (2026-12-09): pmi 6d (8 cells) and blt 63 (2)
        # 32 since the F6 sixth milestone (2026-12-10): pmi 31 get_vector_1
        # (32 cells), blt e5, e9, f3 (8) (kl0_opcodes.tsv)
        # 23 since CIL (2026-12-15): blt 53 complement and pmi d8
        # absolute_cut rows (kl0_opcodes.tsv, INFERENCE; 9 cells; the only
        # table change, MEASURED)
        # 20 since Kappa-II (2026-12-26): blt 7d (kl0_opcodes.tsv; 3 cells)
        # 2 since the census built-ins' kl0 rows (2026-12-31,
        # psi/readme/espc.md): pmi f4 succeed (15 cells), blt 38
        # vector_element_location (1), blt bf halt (2); left blt f1, pmi 00
        self.assertEqual(len(self.s['unnamed']), 2)
        self.assertEqual(c['pmi 31'], 0)
        self.assertEqual(c['pmi f4'], 0)
        self.assertEqual(dict(c), {'blt f1': 1, 'pmi 00': 1})

    def test_machine(self):
        c = collections.Counter(r[3] for r in self.s['machine'])
        # blt 81 (20 cells) left MACHINE with KNOV (2026-12-09): level/1
        self.assertEqual(dict(c), {'blt 72': 42, 'blt 73': 16, 'blt 78': 4, 'blt 79': 5,
                                   'blt 82': 3, 'blt 83': 2, 'blt 90': 2, 'blt 94': 6, 'blt 91': 1,
                                   'blt 93': 1, 'blt c1': 2, 'blt c3': 2, 'blt c4': 2})
        where = collections.Counter(r[0] for r in self.s['machine'] if r[3] != 'blt 81')
        self.assertEqual(dict(where), {'pseudo_memory': 42, 'pseudo_mpc': 21, 'pseudo_pe_process': 23,
                                       'csp_mpsi_data_converter': 1, 'pseudo_csp_pes': 1})

    def test_system_sends(self):
        c = collections.Counter('%s:%s' % (r[3], r[4]) for r in self.s['system'])
        self.assertEqual(len(self.s['system']), 114)
        self.assertEqual(c['simpos##memory_manager:submit/3'], 3)
        self.assertEqual(c['simpos##context:create_for_pseudo_pe_process/7'], 1)
        self.assertEqual(c['simpos##boot_process:get_instance/2'], 1)


class Held(unittest.TestCase):
    def test_pseudo_mpc_load_wcs_is_a_no_op(self):
        # csp_pes_accessor load_wcs/3 @2fb-2fc sends load_wcs/6 to the
        # PE's mpc slot; pseudo_mpc's load_wcs/6 @110 binds `normal` and
        # returns: in the pseudo machine `impl` writes no control store
        self.assertIn('load_wcs/6', sends('csp_pes_accessor', 'instance load_wcs/3'))
        self.assertEqual(cells('pseudo_mpc', 'instance load_wcs/6'),
                         [(0x110, 'pmi-atom get r4, normal'), (0x111, 'pmi f0  00 00 00')])

    def test_impl_pseudo_loads_memory(self):
        # pseudo_csp_pes impl/3 -> one_of_pe, load_kl0/2 (memory);
        # csp_pes impl/3 (the real PIM/m) -> load_micro/2 (the WCS)
        self.assertEqual(sends('pseudo_csp_pes', 'instance impl/3'), ['one_of_pe/2', 'load_kl0/2'])
        self.assertIn('load_micro/2', sends('csp_pes', 'instance impl/3'))
        self.assertIn('load_memory/3', sends('csp_micro_loader', 'local load_kl0/2'))
        self.assertEqual(sends('csp_micro_loader', 'local load_5byte_wcs/6').count('load_wcs/3'), 2)

    def test_boot_command_defaults(self):
        pool = classes()['csp_boot_command'].pool
        text = R.show_term(pool[9])
        for frag in ('impl_file, 16, "(Don\'t care on Pseudo)"', 'impl_file1, 16, "pmpsi:kl1kp.kbn"',
                     'ipl_file, 16, "kl1:pimos.kbn"', 'start_adr, 16, "20c"'):
            self.assertIn(frag, text)
        # ipl/1 loads the image through the PE's load_kl1/2, not csp_ipl
        self.assertIn('load_kl1/2', sends('csp_boot_command', 'local ipl/1'))
        self.assertEqual(sends('csp_ipl', 'instance goal/1'), ['load_classes/1'])

    def test_read_wcs_spaces(self):
        t = [x for _n, x in cells('pseudo_mpc', 'local read_wcs/4')]
        self.assertIn('pmi a7  04 68 00', t)      # A < 6800 for the memory table
        self.assertIn('pmi a7  00 4a 02', t)      # its base: word 4a02, twice indirect
        self.assertEqual([x for x in t if x.startswith('blt 72')],
                         ['blt 72  00 00 04', 'blt 72  04 00 04', 'blt 72  00 00 04', 'blt 72  01 00 01'])
        self.assertIn('integer 196608 (30000)', t)
        self.assertIn('integer 262144 (40000)', t)
        import mekbn
        self.assertEqual(mekbn.IMG2_LEN, 0x6800)   # the KL1 microprogram's size, the same bound

    def test_pseudo_pe_is_a_process(self):
        self.assertEqual(classes()['pseudo_pe_process'].t.natures[1:], ['simpos##process'])
        self.assertIn('blt 82  00 01 00', [x for _n, x in cells('pseudo_memory', 'class read_pe_word/5')])
        self.assertIn('get_pe_process_number/3', sends('pseudo_memory', 'class read_pe_word/5'))


if __name__ == '__main__':
    unittest.main()
