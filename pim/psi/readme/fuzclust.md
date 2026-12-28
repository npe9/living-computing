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
- Tests: `psi/test_fuzclust.py` (injections
  `tools/injections/fuzclust.json`) and, for the later phases,
  `psi/test_grape.py` (`tools/injections/grape.json`).
- The archive is read in memory only. Nothing from it is in the
  repository; the test pins ASCII fragments and counts.

Labels as in `tools/agent_rules.md`.

## Verdict

**RUNS-MATCHES for the clustering, its trees and the AHP weights (since
2026-12-28, the reports' figures: "The printed examples"); the session as a
whole RUNS-NO-ORACLE.** **RUNS-NO-ORACLE from README 5's start ("GRAPE system" in the system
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
manager makes the average tree with the GRAPE-local class average_tree
(INTERPOLATED, 2026-12-12). With three objects typed, the similarity
matrix opens; a similarity entered with its meter (0.5) is drawn and
sent, and the data manager sends new/2 to #fuzzy_clustering, the fuzzy
clustering itself, a class no held member defines; since owner decision
5 (2026-12-12) it is GRAPE-local, RECONSTRUCTED-FROM-MANUAL (the
alpha-cuts of the max-min transitive similarity relation, Zadeh 1971, as
GRAPE's authors cite it), and the knowledge tree is drawn from it. A
second similarity, the matrix's 終了 and yes, and the next state 類似属性
make the average tree (through fuzzy/4 again). Until 2026-12-26 the
route stopped there, at make_oyako_relation/2, which no held member
defines. Since then (owner decision 11 (a)) the lost messages and the
lost class ahp are reconstructed, GRAPE-local and INTERPOLATED, and
`psi/fuzclust.py run --route whole` goes through every phase of README
1's flowchart, similar attributes, attributes, the Extended ISM and AHP,
to the objective decision tree with its weights, and 終了, after which
every GRAPE process has ended: "The later phases".**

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

## The printed examples (2026-12-28)

GRAPE's own reports are on disk since 2026-12-28 (all twelve; page images
read). They print its method, its screens and numbers; `psi/test_grape_
printed.py` runs the held code and our `fuzzy/4` on them.

| printed | run | label |
|---|---|---|
| TR-795 Fig. 1 (PDF p.10, folio 9): a 5 x 5 matrix and its tree, levels 0.2, 0.6, 0.8, 1.0 | `fuzzy/4`, held sh_tree.clu | RUNS-MATCHES |
| TR-795 Fig. 4 (p.13, folio 12), a screen: four machines, the user's, the other's and the average tree | held tree.tree, sh_tree.clu, sketch.graph, draw.graph on `fuzzy/4`: objects left to right, forks' levels, level marks | RUNS-MATCHES |
| TM-860 Appendix B (p.11, folio 10): merging two matrices | held matrix.tree against the printed steps, 40 random pairs; Theorems 1 and 2 | RUNS-MATCHES |
| TM-997 Fig. 13 (p.20, folio 19): weights 0.527, 0.139, 0.332, 整合値 0.026 | held matrix.comp | RUNS-MATCHES |
| TM-997 Fig. 12 (p.19, folio 18): a pair filled by Harker's method, *0.85 and *1.16; 0.109, 0.763, 0.127 | held matrix.comp; harker.comp's change of the matrix is local, so written out in the test | RUNS-MATCHES |

**What they corrected.**

- `fuzzy/4`'s last level. It was always the objects one by one. The printed
  last level is the 1.0 cut: objects alike 1.0 are "equivalent" (TR-795
  p.9, folio 8) and stay in one cluster (1 and 3 in Fig. 1).
- The order of a level's clusters. The first object is the tree's
  **leftmost** (Fig. 4). Ours was mirrored: the held sketch lays a level out
  from the right, so the list starts at the right. Every tree screen from
  fuzclust_20 on is re-rendered. The route's clicks now give 4 to 1 for
  noodles over rice, and for the fork over bread.
- The help item of the tree windows' menus is the GRAPE mark, not `{` (TM-997
  Figs. 12-14, TR-795 Figs. 4, 7). grape_16 holds it at 0x237b (HELD
  glyph; that the archive's `{` is that code: DERIVED). Screens from
  fuzclust_9 on.
- Open decision 9 (the 0.0 level) is settled: Fig. 1 has a level at each
  value, and Fig. 4's trees have one root where the empty cells are 0
  ("supposing the undetermined elements as 0", TR-795 folio 8).

**Seen in the figures, not changed.** Window titles are white on black (ours
black on white, as `pmonitor.md` notes for every window); the menus centre
their items; the tree window's menu reverses 木, 枝, 葉 one by one, with
gaps (ours one black run). These are the shared window stand-ins'.

**Confirmed.** The group's similarities are merged by the arithmetic mean
and the AHP comparisons by the geometric one (TM-997 PDF p.3-4, folios 2-3),
as the held matrix.tree and mat_ave.tree do.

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
  destination_unwitnessed/1`, at simpos##sdatagram @6e under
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
      average_tree_message/2), so the name resolves to SIMPOS. Taken
      past on 2026-12-12: see "Past the average tree".
- **Where it stopped before the object phase's end.** `would suspend: no process is ready`: every GRAPE
  process waits for input (the cliant at getl/2 for the next object, the
  tree window and its menu process on their streams, system_control on
  a click). That is the session waiting for the user, not a failure. The
  next steps in the held flow: more objects, then `end` (the delete menu
  and the 以上でよろしいですか? confirmation, get_obj.grape:62-66), which
  sends the objects to the coordinator; the clustering phase after that
  is not reached.

## Past the average tree (2026-12-12)

Owner decisions under "do recommended": build class average_tree from
held evidence, or reconstruct it minimal and INTERPOLATED, GRAPE-local;
and the owner rule "Fonts" (tools/agent_rules.md, 2026-12-12), which
reverses open decision 3: no boxes.

1. **The search for average_tree** (by content, 2026-12-12). Every member
   of the 78 held IFS `.tar.Z` archives (8,642 members, decompressed in
   memory by ref/pimm/ifs_sweep.py) and of the 277 `.tar.gz` and 3 `.zip`
   archives under docs/nonlocal (24,609 members) was searched for
   `average_tree`: only GRAPE's datamng.grape (7 hits) and tool.graph (3)
   name it. Both Manifests list only held members. The census
   (docs/simpos/required/classes.tsv) has it in GRAPE alone, tier
   D:one-program-unconfirmed, named by no compiled SIMPOS package. The
   SIMPOS manuals' text, the listings and docs/named_not_held.md do not
   name it. So it is GRAPE's own lost class, not SIMPOS's.
2. **Class average_tree, INTERPOLATED** (`psi/fuzclust.py`
   AVERAGE_TREE, compiled into package user apart from the held 79,
   `ours_classes()`; the held compile binds `#average_tree` to it). Its
   every use is a message that class tree (tree.tree) or tree's nature
   matrix (matrix.tree) defines, in the clause pattern GRAPE uses for a
   tree:
   - datamng.grape:507-510 make_tree/4's `[]` clause:
     create_average_tree/3, then init_matrix/2 (matrix.tree:37), as
     :511-513 sends create_tree/3 (tree.tree:16) and init_matrix/2 to
     #tree;
   - datamng.grape:309-320, :88-99, :109-112: average_matrix/3,
     create_total_matrix/4, set_matrix/2 (matrix.tree:24-34),
     make_tree/3, get_tree/3, display_window/1, del_display_window/1
     (tree.tree:41-59); the commented first version :178-193 the same;
   - tool.graph:317, 780-785 average_tree_message/2: only the window
     "平均木作成中", no message to the class.
   So: `nature tree`, and create_average_tree/3 is create_tree/3 (the
   psinode "average", the key datamng.grape:83-110 tests). Not
   reconstructed: what the later phases send to it (make_oyako_relation/2,
   make_node_tree/2, get_window_node/3, get_name_tree/2,
   get_same_att_index_contents/2, get_att_index_contents/2,
   get_fork_node_id/2, init_priority/1, write_priority/2; the slots
   ko_index, datamng.grape:286, and id_priority_list, :524). No held
   definition exists; each fails loud (no method).
3. **More objects** ("noodles", "bread", OURS texts): the held flow reads
   one a line until `end` (get_obj.grape). "noodles" is drawn "noodle" in
   its node box (the box's width; not examined).
4. **The similarity matrix** (matrix.clu:57-136, fuzclust_17):
   - its read_click_with_position/4 on my_superior_window (window.net:
     11-18, superior_window with with_icon): superior_window takes
     as_mouse_input (INFERENCE, USAGE; the census lists
     read_click_with_position/5 under superior_window too);
   - the cell of rice and noodles (fuzclust_18) opens the meter
     (input_mat.clu:23-83), a standard_popup_window (new stand-in,
     INFERENCE composition: standard_temporary_window's natures with
     popup_window), titled 『rice』と『noodles』の類似度は?;
   - a click half way along its bar (fuzclust_19) is 0.5 (x_data/4,
     :204-208); its do_it (fuzclust_20) draws "0.5" in both cells:
     symbolizer get_number_string/3 of a float (INFERENCE form: the plain
     decimal, six places, trailing zeros dropped, one kept);
   - the sender writes the data with putt/2: a float in the ESP manual's
     notation `integer.decimal^exponent` (PRINTED, ESPtex program-e.tex:
     256-258, as psi/esp_reader.py reads it), the fewest digits that read
     back as the same word (OURS);
   - **the stop**: `simpos: send simpos##fuzzy_clustering:new/2 (class
     class not loaded)`, at user##tree @74 under user##data_mnger @78d.
     set_cluster/3 (datamng.grape:429-436) remakes this participant's
     tree on each value set: tree.tree:65-72 make_tree/4 sends new/2 to
     #fuzzy_clustering and fuzzy/4 to it. The same search finds no
     definition of fuzzy_clustering or fuzzy/4 in any held archive (the
     census: GRAPE alone, tier D). This is the fuzzy clustering itself:
     FINDING, open decision 5.
   - RUNS-NO-ORACLE: no held figure shows GRAPE's screens.
5. **Fonts (owner rule, 2026-12-12): two boxes removed.**
   - *The GRAPE mark.* window.net:104 (and sh_window.net:53,
     matrix.clu:126, 959) draws `"\xa0\xa0"` in grape_font's font2, the
     held grape_28.font. esplex read the two bytes as 〓〓 (0x222E twice),
     which grape_28 lacks: two boxes. The bytes are one character, the
     PSI code 0x2020 written as EUC writes a JIS pair; grape_28 holds a
     record for 0x2020 (INFERENCE, corroborated by the held font). The
     device's glyph index (winfb.jis_indexable, WinFbBox indexOf) has no
     row 0x20, so `fuzclust.text()` reads the pair as 0x2121 (ESC $ B !
     !), which grape_28 also holds with the same dots bit for bit (its six
     records 0, 1, 0x100, 0x101, 0x2020, 0x2121 are one mark;
     test_grape_mark). Glyph HELD (grape_28), alias OURS. One character,
     so one mark. FINDING for the window device: row 0x20 codes are not
     indexable.
   - *The message windows' text.* standard_io_window kept its create
     option font(F) and did not act on it (TM-125 Table 1 prints it).
     Now, under the OURS class-slot switch `font_options` that
     fuzclust.install turns on, it is the window's font as set_font/2
     sets it: its pane, and the inferior form made later (main_window's
     message window, window.net:106-114, given a superior at :52:
     dispmsg.grape's help lines; the coordinator's message window and
     its title, g_menu_pro.ctl:17-25, g_menu_par.ctl). The switch is
     off for other runs: taking the option everywhere moved MENDELS's
     pinned window sizes (test_mendels test_replay and test_title_shown,
     OBSERVED 2026-12-12), which is MENDELS's decision (open decision 8).
     Glyphs HELD (grape_16); psi/fonts/README.md lists the sources.

## Past the fuzzy clustering (2026-12-12, later)

Owner decisions, adopted: 5 (a) reconstruct fuzzy_clustering from the
GRAPE documents; 6 (a) draw_string's `reset` drawn opaque; 7 fix the
meter's size; 8 not GRAPE's (the font sweep's). Owner rule "Fonts": no
boxes.

1. **The sources searched for the method.** GRAPE's twelve reports
   (TR-640, TR-795, TM-820, 860, 934, 935, 982, 983, 997, 1040, 1135,
   1136; docs/named_not_held.md) were none on disk then (they are since
   2026-12-28: "The printed examples"; docs/nonlocal/tr, tm,
   lit/trtm: 400 TR/TM files, none of these numbers). README.j, INSTALL.j
   and Manifest.j add nothing on the method beyond README 1. The FGCS
   proceedings have no text layer (pdftotext finds nothing in any of the
   1,432 PDFs), so their tables of contents (the HTML indexes) were
   searched by title: FGCS'94 workshop paper `94eCSCW2.pdf` (docs/
   nonlocal/lit/fgcs/1994/FGCS94en-work3/), Kunifuji, Ueda, Tamura, Kato,
   Nagata, "Group Decision Support Systems for Creative Problem Solving",
   read from its page images:
   - p.229: GRAPE combines "ISM ..., Extended ISM[12], Fuzzy
     Clustering[13,14], and AHP";
   - p.231: module (2.2) "supports acquisition of the similarity value
     between each candidates, structuring the candidates using Fuzzy
     Clustering"; Table 1 "Fuzzy Clustering based on Similarity";
   - p.236: [13] L. A. Zadeh, "Similarity Relations and Fuzzy Ordering",
     Infor. Sciences 3 (1971) 177-200; [14] M. Shimura, "Fuzzy Sets
     Concepts in Rank-ordering Objects", J. Math. Anal. Appl. 43 (1973)
     717-733 (neither held); p.235 [5] H. Ueda and S. Kunifuji, "GRAPE:
     Knowledge acquisition support groupware ..." (Elsevier 1993, not
     held).
   Zadeh 1971's method (known, not held): a similarity relation is
   reflexive, symmetric and max-min transitive; each alpha-level set is
   an equivalence relation, and the partitions are nested, a partition
   tree. (No printed GRAPE matrix or tree was found then; since
   2026-12-28 TR-795 Figs. 1 and 4 are the oracle.)
2. **The held code agrees.** The input itself keeps the matrix a
   similarity relation: matrix.clu data_check/8 ("new suiisei check",
   推移性) sets (X,Y) and (Y,X) and fills each implied entry with the
   min (get_or_set/6), input_mat.clu refuses a value above the last one
   entered ("it's too large!!", max_value); matrix.tree
   create_total_mat/4 builds the average tree's matrix the same max-min
   way. The output's shape is held sh_tree.clu fuzzy_tree/6 (node_input/
   6, node_data_inputx/6, comp_node/3; the commented merge_and_change_
   data/2, :91-125, also takes whole partitions one a level).
