# The PSI font editor (REC-S19), rebuilt from TM-112 and TM-115

Started 2026-12-14. The first item of the reconstruction track
(`docs/gaps.md` item 7; `docs/reconstruction_survey.md` §4;
`docs/recreation_plan.md` S19). No ICOT code is held: TM-115 prints no
ESP source, so every line is OURS, written to the two manuals.

- TM-112, *PSI font editor user's guide* (`docs/nonlocal/lit/trtm/tm0112.pdf`,
  25 pp.). Its page numbers here are PDF pages.
- TM-115, *font editor* implementation notes (`tm0115.pdf`, 119 pp.;
  digest `docs/simpos/subsystems/notes/tm115.md`). Its page numbers here
  are printed pages.

Labels: **RM** = RECONSTRUCTED-FROM-MANUAL (the manual states it),
**INFERENCE** (read between the manual's lines; the reason is given),
**OURS** (our choice, where the manuals say nothing).

## Files

| File | What |
|---|---|
| `psi/font_editor/windows.esp` | the window classes TM-115 ch. 2-3 names (superior, inferiors, multi-column menus), on the stand-ins |
| `psi/font_editor/program.esp` | `font_editor` (the program, `as_program`), `font_executive` (the top loop, both modes, the dialogues, the layout), `font_store` (models only) |
| `psi/font_editor.py` | install, the data models (each with a LABELS entry giving its label and page), the drive `TRIP`, `read_back` |
| `psi/font_files.py` | the font formats: f822 (the held `.font`) and TM-115's 1985 pair |
| `psi/test_font_editor.py` | the tests; injections in `tools/injections/font_editor.json` |

Run: `python3 -I psi/font_editor.py run [--png DIR]` (the trip, the
trace, the read-back verdict); `python3 -I psi/font_editor.py roundtrip`
(the six held fonts re-encoded, byte-equal).

## Start-up

- The item `{"font_editor", font_editor##font_editor}` is added after
  the held `login.com`'s first column's last item, `pattern editor`, in
  this session's copy of `login.com`. It is the eighth row, at (730, 701).
  The museum video shows `font_editor` there (SCREENSHOT,
  `notes/video.md` §3), and TM-115 p109 recommends a system-menu entry.
  The held 1989 file has no such item, so the place is **OURS**. The
  held file is not changed; this is the CHAL install pattern. The item is
  in sessions prepared with `font_editor.install` (the drive, the tests).
  The owner's live `tools/simpos.sh` installs it too (decision 2;
  `--no-font-editor` leaves it out).
- `:goal` creates a `font_executive` and runs its top loop (TM-115
  p109; TM-112 p8 §2.3) **RM**.
- The editor makes a full-screen superior window, then the character
  mode's 8 windows and the pattern mode's 9 (TM-112 p9, p18 App. A)
  **RM**. Only one mode is shown at a time (TM-115 p105) **RM**.
- `>sys>user>font` must exist (TM-112 p8 §2.2) **RM**. It is made at
  install **OURS**.

## Screens (TM-112 p25's two screenshots, SCREENSHOT)

**Character mode**

- The top row holds `^ v`, the hex column codes 0-C, and `< >`.
- The left side holds the hex row codes 0-14. Then come the font
  display, the command menu (EXIT CREATE DISC FLOPPY EDIT), and the grey
  and black windows.
- The window order and texts are **RM** (p25, App. A). The dot positions
  are **OURS**, measured to match the figure's proportions.
- A page is 13 columns by 21 rows. The code is row*256 + column (p11
  §3.3.2) **RM**.
- After a load, the editor shows the page holding the most characters
  **OURS**.

**Pattern mode**

- The left side holds, in order:
  - the brush menu: black/white/inverse and dot/square/line;
  - CHAR MODE and HELP;
  - CLEAR, MOVE, SET SAMPLE, REAL SIZE, SCALE;
  - CLEAR BLACK, MOVE BLACK, ROTATE, REFLECT, CUT, DRAW LINE, DRAW;
  - CLEAR GREY, ADD, MOVE GREY, SWAP;
  - the parameters (Width 13, Height 19, Bias 3);
  - the sample.
- The register boxes run across the top, with the dotted pattern window
  below them.
