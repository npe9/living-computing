# MENDELS STATE (generated: python3 tools/state.py --write; do not edit)

Pins: psi/test_mendels.py, psi/mendels_tapes/doc.json, psi/mendels.py. Story: psi/README.md "The graphic editor's create".

## Where it is
- last step done: manual.j:222 §4 (1) 《一般のオブジェクトの作成》 [2] 図形エディタのcreate等により，MENDELネットを作成: its first click, 図形エディタのcreateを★ (§5 :329 ...), after [1] (:221) Top Menuのbindを★
- the picks: mouse l 491 29 top_menu, mouse l 569 50 bind at exchanges [104, 105] (TOP_PICKS)
- tape: 106 exchanges (test pin 106), title RETURN at 103, picks at [104, 105], route doc
- stop: would suspend: no process is ready: <simpos##process> is suspended
- screen: docs/simpos/screens/mendels_create.png, sha256 f1b08ee91b2b.., 153815 dots
- PIMOS instructions to the stop: 7406240

## Next (hand-kept in tools/state.py MENDELS_NEXT)
- next: drawing any part of a net stops at set_marker_size/4 (marker.esp read_marker/4), then a read_sense/2 polling loop: needs a decision on read_sense/2 under the simulator (psi/README.md "The create step's drives")
- drive gaps, ranked: set_marker_size/4 (1 seed + the fixed net), directory:delete/4 (2), gett/2 on unreadable text (2; the held callers expect a failure), max_other/3 a slot inside a structure (1)
- drives: python3 -I psi/mendels_drive.py net | random SEED | census 1 40 8 --shrink (OURS input); the owner's live view: simpos_live.py live --program mendels --pre psi/live_sessions/mendels_create.script --pimos COPY.pkl
