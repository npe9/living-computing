# GRAPE (fuzclust): the seventh SIMPOS-only application (2026-12-09)

GRAPE, knowledge acquisition support groupware with a fuzzy clustering
tool (IFS No.29, `solver-prover/simpos/fuzclust.tar.Z`, 1992), helps a
group set a problem, pick its participants and elicit, compare and
cluster their knowledge (AHP, fuzzy matrices, trees). It runs on
SIMPOS 7.1 on PSI-II. README 2: "While this can be run without network,
you need to connect PSI with Ethernet with TCP/IP to use the groupware
functions."

- Code: `psi/fuzclust.py` (compile, install, run, report); the stand-ins
  in `psi/standin/`.
- Test: `psi/test_fuzclust.py`; injections
  `tools/injections/fuzclust.json`.
- The archive is read in memory only. Nothing from it is in the
  repository; the test pins ASCII fragments and counts.

Labels as in `tools/agent_rules.md`.

## Verdict

**RUNS-NO-ORACLE from README 5's start ("GRAPE system" in the system
menu) through the problem setting and the choice of participants. With
the owner's OURS datagram loopback (2026-12-10, open item 1 option (b)):
the 単数 (single) route STOPS at its first send, to an empty party; the
one-PSI party (複数 with this node) starts the participant, which gets
the problem through the loopback and opens its main window, the
knowledge tree and the input window; an object typed there is drawn as
a node of the tree (open decision 2, option (b), 2026-12-10). With the
input the held screens name (`end`, `yes`, then the confirm, clustering
and range menus), the participant reports fuzzy_clustering(20) to the
coordinator. Its syncronizer's get_atom_string/3 on that structure
fails (owner decision 4, 2026-12-10), the loop goes on, and the data
manager STOPS sending create_average_tree/3 to #average_tree, a class
no held GRAPE member defines.**

- **Compile.** Every source under src/ (INSTALL 2.2 "Catalogue> *.*")
  goes into package user: 79 classes. Nothing is dropped, failed or
  replaced. Three slots have an initial value that is not a constant:
  each is refused and left 0 (espc's rule). None is on the route. (Six
  float slots, such as tree_window's `level := 0.0`, were refused too
  until 2026-12-10: see "Past the title window".)
- **Install** (INSTALL 2, HELD):
  - The fonts grape.font, grape_16.font and grape_28.font, and
    grape.icon, are placed in >sys>font.
  - The held .font files have the 32-bit layout that psi/kanji_font.py
    already decodes (gap G9). The device model reads f822, so
    `fuzclust.f822_of` converts each one. OURS: the layout only; every
    record and dot is the held file's, and あ and 亜 read the same as
    kanji_font's decoder (test_f822_of).
  - The menu item `{ "GRAPE system", grape_system }` and the define
    `"me"` are install/login.com's (HELD lines, OURS places).
  - The TCP/IP ports (2.3): not done.
- **The session** (`psi/fuzclust.py run`, screens below):
  1. "GRAPE system". The initiator asks network_login_user for the
     users logged in. With no network the list is empty, so the
     "cordinator" menu (a standard_scrolling_menu) holds "me" alone
     (init.ctl:40-42).
  2. "me". This node is the coordinator, so the environment getter
     runs here (init.ctl:48-51). It opens the message window and the
     problem menu: 新規 (new), 更新 (renew), 終了 (exit). The windows
     use grape_16.font, loaded in grape_font's class slots.
  3. 新規. The problem window (a pmacs_window in word-processor mode)
     asks for the problem.
  4. A problem typed: "lunch" (OURS text).
  5. The participant menu 参加者決定 (the held `mato`, an on/off
     menu): 単数 (single), then 実行 (do it).
- **The stop before the loopback (2026-12-09).** `simpos: send
  simpos##ndatagram:get_dgm_port/3 (class class not loaded)`, at
  user##ndatagram_debug @1c under grape_port and ctl_sender. GRAPE opens
  datagram ports even for one participant: the coordinator talks to its
  own node through the network.
  - ndatagram and sdatagram are SIMPOS network classes. None is held or
    printed.
  - README 5's notes say the TCP/IP port is occupied and that the network
    sometimes needs a reset. So the real system did use the network
    here, even for one participant.