3. **Class fuzzy_clustering** (`psi/fuzclust.py` FUZZY_CLUSTERING,
   compiled into package user with average_tree, `ours_classes()`; the
   held compile binds `#fuzzy_clustering` to it): fuzzy/4 makes the
   matrix symmetric (each pair's larger value) and closes it max-min
   transitively (a no-op on the held input), then gives one level per
   distinct value between two objects, 0.0 among them, from the smallest
   up, each the alpha-cut's classes, the last 1.0's (since 2026-12-28; before,
   the objects one a cluster). The
   first level is all the objects: the root (open decision 9). Objects
   keep Objlist's order with each cluster together, so no arcs cross
   (OURS). Labels: the method, the levels and the
   left-to-right order PRINTED (TR-795), the body OURS. test_fuzzy_
   clustering pins seven cases; test_grape_printed.py the printed ones.
4. **The tree** (fuzclust_20): rice and noodles under one fork, bread
   beside them under the root; the held sketch_graph lays it out.
   "noodles" is drawn "noodle": HELD behaviour, not a defect.
   draw.graph:258-269 draw_shortnode/6 cuts a name to Semi_width*2/16
   characters, and the node box is 100 dots wide (FINDING closed).
5. **On** (OURS clicks; screens 21-26): the cell of rice and bread, 0.2
   (not above the last value); the held data_check/8 fills noodles and
   bread with 0.2 (fuzclust_23, four cells); the matrix's 終了, its
   confirm menu 本当ですか? and yes (fuzclust_24, 25); the matrix is
   killed and the confirm menu offers the next state 類似属性 and その他;
   類似属性 (fuzclust_26): the coordinator sends get_same_att, the data
   manager widens the tree window (do_tree_window_bigger/1) and makes the
   average tree (make_average_tree/1: average_matrix/3 (arithmetic mean,
   README's "Arith. Mean"), create_total_matrix/4, set_matrix/2,
   make_tree/3 through fuzzy/4), drawn in the bigger window. The
   syncronizer's state window (syncer.grape:68-77) shows its title and
   "psi".
   - A click on a window that is not selected only selects it
     (coordinator.esp clicked/4), so the second cell and 終了 are clicked
     twice, as "me" is.
6. **The stop**: `no method: instance user##average_tree:
   make_oyako_relation/2 is not in the class`, at user##data_mnger @381
   (datamng.grape:202, receive_command(get_same_att)). It is the first
   of the later phases' messages to the tree (make_oyako_relation/2,
   make_node_tree/2, get_window_node/3, get_name_tree/2, ...), none
   defined in any held member ("Past the average tree" item 2): FINDING,
   open decision 11.
7. **Fixed on the screens** (GRAPE-local OURS switches that
   fuzclust.install sets, each off for the other runs; test_grape_
   switches):
   - *`reset` drawn in reverse video* (decision 10 (b), for every run
     since the window clean-up milestone, 2026-12-13; window_pane.esp
     string_op/3; was decision 6 (a), opaque, under the GRAPE switch
     `string_reset_opaque`, now gone): the matrix's title
     類似度・クラスタリング, 一つ戻る, 終了, its row and column names, the
     meter's abort, clear, do_it show, white on a black cell.
   - *The meter whole* (decision 7; basic_window.esp ch_cell/3 under
     `font_13_cells`): a ch() size in the default font counts font_13's
     PRINTED 13 x 19 cell (TM-125 p20, window.md "font_13"), not
     test_11's 11 x 14: the meter is 656 x 132, its bar, 0, 0.5 and 1,
     and the value inside (fuzclust_19).
   - *A menu grows to its items* (basic_window.esp regrow_menu/1 under
     `menu_regrow`, INFERENCE from TM-125 p7): the state window, made with
     no items, showed one letter of its title.
   - *No boxes in the default font* (windev's fallback, opt-in per device
     as KWIC's when written; since the font sweep's merge, 2026-12-12, the
     default font's ladder is on for every device: psi/fonts/README.md):
     the confirm menu's title 本当ですか? (matrix.clu:38-43; its
     `label_font(#grape_font!font)` is now taken by the temporary_menu
     stand-in, menu_pane create/9, so the title is grape_16's) and the
     status band's kanji window names (問題設定-like titles, screens 3-5)
     are drawn from kanji_16 scaled (OURS-SCALED of HELD grape_16), not
     as boxes.
8. **Not fixed, noted.**
   - FIXED (window clean-up milestone, 2026-12-13): the info window's
     label (matrix.clu: `title("infomation")`) showed only "ir":
     set_column1/3 clears name cells down to row 10
     (`set_column1([],N,...)`, held), and the clear below the matrix
     window's 280 dots fell on the info window. An inferior's clear is
     now cut at its own rectangle (as_graphics.esp `viewed/5`);
     fuzclust_17-24 re-rendered.
   - Device row 0x20 not indexable (winfb.jis_indexable, WinFbBox
     indexOf; shared): for the font sweep. GRAPE's mark stays aliased
     to 0x2121.
   - The state window's title is cut at the width of its items (TM-125
     p7 sizes a menu by its items only).

## The later phases (2026-12-26)

Owner decision 11, option (a), accepted 2026-12-26 ("do recommended").
Driven by `--route whole` (fuzclust.WHOLE); test `psi/test_grape.py`.
RUNS-NO-ORACLE: README 5 names no input and no held figure shows these
windows, so the texts, the values and the clicks are OURS; the questions,
menus and drawings are the held code's.

1. **The search.** make_oyako_relation, make_node_tree, get_name_tree,
   get_fork_node_id, init_priority: datamng.grape alone names them, as the
   content search of "Past the average tree" item 1 found for average_tree
   itself; no held definition.
2. **Class average_tree's messages** (`psi/fuzclust.py` AVERAGE_TREE;
   INTERPOLATED, the bodies OURS; each cited there). What fixes them:
   - a fork is a node with two children or more; a node with one child
     stands for the node below it. get_rui.att make_data/3 numbers the
     clusters in level order and keeps the last number of equal ones, so
     the N it sends is the deepest node's; extended_ism/1 needs a name of
     every child, which only those nodes and the objects have;
   - the name tree is fuzzy/4's own list of levels (change_data/3);
   - the index contents are put_contents_with_key/2's {Object, Id} pairs;
   - AHP is given the forks that have a sub tree (INFERENCE: struct.eism
     passes over a fork with no attribute, and get_ahp(N) needs one);
   - the priorities are composed from the root and shown as hikaku.comp
     shows a sub tree's: a hundred times, rounded.
