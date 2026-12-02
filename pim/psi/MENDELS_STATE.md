# MENDELS STATE (generated: python3 tools/state.py --write; do not edit)

Pins: psi/test_mendels.py, psi/mendels_tapes/doc.json, psi/mendels.py. Story: psi/readme/mendels_title.md "The graphic editor's create", then psi/readme/mendels_drives.md.

## Where it is
- last step done: manual.j:264 §4 (3) 《定理証明による同期部の作成（ｔｓｌフェーズ）》 [5] doit★によりTSL式をタブロー法で実行, after [4] (:263) `domain([2])` typed at `tsl>` (OURS, tsl_input.esp:497) and the keyboard loop ended by a RETURN alone (tsl_input.esp:483); the tableau run on PIMOS, then reduce.esp asks `ok?` in the MENDEL Program Adjustment window, not answered (the tape's drive, 28 actions after the picks)
- the scripted run (first 106 exchanges): manual.j:222 §4 (1) 《一般のオブジェクトの作成》 [2] 図形エディタのcreate等により，MENDELネットを作成: its first click, 図形エディタのcreateを★ (§5 :329 ...), after [1] (:221) Top Menuのbindを★
- the picks: mouse l 491 29 top_menu, mouse l 569 50 bind at exchanges [104, 105] (TOP_PICKS)
- tape: 249 exchanges (test pin 249), title RETURN at 103, picks at [104, 105], route doc
- stop: would suspend: no process is ready: <simpos##process> is suspended
- screen: docs/simpos/screens/mendels_doit.png, sha256 a1faba98e756.., 153688 dots
- PIMOS instructions to the stop: 10284955

## Next (hand-kept in tools/state.py MENDELS_NEXT)
- next: the owner's decision at manual.j:264 [5]-[6]: after doit the tableau ran on PIMOS (tableau_main, tableau.std written) and the ESP device main_reduce (reduce.esp :go/5: NFA -> DFA, renaming, Myhill-Nerode) asks `ok?` in the "MENDEL Program Adjustment" window (io_win input/2, a term ended by `.` and RETURN; its value is discarded, `:input(#reduce!msg_class,_)`); the manual names nothing typed there ([6] names the menu after the tableau, then exit; [7] "適当に★" names no item either).  Screen docs/simpos/screens/mendels_doit.png.  Done to here (the tape's drive, test_mendels_drive DOIT, 28 actions): TSL, then [4] `domain([2])` (OURS, the owner's decision, tsl_input.esp:497) and a RETURN alone (the keyboard loop's end, :483), [5] the TSL title's doit.  PIMOS ran the tableau (tape 249, the first 196 as before; 10,284,955 instructions).  New for it: kl0 same_term takes two empty strings as `==` (INFERENCE), espc new_stack_vector/2 and slots named by a variable, the character is_special/2 model (INTERPOLATED), the as_standard_io_window stand-in (putc, putt, draw_cursor, gett).  Kept pinned: SPECIAL's `back to the level>` (manual.j:251).  Open from the compile step: the node prefix tspsi579::; psi/readme/mendels_drives.md "The doit step"
- drive gaps, ranked (100 seeds of 8): no loud stop; all wait for input or poll for a place (piping 49, bind 13, system_io 12, e_i_w_controler 8, phase_window 5, ...; since the doit step an empty name at a create prompt abandons the create, bind_win.esp:270 `\== ""`; gett/2-failed annotations 4, each group's shortest drive at mendel##buffer's pool-less buffer); of 30: 0 loud (seed 40 writes tree.key/tree.obj as the held files, then polls; blt 5c backwards, get_variable/5, putt/4 the census-30 seed 40 step; 7 before the census-30 gaps step)
- drives: python3 -I psi/mendels_drive.py net | random SEED | census 1 40 8 --shrink (OURS input); the owner's live view: simpos_live.py live --program mendels --pre psi/live_sessions/mendels_net.script (or mendels_create.script) --pimos COPY.pkl