## The loopback and the two routes (2026-12-10)

The owner chose option (b) (2026-12-09): an OURS loopback stand-in
for the datagram classes. A datagram sent to an address is delivered to
the port of that address on this same PSI.
- `psi/standin/sdatagram.esp` and `ndatagram.esp` (package simpos). The
  selectors and the sixteen slot names are USAGE (portslot.grape:49-105,
  ctl.grape, rcver.grape, sender.grape). Every body is OURS: one
  mailbox (a simpos stream) per address; a datagram is a copy of the
  buffer's send data, with its size in bytes and the sender's address.
  receive_dgm/4 waits on its own address's mailbox.
- `network_listener_buffer.esp`: data_buffer/2, set_send_data_size/2 and
  convert/7 (INFERENCE: the buffer string First elements of Second
  bits; the sizes in bytes, from GRAPE's `Count*2` and `R_size/2`), and
  the OURS send_data/3 and set_received_data/3 the loopback uses.

**Route 1, 単数 (`psi/fuzclust.py run`).** The held decide_par.ctl:35-36
gives 単数 the party `[]` and `network` `single` (the slot is never read
again). The coordinator's control ports open through the loopback
(`psi::ctlsender`, `psi::ctlrcver`), invoke_party starts no participant
(ctl.grape:82-95), and the first send to the party is a send to `[]`
(ctl.grape:294-305). ndatagram_debug's list clause does not take `[]`
(portslot.grape:95-98), so it is sdatagram's.
- **The stop.** `simpos: send user##ndatagram_debug:sdatagram_empty_
  destination_unwitnessed/1`, at simpos##sdatagram @6b under
  grape_system. What sdatagram did with `[]` is UNKNOWN, so the
  loopback refuses it loudly. Doing nothing would not help: no
  participant exists, and controll/3 would loop under its `repeat`.
- **Finding.** In the held code 単数 starts no participant, so it is not
  the one-user route. The one-PSI route is 複数 with this node's own item.

**Route 2, 複数 with this node (`psi/fuzclust.py run --route self`).**
After 複数 and 実行, the participant menu (a multiple_select_scrolling_
menu) lists this node ("psi :", set_menu_user/4's `[]` clause). The
session turns it on and picks 実行: the party is `["psi"]`.
1. The coordinator starts my_participant in a process on this PSI
   (ctl.grape:82-90, no net_spawn). That process starts the cliant,
   syncronizer, data_mnger and receiver.
2. Four ports open: `psi::ctlsender`, `psi::ctlrcver`, `psi::sender`,
   `psi::rcver`.
3. The participant reports "init" to the coordinator. The coordinator
   sends the party, the problem ("lunch") and `command(get_object)`.
   The receiver decodes each one and puts it on the cliant's message
   port (GRAPE's msgport over a stream_set).
4. The cliant opens its main window. The wait message
   (しばらくお待ちください!!) is drawn.
- **The stop (until 2026-12-10).** `simpos: send simpos##standard_io_
  window:not_stood_in/2` (set_superior_of_a_drawn_window), at
  standard_io_window @23a under cliant. main_window's title window
  (window.net:95-105) is drawn on in its slot initialiser, before it has
  a superior; window.net:51 then gives it the labeled superior window.
  Moving a drawn window's graphics into a superior was not stood in.
  Open decision 2 chose option (b): see the next section.

## Past the title window (2026-12-10, open decision 2 option (b))

`psi/fuzclust.py run --route self` now goes on to the knowledge tree and
one object typed. What each step needed, in the order the run met it:

1. **The title window** (OURS, option (b)). A standard_io_window drawn on
   before it is shown draws into a surface (window_pane create_surface/5).
   It now keeps each line, rectangle, filled rectangle and string drawn
   there (as_graphics.esp's drawing form). Given a superior, it frees the
   surface, makes its inferior form and hands it those drawings, which
   the form draws when it is drawn, as it already did for text. If
   anything else was drawn on the surface, it is refused as before.
   fuzclust_9 shows the main window: the title "題名 : lunch" in its box,
   the message window inside, the input window below.
2. **A process's entry** (OURS). help.grape:13-18 system_control:create/2
   makes its program with :new and activates a process on it. Its caller
   (cliant.grape start_ctl/3) then fails back (`cut_and_fail`), which
   unbound the variable the entry vector {Program, invoke} held, and the
   dispatcher sent invoke/1 to an unbound receiver. as_program
   entry_of_invoke/2 now stores Program's value (set_vector_element/3).
3. **labeled_superior_window reads clicks.** help.grape:44-47 reads
   `read_click_with_position/4` on main_window's superior: as_mouse_input
   added to its natures (INFERENCE, USAGE).
4. **A bare font name.** tool.graph:43 `:create(#font,"kanji_16",F)`; the
   same program names `"font:kanji_16.font"` (tool.graph:118). A bare
   name is now looked up as `font:Name.font` (INFERENCE). Before, the
   font's create failed, so tree_window's slot initialiser failed, so
   data_mnger's create_graph/1 failed silently and later sent put_msg/2
   to the slot to_tree_window, still 0.
5. **process wait/1 and post/1** (INFERENCE; USAGE menu.graph:50-51,
   tool.graph:713-719; the held pimmcsp yield_trap_handler sends wait/1
   too, test_csp). The menu process puts its window on a stream, then
   waits; its creator posts it. wait/1 takes a post already made or
   suspends with the reason `post` (the printed suspend/2); post/1
   resumes it (the printed resume/2) or counts.
6. **window_without_label** (INFERENCE composition: essential_window's
   mixins without labeled_sash; IPSJ 122601 §4.1 PRINTED that it is a
   composite). tool.graph:770-773, the graph tool's editor window.
7. **read_with_click/3, /4** on a menu (as_mouse_input; USAGE window.md
   §2.7, menu.graph:121): the next input's code and button.
8. **search_table** (create/2, get_table/3; INFERENCE, bodies OURS):
   get_obj.grape:31-33. The character table get_table/3 gives is the
   instance itself; nothing reads it but string_search.
   **The knowledge tree is drawn** (fuzclust_9, right): its menu (the
   problem, 選択 整画 木 枝 葉) and the empty tree. The input window asks
   「lunch」について考えます。仮説あるいは対象を挙げてください。 and waits.
9. **An object typed** (the stage `object`, OURS text "rice").
   - editor_text_buffer string_search/3 (INFERENCE; USAGE
     get_obj.grape:138-147, cal-esp dedit.esp:579-609; body OURS): the
     codes searched for from the point, the point just after them; not
     found, it fails.
   - pmacs_window putc/2 keeps the end of the output, as written/2 does,
     so getl/2 after `:putc(IWIN,#">")` reads "rice", not ">rice".
   - espc: a float slot value is a template constant (`('flt', word)`,
     as utter's held templates hold one). tool.graph:74 `level := 0.0`
     was refused and left 0; draw.graph's check_set_X/2 then stored that
     integer 0 as smallestX, and detect_scaleX/2's float subtraction
     stopped.
   - **The result** (fuzclust_10): "rice" drawn as a node box in the
     knowledge tree, beside the small boxes of the empty nodes
     tool.graph:487-497 makes first; the input window
     shows `>rice` and the next `>`.
10. **The end of the object phase** (2026-12-10, scripted input as in
    MENDELS: only what the held screens name). The message window's help
    lists `end :終了したい時。` (dispmsg.grape:21, drawn in fuzclust_9),
    so `end` is typed. get_obj.grape:62-65 asks 以上でよろしいですか?
    (yes/no), and `yes` is typed (fuzclust_11). The participant sends
    obj/end, and the confirm menu (cliant.grape:219-235) offers the next
    state, クラスタリング, with その他 (fuzclust_12). The 保存 item, a
    no_select item with an unbound code, goes with delete_item(MENU,obj)
    by unification. Then the clustering menu's 類以度クラスタリング
    (fuzclust_13) and the range menu's いいえ (fuzclust_14), so the
    report is fuzzy_clustering(20) (cliant.grape:245-266). Nothing new
    was stood in for these steps; the clicks are OURS positions.
    - **Where it stopped until owner decision 4** (fuzclust_15):
      `built-in: symbolizer get_atom_string/3 on {fuzzy_clustering,20}`,
      at user##syncronizer @151. syncer.grape:103-107
      rewrite_state_menu/2's first clause (`fuzzy_clustering(R)`,
      set_title) has no cut. send/4's `cut_and_fail` (:123-125)
      backtracks into the second clause, which asks get_atom_string/3 of
      the structure. The held program goes on only if that fails.
    - **Where it stops now** (2026-12-10, decision 4 taken: kl0.py's
      get_atom_string/3 fails on a structure, as on a string or an
      integer, INFERENCE): `simpos: send
      simpos##average_tree:create_average_tree/3 (class class not
      loaded)`, at user##data_mnger @90c (@934, @be, its goal/1).
      datamng.grape:508 make_average_tree/1 sends
      `:create_average_tree(#average_tree,"average",AverageTree)`; no
      held member defines class average_tree (the other mentions are
      datamng.grape:181, a comment, and tool.graph's
      average_tree_message/2), so the name resolves to SIMPOS. Not gone
      further. The screens are unchanged (the pinned dots).
- **Where it stopped before the object phase's end.** `would suspend: no process is ready`: every GRAPE
  process waits for input (the cliant at getl/2 for the next object, the
  tree window and its menu process on their streams, system_control on
  a click). That is the session waiting for the user, not a failure. The
  next steps in the held flow: more objects, then `end` (the delete menu
  and the 以上でよろしいですか? confirmation, get_obj.grape:62-66), which
  sends the objects to the coordinator; the clustering phase after that
  is not reached.

## Classes and rules added (labels)

Stand-in classes (`psi/standin/`, package simpos):

| class | label | basis |
|---|---|---|
| network_login_user | login_user_list/3 INFERENCE (USAGE; the empty list OURS: one PSI, no network) | init.ctl:31-46, decide_par.ctl:121, send.mes:102 |
| standard_scrolling_menu | INFERENCE (composition: essential_scrolling_menu) | init.ctl:33-37; IPSJ 122601 §4.1 names it (PRINTED) |
| multiple_select_scrolling_menu | INFERENCE (composition: essential_scrolling_menu); item_clicked/3 the multiple-select policy INFERENCE (2026-12-10: pick_up toggles, do_it gives the ids on, abort gives `abort`); enable_menu_help_click/1, set_help_font/2 INFERENCE (nothing) | g_menu_par.ctl:52-66, decide_par.ctl:38-147, cliant.grape:354 |
| sdatagram, ndatagram | OURS (the loopback, owner decision 2026-12-09; selectors and slots USAGE); send_dgm/3 to `[]` UNKNOWN (refused) | portslot.grape:49-105, ctl.grape, rcver.grape |
| labeled_superior_window | INFERENCE (composition: as standard_superior_window) | window.net:83-91 |
| standard_temporary_window | INFERENCE (composition: essential_window's natures on temporary_window) | window.net:66-70, matrix.clu:32-36 |
| window_without_label | INFERENCE (composition: essential_window's natures without labeled_sash; IPSJ 122601 §4.1 PRINTED a composite), 2026-12-10 | tool.graph:770-773 |
| search_table | INFERENCE (create/2, get_table/3 USAGE; the table the instance itself, OURS), 2026-12-10 | get_obj.grape:31-33; cal-esp dedit.esp:33, 515 |

Methods and rules:
- essential_scrolling_menu read/2: the item_id of the next item chosen.
  INFERENCE (USAGE decide_pro.ctl:21-24; standard_menu's body).
- basic_window set_border_width/2 (and the border_width slot behind the
  insets): RECONSTRUCTED-FROM-MANUAL (TM-125 p15, default 2 dots).
  standard_io_window set_border_width/2: the same, handed to its
  inferior form.
- standard_io_window putf/3 and putf/2: the formatted text at the cursor,
  as pmacs_window's. INFERENCE (USAGE decide_pro.ctl:17-19).
- standard_editor word_processor_mode/2: the mode is kept and changes
  nothing. INFERENCE (the held comment "warpro-mode on(0),off(1)"; the
  body OURS).
- network_listener_buffer data_buffer/2, set_send_data_size/2, convert/7
  INFERENCE; send_data/3, set_received_data/3 OURS (2026-12-10).
- stream_set get/2 (GRAPE's msgport): INTERPOLATED from the printed
  stream get/2. The process is hooked on every stream's waiting queue
  and suspended once. When it resumes it leaves the other queues
  (waiting_queue remove_frame/2, OURS) and takes the object.
- basic_window: the create option size(ch(C), ch(R)) is C characters by
  R lines of the window's font (TM-125 p14 PRINTED-INTERFACE). The
  sizes in dots are worked out when the window is sized, so a later
  font(F) option counts; rows are Ch+2 high, as in a menu (OURS).
- as_menu item_at/4: item_clicked/3's hit test, made its own method
  (OURS, behaviour unchanged).
- as_graphics background/2 (`black|white`): when the colour changes,
  the inside is inverted. INFERENCE (USAGE window.net:132-135; the
  inversion OURS).
- 2026-12-10 (open decision 2 and on; "Past the title window" above):
  standard_io_window set_superior/2 of a window drawn on a surface
  (OURS); as_program entry_of_invoke/2 keeps the value (OURS);
  labeled_superior_window + as_mouse_input (INFERENCE); font create/3's
  bare name in font: (INFERENCE); process wait/1, post/1 (INFERENCE);
  as_mouse_input read_with_click/3, /4 (RECONSTRUCTED-FROM-MANUAL,
  window.md §2.7 USAGE); editor_text_buffer string_search/3 (INFERENCE);
  pmacs_window putc/2 keeps the output's end (OURS); espc float slot
  constants (OURS form).
- kl0: a slot's initialisation runs on a sub-machine, which now shares
  the machine's screen device (`share_device`, OURS). grape_font's class
  slots `font := F :- :create(#font, ...)` load their fonts there, and
  the ids must be the main screen's (test_slot_font_on_screen). Before,
  the first glyph drawn in them failed (winfb BADFONT).

## Open decisions

1. **The datagram ports.** DECIDED 2026-12-09, option (b): the OURS
   loopback, carried out 2026-12-10 (above).
2. **A drawn window given a superior.** DECIDED 2026-12-10, option (b):
   standard_io_window keeps what a window not yet shown has drawn and
   draws it again in its inferior form (OURS), carried out 2026-12-10.
3. **The font of the message window's text** (open, look only). The
   message window's help lines and the title's 〓〓 draw as boxes (no
   glyph found): the help text is set in the default font before the
   window has an inner form (as noted under Screens); why 〓〓 in
   grape_font's font2 has none was not examined. Options: (a) leave it
   (recommended: it changes no behaviour); (b) hand set_font/2 to a
   form made later.
4. **get_atom_string/3 given a structure.** DECIDED 2026-12-10, option
   (a): it fails, as on a string or an integer (INFERENCE from HELD
   syncer.grape:103-107, whose loop goes on only if it fails); done in
   kl0.py `symbolizer_get_atom_string` (a vector; an object, a list cell
   or a float is still refused). The self route's new stop is above;
   kl1graph's pinned stop moved with it (psi/readme/kl1graph.md).

## Screens

`docs/simpos/screens/fuzclust_N_*.png` (`psi/fuzclust.py run --png DIR`):
1. `fuzclust_1_menu`: the system menu with "GRAPE system";
2. `fuzclust_2_grape`: the cordinator menu, "me";
3. `fuzclust_3_me`: the message window and the problem menu;
4. `fuzclust_4_new`: 新規, the problem window's question;
5. `fuzclust_5_problem`: the participant menu;
6. `fuzclust_6_single`: 単数 and 実行; the windows taken down, the stop.

Route 2 (`--route self`; its first five screens are 1-5):
7. `fuzclust_7_multi`: 複数 and 実行, the participant menu with "psi :";
8. `fuzclust_8_own`: "psi :" turned on (drawn reversed);
9. `fuzclust_9_do_it`: 実行; the participant's main window (the title
   "題名 : lunch", the message window), the knowledge tree window with
   its menu, and the input window's question;
10. `fuzclust_10_object`: "rice" typed: its node drawn in the tree.
11. `fuzclust_11_end`: `end` typed; 以上でよろしいですか? (yes/no);
12. `fuzclust_12_yes`: `yes`; the input window closed, the confirm menu
    (クラスタリング, その他);
13. `fuzclust_13_cluster`: the clustering menu (類以度クラスタリング, 終了);
14. `fuzclust_14_fuzzy`: the range menu レンジ設定 (はい, いいえ);
15. `fuzclust_15_range`: いいえ; the menu closed, the stop.

The message window's own text is in the default font where it was set
to grape_16 before the window had an inner form. That is OURS look and
was not changed here.

## Injections

`tools/injections/fuzclust.json`, OBSERVED 2026-12-10 (`python3
tools/inject_run.py tools/injections/fuzclust.json`), each caught as
listed there (S = test_route, R = test_self_route); 30 injections, all
caught as documented:

| injection | caught by |
|---|---|
| login_user_list_missing | test_login_user_list, S, R |
| font_not_converted | test_slot_font_on_screen, S, R |
| sub_machine_own_device | test_slot_font_on_screen, S, R |
| border_width_missing | S, R |
| io_putf_missing | S, R |
| scrolling_menu_read_missing | S, R |
| word_processor_mode_missing | S, R |
| loopback_sender_dropped | test_loopback, S, R |
| loopback_any_mailbox | S, R |
| loopback_size_not_kept | test_loopback, R |
| empty_destination_silent | S |
| stream_set_get_missing | R |
| multi_select_do_it_empty | R |
| size_in_characters_ignored | R |
| background_missing | R |
| help_font_missing | R |
| surface_drawings_dropped | R |
| surface_superior_refused | R |
| entry_vector_shares_variable | R |
| labeled_superior_no_mouse_input | R |
| bare_font_name_not_in_font_dir | R |
| process_wait_missing | R |
| process_post_missing | test_post_counted |
| window_without_label_missing | R |
| read_with_click_missing | R |
| search_table_get_table_missing | R |
| string_search_point_kept | test_string_search |
| string_search_missing | test_string_search, R |
| float_slot_refused | test_compile, test_float_slot, R |
| putc_output_end_not_kept | R |

Not proven: waiting_queue remove_frame/2. Planted as a no-op, no test
failed; neither route resumes a process through a stale hook.

The owner decisions of 2026-12-10 in kl0.py (decision 9, item 7, and
fuzclust's decision 4) have their own spec,
`tools/injections/kl0_owner_2026_12_10.json` (tests: test_espc.py
Language, test_gog_esp.py, test_fuzclust.py, test_kl1graph.py), run
2026-12-10 by `python3 tools/inject_run.py`: 5/5 caught as documented
(OBSERVED):

| injection | failed (OBSERVED) |
|---|---|
| objects_unordered (two objects refused again) | test_compare_floats, test_score_route |
| objects_reverse_order (later object first) | test_compare_floats (the score route stops in the same place either way) |
| atom_string_structure_refused | test_replay (kl1graph), test_self_route (fuzclust) |
| refused_primary_silent (the refused primary left out) | test_refused_primary_loud |
| all_refused_as_no_method | test_refused_primary_loud |