3. **Similar attributes** (grape_27-31): for [rice, noodles], then for all
   three, a name; the held tree window opens its attribute window, marks
   the children, and draws the fork with the name.
4. **Attributes** (grape_32-39): a concept, its wanted side, the opposite.
5. **The Extended ISM** (grape_40-48): 消す / 残す (speed is quickness) and
   the dependency quickness to health. The held cyclic, trans, froms,
   uniq_list and set_package run whole on **chained pools**
   (`psi/standin/chained_*.esp`): the held code copies a list's own slots
   `first` and `last` and inserts before a tap's cell, which list.esp and
   set.esp cannot answer. Three held classes are bound to them
   (fuzclust.POOL_NATURES, OURS); the shared list and set stay.
6. **AHP** (grape_49-65). FINDING: cliant.grape:199 makes `#ahp`, a second
   class no held member defines. **Class ahp**, INTERPOLATED: the loop over
   the forks; datamng.grape, ctl.grape, subtree.tree, tool.comp and
   comp.comp hold both sides of every message it sends or takes. Then the
   held comp, set_comp, hikaku, mat_table, compare and sub_tree run: the
   table, the bar (4 to 1), the weights 0.800 and 0.200, 整合値 0.000, the
   party's mean (geometric, README 1).
7. **The objective decision tree** (grape_65_decision; since 2026-12-28, the
   first object on the left): the fork above rice and noodles 80, bread 20,
   noodles 64, rice 16: the arithmetic of the two values entered (0.8,
   0.8 x 0.8, 0.8 x 0.2).