- The texts and order are **RM** (p25).
- The pattern window is a whole number of grid squares, and there are as
  many registers as fit (TM-115 p35-37) **RM**. The dot positions are
  **OURS**.
- There are 17 registers at grid 20, as in the figure.
- The figure's 13 x 19 bias 3 is a `font_13` character. That font is not
  held, so `test_11` (11 x 14) is used **OURS**.
- When a character is put in as the black pattern, the box takes its
  size and bias. The parameters follow (p11 §3.3.1) **INFERENCE**: a
  character edited goes back at its own size.
- Grey is the `dotted` fill, one dot in four (TM-115 p78) **RM**.

**TM-115's own figures.** TM-115 ch. 3 (printed p25 = PDF p30, p28-29)
refers to "the figure above" for both modes. The held scan has no such
figure: those pages hold text only. What TM-115 gives instead is each
window's place in words. These all hold on our screens:

- the horizontal scroll menu is at the top right;
- the vertical scroll menu is at the top left;
- the horizontal code window is along the top;
- the vertical code window is on the left;
- the font display is the biggest window;
- the pattern window is a multiple of the grid;
- the registers are at the top.

So the text-cell comparison is against TM-112 PDF p25, the only
screenshots held. One difference between the manuals: TM-115 p25's
command menu lists EXIT DISC FLOPPY EDIT, while TM-112 p25 (the later
guide) adds CREATE. We follow TM-112 **RM**.

## Commands

| Command | Source | Label |
|---|---|---|
| `^ v < >` scroll by a page | TM-112 p15 B.2.1-2 | RM |
| EXIT: saves the font being edited, then stops | p16 B.2.3; TM-115 p106 kill | RM |
| CREATE: prompts `Font name ? `; a registered name gets `Already used. Another font name ? ` | p16 B.2.3; TM-115 p107 create_font | RM (the prompt words OURS) |
| DISC: a popup with `save into file` and `load from file`; save asks `Save NAME ? (Y/N)`, load asks for a name | p11 §3.4, p12 §3.5, p16; TM-115 p107, p93 ask_confirmation | RM (popup words, prompt words OURS) |
| FLOPPY: `FLOPPY is not yet implemented.` | p16 B.2.3 ("not implemented") | RM (message words OURS) |
| EDIT: switches to pattern mode with the grey and black records | p16; TM-115 p107 edit | RM |
| grey/black window: sets the flag; the next click on a code loads or stores that record | p16 B.2.4; TM-115 p99-100 | RM |
| brush menu; a double left click cycles black, white, inverse | p17 B.3.1, p6 | RM |
| left click in the pattern window: paint (dot; line = left and right too; square = the eight around) | p17 B.3.1 | RM |
| CLEAR / MOVE / CLEAR BLACK / MOVE BLACK / CLEAR GREY / MOVE GREY / ADD / SWAP / CUT | p18-19 B.3.3-5 | RM (ADD clearing the grey OURS) |
| SET SAMPLE: `Codes ? `, decimal codes separated by commas, up to 10 | p18 B.3.3 3; TM-115 p94 | RM |
| REAL SIZE: the black part inside the box at real size; the parameters come from the box | p18 | RM |
| SCALE: `Grid size (5-25) ? ` | p18; TM-115 p36, p104 | RM |
| registers: click an empty one to store the black part, a full one to fetch it into black | p19 B.3.6; TM-115 p103 | RM |
| middle / double middle in the pattern window: reshape or move the box | p19 B.3.7 2-3 | RM (coded; see decision 3) |
| ROTATE, REFLECT, DRAW LINE: `X is not implemented yet.` | p18 B.3.4 ("not yet implemented") | RM |
| HELP: `HELP is not implemented yet.` | TM-112 p17; TM-115 p108 says "a message of encouragement" | RM per TM-112 (see decision 5) |
| DRAW: the message only; mouse motion is not followed | p18 B.3.4 7 | OURS stub (see decision 6) |

Dialogues use `font_temporary_window`, TM-115 p92-94's name. It is
placed at (420, 400) **OURS**.

- `ask_for` accepts letters, digits and `_`, at most 256 **RM**.
- `ask_confirmation` treats y, Y or CR as yes **RM**.

