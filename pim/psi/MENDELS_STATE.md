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
- next: MENDELS writes the .med and, seed 75, the .mdl (standard_output_file: putl/putb/putc/putt), reads it back (gett/4 with the file's operator pool) and runs expand_mdl/1 to its end (espc reads the back-quote as TM-388 p.71 and `-X` as blt 47, p.69; psi/readme/mendels_drives.md "expand_mdl/1 and unary minus"); seed 75 now waits in the phase window's read; no loud stop in 100 seeds: the next needs other drives
- drive gaps, ranked (100 seeds): no loud stop; all wait for input or poll for a place (piping 46, system_io 15, bind 12, e_i_w_controler 8, phase_window 5, ...)
- drives: python3 -I psi/mendels_drive.py net | random SEED | census 1 40 8 --shrink (OURS input); the owner's live view: simpos_live.py live --program mendels --pre psi/live_sessions/mendels_net.script (or mendels_create.script) --pimos COPY.pkl
