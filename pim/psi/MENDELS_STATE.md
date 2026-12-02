# MENDELS STATE (generated: python3 tools/state.py --write; do not edit)

Pins: psi/test_mendels.py, psi/mendels_tapes/doc.json, psi/mendels.py. Story: psi/readme/mendels_title.md "The graphic editor's create", then psi/readme/mendels_drives.md.

## Where it is
- last step done: manual.j:262 §4 (3) 《定理証明による同期部の作成（ｔｓｌフェーズ）》 [3] メニュー中のkeyboardを★, after [1] Top Menuのtsl (change phase? Yes) and [2] the TSL window's **empty**, append; [4] (:263, the TSL formula) asked (`tsl>`), not answered (the tape's drive, 25 actions after the picks)
- the scripted run (first 106 exchanges): manual.j:222 §4 (1) 《一般のオブジェクトの作成》 [2] 図形エディタのcreate等により，MENDELネットを作成: its first click, 図形エディタのcreateを★ (§5 :329 ...), after [1] (:221) Top Menuのbindを★
- the picks: mouse l 491 29 top_menu, mouse l 569 50 bind at exchanges [104, 105] (TOP_PICKS)
- tape: 196 exchanges (test pin 196), title RETURN at 103, picks at [104, 105], route doc
- stop: would suspend: no process is ready: <simpos##process> is suspended
- screen: docs/simpos/screens/mendels_tsl.png, sha256 ca7988d9566f.., 157307 dots
- PIMOS instructions to the stop: 9378557

## Next (hand-kept in tools/state.py MENDELS_NEXT)
- next: the owner's decision at manual.j:263 [4]: MENDELS asks `tsl>` (tsl_input.esp read_TSL/5, prompt 12) for a TSL formula the manual does not name (screen docs/simpos/screens/mendels_tsl.png); candidates in held code only, not driven: tsl_input.esp :497 `domain([2])`, :1118 `○a` (HELD-SOURCE comments).  Done to here (the tape's drive, test_mendels_drive TSL, 25 actions): COMPILE, then §4 (3) [1] Top Menu tsl, change phase? Yes; [2] the TSL (domain) pane's **empty**, append; [3] keyboard.  PIMOS sent nothing (tape 196, the first 194 as before).  Kept pinned: special_reduce's `back to the level>` (manual.j:251, SPECIAL, docs/simpos/screens/mendels_level.png, the owner's decision 2026-12-01).  Open from the compile step: SYSTEM>mdllibrary.exe not the held one: example1 twice is the held code re-registering an object already in the library (regist_1/2 all_objectname, mdl_comp.kl1 saving_objects/3 keeps duplicates), the held 3,1,2 order example3 registered new (INFERENCE); the missing node prefix tspsi579:: still open; psi/readme/mendels_drives.md "The tsl step"
- drive gaps, ranked (100 seeds of 8): no loud stop; all wait for input or poll for a place (piping 47, system_io 15, bind 12, e_i_w_controler 8, phase_window 5, ...; gett/2-failed annotations 4, each group's shortest drive at mendel##buffer's pool-less buffer); of 30: 0 loud (seed 40 writes tree.key/tree.obj as the held files, then polls; blt 5c backwards, get_variable/5, putt/4 the census-30 seed 40 step; 7 before the census-30 gaps step)
- drives: python3 -I psi/mendels_drive.py net | random SEED | census 1 40 8 --shrink (OURS input); the owner's live view: simpos_live.py live --program mendels --pre psi/live_sessions/mendels_net.script (or mendels_create.script) --pimos COPY.pkl