The trip covers these dialogues (TM-115 p92-94 ask_for, ask_confirmation,
tell; p107-108):

- `Font name ? ` for CREATE, for the first store, and for load;
- `Already used. Another font name ? `;
- `No such font. Font name ? `;
- `Save NAME ? (Y/N)` answered y, and answered n (nothing saved);
- `No font is being edited.` (DISC save before any font);
- `Codes ? `;
- `Grid size (5-25) ? `, with `10` taken and `x` refused;
- the FLOPPY and ROTATE messages;
- the DISC popup.

Not driven:

- HELP, REFLECT and DRAW LINE. These give the same message path as
  ROTATE.
- DRAW.
- An abort (an empty answer) at a name prompt.
- The middle-button box commands (decision 3).

## File formats (`psi/font_files.py`, each rule labelled there)

- **TM-115's 1985 pair**, in `>sys>user>font` (TM-112 p8; TM-115
  p13-22, p69-70) **RM**:
  - `<name>hd.bin`: a 5-word head, then 6 words per character.
  - `<name>pat.bin`: the patterns stacked, each row padded on the left.
  - `fonts.bin`: word 0 is the file length, then each name followed by
    the delete code.
  - Within these, the following are **INFERENCE**: the character order
    (code order), font_x, the espacement E = 3, and the delete code
    0x7f.
- **f822**, the `.font` SIMPOS loads: its layout is MEASURED on the six
  held fonts. The re-encode rule is DERIVED and byte-equal on all six.
- Each save writes the pair and an f822 copy `<name>.font` **OURS**.
  The copy lets SIMPOS's own `:create(#font, Path, F)` read the edit
  back.
- The editor never writes outside `>sys>user>font` or over a held path
  (`guard`).
- Load reads a registered pair. Failing that, it reads the held
  `>sys>font>NAME.font` **OURS**.

## Verified (`psi/test_font_editor.py`, 16 tests)

- The codec:
  - the six held fonts re-encode byte-equal;
  - the pair is lossless;
  - `fonts.bin` round-trips.
- The trip, `TRIP` (TM-112 ch. 3, p9-13):
  - It opens from the system menu and goes through every pattern-mode
    command group, CREATE (both prompts), FLOPPY, ROTATE, DISC save and
    load, the scroll menus, SET SAMPLE and SCALE.
  - It then edits test_11's `A` (0x2341): two dots painted, one painted
    and erased with the white brush. It stores, saves and EXITs.
  - The screens are read back as text cells and match p25's texts.
  - The dialogue sequence is pinned. The saved files are listed.
- **Read back equal**: the saved `A` is loaded through SIMPOS's font
  loader and equals the held `A` plus the two dots. The pair agrees.
  The held `>sys>font>test_11.font` is untouched.
- 0 glyph boxes (`winfb.MISSING_DRAWS` empty).
- 12 injections, all caught as documented (the test's header), two of
  them the held-file guard.
- Screens: `docs/simpos/screens/font_editor_<n>_<step>.png`, 20 of them.

## Owner decisions

Decided for now by the coordinator (2026-12-14). The owner may change
these:

1. **Format.** We keep writing both formats. The 1985 pair is written as
   TM-115 documents it (**RM**). The f822 copy is **OURS**, for our
   loader.
2. **System-menu item.** The live session (`tools/simpos.sh`) always
   installs it (owner 2026-12-14, "do recommended"). Replays and tests
   install it only through `font_editor.install`, so the default boot
   pins do not change.

Open questions for the owner:

3. **Middle button.** The coordinator always opens the window
   manipulator on a middle click, so the box can't be reshaped or moved
   live. The code exists but is not tested. In SIMPOS 1.00 the
   manipulator was on the system menu (TM-125 p8).
4. **1.00's per-window selection** (TM-115 ch. 4's select/deselect
   notes) is not modelled. Windows react directly to clicks.
5. **HELP**: we follow TM-112 ("not implemented"), not TM-115 p108's "a
   message of encouragement".
6. **DRAW** needs mouse motion, which the stand-ins do not deliver. It
   is a stub.
7. **The prompt and message words** are OURS. TM-115 names the
   dialogues, not their text.
8. **font_13** (the figure's font) is not held, so the trip uses
   test_11.