8. **終了** (grape_66): control(end) to the party; no GRAPE process is left.
   The held code leaves its windows on the screen.
9. **Stand-in rules the phases needed** (each labelled in its file; a rule
   that would change other applications' screens is a switch or a nature
   only GRAPE has):
   - for every run: hash_index put_contents_with_key/2; list_index
     get_contents_at/3 with a bound list, remove_at/3 with a bound object,
     stick_tap/2, stick_index_tap/2 (list_index_tap.esp), create/3 with
     []; set add_contents/2, remove/2; mathematical_functions ln/3, exp/3;
     as_graphics' dotted, broken, alternate and get_point_value/4;
     as_output put_line/2; a pmacs_window taken off lets its text buffer
     go of its pane (the buffer's reset had drawn over the window under
     it);
   - GRAPE's switches (fuzclust.install): pmacs_window `font_refit` (a
     window sized in dots keeps its size when its font is set; the input
     window, 700 x 349, had grown over the status band, so screens 4 and
     9-13 are re-rendered), basic_window `right_button` (mouse#r as a
     window's input);
   - comp_window alone: with_cell_units.esp (inside units the font's cell;
     text replaces the drawing under it).

**Findings.** (a) `#ahp` is lost too (item 6). (b) Two printed defaults of
the inside units disagree (TM-125 1 dot, TM-115 p41 a character cell);
GRAPE's table needs the cell. (c) hikaku.comp reads get_point_value/4's 1
as a dot set; standard_io_window.esp's says 1 is white (open decision 14).
(d) pick_up (draw.graph) shows a node's name at the left button and takes
it at another; the middle one is the window manipulator's here, so the
right one is used.

**Not driven.** del and undel, その他 (going back to a phase), 更新, 保存
(a no_select item, held), the range menu's はい, the tree window's 選択,
整画, 木, 枝 and 葉, talk and message, the
incomplete-comparison question of harker.comp; a party of two PSIs.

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
| standard_popup_window | INFERENCE (composition: standard_temporary_window's natures with popup_window), 2026-12-12 | input_mat.clu:23-199 |
| user##average_tree (GRAPE-local, psi/fuzclust.py) | INTERPOLATED (nature tree; create_average_tree/3 = create_tree/3), 2026-12-12 | datamng.grape:88-112, 178-193, 309-320, 507-510; tree.tree; matrix.tree |
| user##fuzzy_clustering (GRAPE-local, psi/fuzclust.py) | RECONSTRUCTED-FROM-MANUAL (the method: Zadeh 1971 via FGCS'94 94eCSCW2 p.229, 231, 236); the levels and order INTERPOLATED; body OURS, 2026-12-12 | tree.tree:65-72; sh_tree.clu:33-258; matrix.clu data_check/8; README 1 |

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
- 2026-12-12 ("Past the average tree" above): superior_window +
  as_mouse_input (INFERENCE); symbolizer get_number_string/3 of a float
  (INFERENCE form); simpos_files putt/2 of a float (PRINTED notation,
  digits OURS); standard_io_window's create option font(F) as its font
  (RECONSTRUCTED-FROM-MANUAL, TM-125 Table 1) under the OURS switch
  font_options that fuzclust.install sets; the A0 A0 pair read as 0x2121 in
  fuzclust.text() (code INFERENCE, alias OURS).
- 2026-12-12 (later; "Past the fuzzy clustering" item 7), OURS scope
  switches set by fuzclust.install, off elsewhere: basic_window
  `string_reset_opaque` (window_pane.esp string_op/3, INFERENCE; gone
  2026-12-13, decision 10 (b) for every run), `font_13_cells` (ch_cell/3, the cell PRINTED), `menu_regrow`
  (regrow_menu/1, as_menu.esp regrown/1, INFERENCE); windev's fallback
  on the GRAPE device.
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
3. **The font of the message window's text.** DECIDED 2026-12-12 by the
   owner rule "Fonts" (no boxes): option (b), carried out ("Past the
   average tree" item 5): the help lines in grape_16, the title's mark
   from grape_28.
4. **get_atom_string/3 given a structure.** DECIDED 2026-12-10, option
   (a): it fails, as on a string or an integer (INFERENCE from HELD
   syncer.grape:103-107, whose loop goes on only if it fails); done in
   kl0.py `symbolizer_get_atom_string` (a vector; an object, a list cell
   or a float is still refused). The self route's new stop is above;
   kl1graph's pinned stop moved with it (psi/readme/kl1graph.md).
5. **The fuzzy clustering.** DECIDED 2026-12-12, option (a), carried out
   ("Past the fuzzy clustering"). The question as it stood: tree.tree:65-72 sends
   new/2 to #fuzzy_clustering and `:fuzzy(F, Matrix, Objlist, List)`; no
   held archive defines it. Its output List is read by sh_tree.clu
   fuzzy_tree/6 (node_input/6: one list per level, each a list of
   clusters, each a list of object names) and drawn by sketch_graph. The
   README names the method: "Fuzzy Clustering (Arith. Mean)" and
   similarities 0.0-1.0. Options: (a) reconstruct fuzzy/4, INTERPOLATED,
   as the standard fuzzy-relation clustering (max-min transitive closure
   of the similarity matrix, then its level cuts from 1.0 down, each cut
   a level of clusters), its output in the shape sh_tree.clu reads;
   (b) stop here. Recommended: (a), labelled, with the method and the
   list shape cited (sh_tree.clu, README 1), since the tree display and
   every later phase wait on it; "Arith. Mean" would then be the merge of
   the participants' matrices (average_matrix/3, held), not the
   clustering.
6. **draw_string/6 with the op `reset`.** DECIDED 2026-12-12, option
   (a), carried out under a GRAPE switch (test_espc pins the other
   reading for every other run). The question as it stood: The matrix's
   title, 終了 and 一つ戻る (matrix.clu:125-128), its row and column
   names, and the meter's abort, clear, do_it (input_mat.clu:44-46) are
   drawn with `reset` on a white window, so nothing shows; the user must
   see them to click, so on the PSI `reset` likely drew the string
   opaque (its cell cleared, the glyph set). Options: (a) take `reset`
   for draw_string as opaque drawing (INFERENCE, the shared as_graphics
   stand-in; other apps' pins to be checked); (b) leave it. Recommended:
   (a).
7. **The meter's size.** DECIDED 2026-12-12: fix it (a clipped window is
   a fidelity defect); done by font_13's printed cell under a GRAPE
   switch. The question as it stood: The meter is `size(ch(50),ch(6))` in the
   default font, but its drawings reach 106 + a line of text down and 624
   across (input_mat.clu:27-46); the default font here is the OURS
   test_11 stand-in for font_13 (not held), so the window is about 555 x
   100 and cuts the bar's labels. The click at y 228 still lands in it.
   Options: (a) leave it until a held font_13 is found; (b) size ch()
   cells by an inferred font_13 cell. Recommended: (a).
8. **standard_io_window's font(F) option for every app.** The font
   sweep's (2026-12-12); GRAPE keeps its opt-in. The question: The
   option is acted on only under the switch GRAPE sets. Taken everywhere,
   MENDELS's windows change size (their ch() sizes count the option's
   font). Options: (a) keep the switch; (b) act on it everywhere and
   re-pin MENDELS (its owner's call). Recommended: (b) after MENDELS's
   owner checks its screens, since TM-125 prints the option for every
   window.

9. **The root level** (settled 2026-12-28 by TR-795 Figs. 1 and 4: (a), keep
   it). The question as it stood: fuzzy/4 gives a level at 0.0,
   so every tree has one root holding all the objects (fuzclust_20).
   Without it, objects with no similarity above 0.0 are separate trees
   (a forest). Zadeh's partition tree has a level at every value of the
   relation, 0.0 included when it occurs; the later phases (AHP over
   fork nodes, README's "Objective Decision Tree") compare siblings
   under one fork. Options: (a) keep the 0.0 level; (b) drop it.
   Recommended: (a).
10. **The reading of `reset`** (TR-795 Fig. 4 shows the matrix's names white
    on black: PRINTED since 2026-12-28) (TAKEN (b), owner, window clean-up
    milestone 2026-12-13: reverse video for every run, the switch gone;
    window_pane.esp string_op/3). Decision 6 (a) drew
    it opaque (glyph set, its cell cleared). The held code also fits a
    second reading, reverse video (cell set, glyph cleared):
    matrix.clu set_column1/3 and set_row1/3 draw this participant's own
    objects with `reset` and the others' with the default op, which only
    differ on screen if `reset` looks different; sh_window.net:49, 53
    draws a title bar's text and mark with `reset`. Options: (a) keep
    opaque; (b) reverse video. Recommended: (b) if the owner agrees that
    the own-object distinction must show; otherwise (a). Either way the
    switch should go everywhere once test_espc's pin is re-taken.
11. **The later phases' tree messages.** DECIDED 2026-12-26, option (a),
    carried out ("The later phases"). The question as it stood: The route
    stops at make_oyako_relation/2 on the average tree; the same-attribute,
    attribute, Extended ISM and AHP phases send make_node_tree/2,
    get_window_node/3, get_name_tree/2, get_same_att_index_contents/2,
    get_att_index_contents/2, get_fork_node_id/2, init_priority/1,
    write_priority/2 and read the slots ko_index and id_priority_list;
    no held member defines them. Options: (a) reconstruct them,
    INTERPOLATED, from their call sites (datamng.grape, node.tree,
    subtree.tree, tool.graph's dmng handlers) and the FGCS'94 paper's
    module list (2.3-2.5, 3); (b) stop here. Recommended: (a), the next
    GRAPE round, under the goal rule.
    **Scoped 2026-12-26, not taken this round** (the six-app round of
    "fix all the missing pieces"; time went to Utter, DISC and GOG).
    What (a) needs, from the call sites:
    - average_tree's slots `ko_index` (a hash_index from a window node
      number to its children, read by get_contents_at/3 in
      datamng.grape:286/291 open_node_window/close_node_window) and
      `id_priority_list` (a hash_index of list_index, :524);
    - make_oyako_relation/2 and make_node_tree/2 (:202-203): the
      parent/child pairs of the average tree's fork nodes (tree.tree's
      `node` and `arc` indexes, get_tree/3), then one held `node`
      instance per fork (node.tree: oya, ko, id), indexed for
      get_window_node/3 (:101, :205 and 20 more sites);
    - get_name_tree/2, get_same_att_index_contents/2,
      get_att_index_contents/2, get_fork_node_id/2 (:124-134, the
      get_predata replies the coordinator's phases start from);
    - init_priority/1 (:236) and write_priority/2 (:493) for AHP.
    Past make_node_tree, each phase is driven by the user in the held
    node windows (tool.graph's dmng handlers). README 5 names the
    phases, but no held screen shows their input, so the clicks there
    would be OURS. Recommendation unchanged: (a), as its own GRAPE round.
12. **font_refit for every application** (open, 2026-12-26). A
    pmacs_window made with size(W, H) in dots and then given a font grows
    here (the characters are kept). TM-125 p14's size is in dots. Options:
    (a) GRAPE's switch only; (b) every run, the other applications'
    screens and pins re-taken. Recommended: (b), in a window round of its
    own that re-renders them.
13. **The right button for every application** (open, 2026-12-26). TM-125
    p18 prints the mouse codes as a window's input. Options: (a) GRAPE's
    switch only; (b) every run, with the first press of a double click held
    back until the second can no longer come. Recommended: (b), in the
    same round.
14. **get_point_value/4's sense** (open, 2026-12-26). hikaku.comp:146-159
    (HELD) reads 1 as a dot set; standard_io_window.esp takes 1 as white
    (INFERENCE from the saved images). Options: (a) leave the two; (b)
    standard_io_window to 1 = set. Recommended: (b), after its own users
    are checked: it is the only held use that shows the sense.
    **Owner, 2026-12-27 (standing answer, "do recommended"): (b).** Not made
    yet: its users are to be checked first.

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
11. `fuzclust_11_object2`, 12. `fuzclust_12_object3`: "noodles",
    "bread" (2026-12-12; the screens 11-15 of 2026-12-10 are now 13-17);
13. `fuzclust_13_end`: `end` typed; 以上でよろしいですか? (yes/no);
14. `fuzclust_14_yes`: `yes`; the input window closed, the confirm menu
    (クラスタリング, その他);
15. `fuzclust_15_cluster`: the clustering menu (類以度クラスタリング, 終了);
16. `fuzclust_16_fuzzy`: the range menu レンジ設定 (はい, いいえ);
17. `fuzclust_17_range`: いいえ; the similarity matrix, 3 x 3, 1 on the
    diagonal, its title, 一つ戻る, 終了 and names (decision 6);
18. `fuzclust_18_cell`: the meter, 『rice』と『noodles』の類似度は?, whole
    (decision 7): abort, clear, do_it, the bar, 0, 0.5, 1;
19. `fuzclust_19_similarity`: its bar filled half way, 0.5;
20. `fuzclust_20_meter_do_it`: 0.5 in the two cells; the tree from
    fuzzy/4 (2026-12-12, later);
21. `fuzclust_21_cell2`, 22. `fuzclust_22_similarity2`,
    23. `fuzclust_23_meter_do_it2`: rice and bread, 0.2; noodles and bread
    filled 0.2 by the held data_check/8;
24. `fuzclust_24_matrix_end`: 終了, 本当ですか? (yes, no);
25. `fuzclust_25_matrix_yes`: yes; the matrix gone, the next-state menu
    (類似属性, その他);
26. `fuzclust_26_same_att`: 類似属性; the average tree in the widened
    tree window, the state window "same"/"psi"; the stop.

Route 3 (`--route whole`; its first screens are 1-5 and 7-26), named
`grape_N_*.png`: 27-31 similar attributes, 32-39 attributes, 40-48 the
Extended ISM (`ism` to `ism_2b`), 49-64 AHP (`ahp` the menu and the sub
tree, `table_1`, `bar_1`, `value_1`, `weights_1`, `all_weights`; the second
fork `table_2` to `close_2`), `grape_65_decision` the objective decision
tree, `grape_66_end_all` 終了.

Since 2026-12-12 the message windows' text is in grape_16 and the title's
GRAPE mark is grape_28's (screens 3, 4, 9 on). Since 2026-12-12 (later)
the status band's window name (`問題設定`-like titles in screens 3-5) and
the confirm menu's title are drawn from kanji_16 scaled through the
GRAPE device's fallback, not as boxes; the band itself (status_band.esp,
test_11) is still the font sweep's.

## Injections

The printed examples (2026-12-28): `tools/injections/grape_printed.json`, the
table in `psi/test_grape_printed.py`'s header.
Re-run after the change, as documented: fuzclust.json's average_tree_missing
and the five fuzzy_* entries on the class, grape.json's eight on the tree
(oyako_*, ko_index_missing, object_not_named, name_tree_levels_flat,
same_att_contents_empty, forks_first_first, priority_not_composed). The rest of
the two tables was not re-run.

The later phases (2026-12-26): `tools/injections/grape.json`, 42, each
caught; the table of the observed failures is `psi/test_grape.py`'s
header. The rest of this section is `test_fuzclust.py`'s, re-run
2026-12-26: 51, 50 caught as documented, entry_vector_shares_variable not
(as since 2026-12-12).

`tools/injections/fuzclust.json`, OBSERVED 2026-12-10 (`python3
tools/inject_run.py tools/injections/fuzclust.json`), each caught as
listed there (S = test_route, R = test_self_route); 30 injections, all
caught as documented; re-run 2026-12-12 with ten more, 40 in all, and
again 2026-12-12 (later) with eleven more, 51 in all: 50 caught as
documented, entry_vector_shares_variable not (see below the table). Two
older ones are now also caught by the new tests (size_in_characters_
ignored by test_grape_switches, average_tree_missing by
test_fuzzy_clustering); fuzzy_not_symmetric was first NOT caught (the
asymmetric case's value lay above the diagonal, where the levels are
read), so a case with the value below it was added:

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
| size_in_characters_ignored | test_grape_switches, R |
| background_missing | R |
| help_font_missing | R |
| surface_drawings_dropped | R |
| surface_superior_refused | R |
| entry_vector_shares_variable | none (was R; see below) |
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
| average_tree_resolves_to_simpos (2026-12-12) | R |
| average_tree_missing | test_average_tree, test_fuzzy_clustering, R |
| grape_mark_not_aliased | test_grape_mark, R |
| font_options_off | S, R |
| font_option_dropped | test_io_window_font_option, S, R |
| superior_window_no_mouse_input | R |
| popup_window_no_mouse_input | R |
| float_number_string_missing | test_float_number_string, R |
| float_number_string_truncated | test_float_number_string |
| putt_float_refused | R |
| fuzzy_closure_dropped (2026-12-12, later) | test_fuzzy_clustering |
| fuzzy_not_symmetric | test_fuzzy_clustering |
| fuzzy_no_root | test_fuzzy_clustering, R |
| fuzzy_order_not_kept | test_fuzzy_clustering |
| fuzzy_clustering_resolves_to_simpos | test_fuzzy_clustering_bound, R |
| fuzzy_clustering_missing | test_average_tree, test_fuzzy_clustering, test_fuzzy_clustering_bound, R |
| string_reset_not_opaque | test_grape_switches, R |
| font_13_cells_off | test_grape_switches, R |
| font_13_cell_test_11 | test_grape_switches, R |
| menu_regrow_missing | test_grape_switches, R |
| default_font_fallback_off | test_grape_switches, S, R |

Re-run 2026-12-12: entry_vector_shares_variable (2026-12-10, R) is NOT
caught any more, on this branch and on a clean master aa5a06dd alike (the
self route with it planted runs as without it, OBSERVED): it was lost
before this milestone, by a change outside GRAPE (a kl0 question: the
entry vector `{Program, invoke}` no longer loses Program's binding when
start_ctl/3 fails back). Kept in the table, marked so.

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
