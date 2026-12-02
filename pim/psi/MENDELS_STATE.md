# MENDELS STATE (generated: python3 tools/state.py --write; do not edit)

Pins: psi/test_mendels.py, psi/mendels_tapes/doc.json, psi/mendels.py. Story: psi/readme/mendels_title.md "The graphic editor's create", then psi/readme/mendels_drives.md.

## Where it is
- last step done: manual.j:250 §4 (2) 《オブジェクト多階層の移動》 [3] メニュー中のspecial-reduceを★, after REDUCE's register (yes), PIMOS's compile1 (compiled1 normal), the library entry and the move one level up (:242-245); [4] (:251, the number of levels) asked, not answered (the tape's drive, 23 actions after the picks)
- the scripted run (first 106 exchanges): manual.j:222 §4 (1) 《一般のオブジェクトの作成》 [2] 図形エディタのcreate等により，MENDELネットを作成: its first click, 図形エディタのcreateを★ (§5 :329 ...), after [1] (:221) Top Menuのbindを★
- the picks: mouse l 491 29 top_menu, mouse l 569 50 bind at exchanges [104, 105] (TOP_PICKS)
- tape: 194 exchanges (test pin 194), title RETURN at 103, picks at [104, 105], route doc
- stop: would suspend: no process is ready: <simpos##process> is suspended
- screen: docs/simpos/screens/mendels_level.png, sha256 31e7d667cc17.., 156930 dots
- PIMOS instructions to the stop: 9446257

## Next (hand-kept in tools/state.py MENDELS_NEXT)
- next: the owner's decision at manual.j:251 [4]: special_reduce asks `back to the level>` (register.esp read_reduce_level/1), the number of levels the manual does not name (screen docs/simpos/screens/mendels_level.png); or skip to §(3) tsl, :260 [1] Top Menu tsl.  Done to here (the tape's drive, test_mendels_drive SPECIAL): REDUCE register yes, compile1 to PIMOS, live: mdl_compiler compiles PARTS>example1.kl1 and unloads SYSTEM>mdllibrary.exe (not the held one: example1 twice, no node prefix), compiled1 normal; `please return` RETURN (OURS); the library entry writes example1.med and tree.key as the held files (KNOWN-PLAINTEXT), .save and tree.obj the held ones plus p1; reduce moves one level up (screen docs/simpos/screens/mendels_compile.png).  Fixed on the way: the 64th process context (device 88 answered 5; context.esp reuses dead processes' numbers) and menu items lost to the device loop's backtracking (as_menu.esp impure_items/2); psi/readme/mendels_drives.md "Compile step"
- drive gaps, ranked (100 seeds of 8): no loud stop; all wait for input or poll for a place (piping 47, system_io 15, bind 12, e_i_w_controler 8, phase_window 5, ...; gett/2-failed annotations 4, each group's shortest drive at mendel##buffer's pool-less buffer); of 30: 0 loud (seed 40 writes tree.key/tree.obj as the held files, then polls; blt 5c backwards, get_variable/5, putt/4 the census-30 seed 40 step; 7 before the census-30 gaps step)
- drives: python3 -I psi/mendels_drive.py net | random SEED | census 1 40 8 --shrink (OURS input); the owner's live view: simpos_live.py live --program mendels --pre psi/live_sessions/mendels_net.script (or mendels_create.script) --pimos COPY.pkl
