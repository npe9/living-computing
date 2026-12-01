# MENDELS STATE (generated: python3 tools/state.py --write; do not edit)

Pins: psi/test_mendels.py, psi/mendels_tapes/doc.json, psi/mendels.py. Story: psi/readme/mendels_title.md "The graphic editor's create", then psi/readme/mendels_drives.md.

## Where it is
- last step done: manual.j:222 §4 (1) 《一般のオブジェクトの作成》 [2] 図形エディタのcreate等により，MENDELネットを作成: its first click, 図形エディタのcreateを★ (§5 :329 ...), after [1] (:221) Top Menuのbindを★
- the picks: mouse l 491 29 top_menu, mouse l 569 50 bind at exchanges [104, 105] (TOP_PICKS)
- tape: 106 exchanges (test pin 106), title RETURN at 103, picks at [104, 105], route doc
- stop: would suspend: no process is ready: <simpos##process> is suspended
- screen: docs/simpos/screens/mendels_create.png, sha256 f1b08ee91b2b.., 153815 dots
- PIMOS instructions to the stop: 7406240

## Next (hand-kept in tools/state.py MENDELS_NEXT)
- next: EXPAND (manual.j:226-230) draws example1's net read from PARTS>example1.save (screen docs/simpos/screens/mendels_expand.png); EDIT, manual.j:231 [6] ([2] a port p1, [3] the BIND exit), leaves the bind phase and waits in the Top Menu's read; REDUCE (:242-245, bind, utility, reduce) asks `register?`: yes (owner decision 2026-12-01), then four OURS answers (continue?, name, continue?, title: MENDELS's offers); MENDELS writes PARTS>example1.mdl (the held one plus ports([p1([])])) and .kl1 (the held file), sends PIMOS compile1 and waits: the tape ends there (screen docs/simpos/screens/mendels_register.png).  Next gap: live, PIMOS's mdl_compiler gets 5 for one mendel##esp_utility create (device 88; an earlier pair succeeded; Job aborted); psi/readme/mendels_drives.md "Register yes"
- drive gaps, ranked (100 seeds of 8): no loud stop; all wait for input or poll for a place (piping 47, system_io 15, bind 12, e_i_w_controler 8, phase_window 5, ...; gett/2-failed annotations 4, each group's shortest drive at mendel##buffer's pool-less buffer); of 30: 0 loud (seed 40 writes tree.key/tree.obj as the held files, then polls; blt 5c backwards, get_variable/5, putt/4 the census-30 seed 40 step; 7 before the census-30 gaps step)
- drives: python3 -I psi/mendels_drive.py net | random SEED | census 1 40 8 --shrink (OURS input); the owner's live view: simpos_live.py live --program mendels --pre psi/live_sessions/mendels_net.script (or mendels_create.script) --pimos COPY.pkl
