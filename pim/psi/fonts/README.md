# psi/fonts: fonts the runs place that no held archive has

## kanji_16.font (2026-12-09)

SIMPOS's `font:kanji_16.font` (`>sys>font>kanji_16.font`) is in no held
archive (docs/simpos/csp_boundary.md). This file stands in for it, built by
`python3 -I psi/kanji_font.py build shnmk16.bdf psi/fonts/kanji_16.font`
(it reads the held fuzclust archive in memory); format, code and layout are
in psi/kanji_font.py's docstring. Tests: psi/test_kanji_font.py.

| | |
|---|---|
| file | `kanji_16.font`, 371,450 bytes, sha256 `ae5a8a3492af717fb540747adb7fc6627d6c8b8b22d1cd0e2527c442b51c4ec2` |
| records | 7,233: 7,232 JIS X 0208 16 x 16 glyphs + an OURS 0xffff box |
| HELD glyphs (3,842) | JIS rows 0x21-0x28 (symbols, digits, Latin, kana, Greek, Cyrillic, rules), 0x2b-0x2e (roman numerals, circled digits: the PSI's own extension rows) and all of level 1 (0x3021-0x4f53): the 16-dot glyphs of `fuzclust/install/grape_16.font` in `docs/nonlocal/ifs/solver-prover/simpos/fuzclust.tar.Z` (IFS, sha256 `2516dcc75ec6f014441641e0129466af0e57bba3467a0b25504c470a28fde74e`; ICOT Free Software, terms below) |
| OURS-SUBSTITUTE glyphs (3,390) | level 2 (0x5021-0x7426), which grape_16's file does not hold (its third strip is cut short): Shinonome Gothic 16 (`bdf/shnmk16.bdf`, Shinonome 0.9.11p1, http://openlab.ring.gr.jp/efont/dist/shinonome/shinonome-0.9.11p1.tar.bz2, archive sha256 `95663c95c92ba5765f63ccbdf033eb93b707be01812a989c548db943479c838f`, downloaded 2026-12-09; Yasuyuki Furukawa 2000, /efont/ 2001; public domain, terms below) |

Why grape_16 (INFERENCE that it is the PSI's system kanji_16): it is an
application's copy of a full 16-dot JIS font (8 x 16 single-byte glyphs,
the JIS symbol rows and all of level 1, in the 1983 forms); euod's
`Font/key_font.font`, from another application, team and archive, has
the same header pair and JIS rows 21, 22, 26, 27, 28 bit for bit equal to
grape_16's (row 23 on 55 of 62 glyphs): two applications sharing one
byte-identical base points at a common system font.  Only grape_16 holds
kanji, so which system font it copies stays INFERENCE.  The verdict on
the candidates: docs/simpos/subsystems/window.md §3.6 "kanji_16".

## The default font's missing glyphs, scaled (2026-12-12)

The owner's rule (pim/tools/agent_rules.md "Fonts", 2026-12-12): "Fonts
have to be restored to the greatest fidelity possible. Don't leave boxes."
The window's default font, font_13, is not held. Its OURS substitute,
test_11 (psi/winfb.py), has 128 glyphs at an 11 x 14 cell: JIS row 0x23
and part of row 0x21. Any other code it was sent drew its 0xffff box.
KWIC (IFS No.47) showed two such boxes:

- the band's label `ウインドウを作成中です` (12 boxes, round-one
  `kwic_esp_7_sheet.png`, at cb2a017a);
- the `“` of dtc's banner `“yourei kensaku" system`.

`psi/windev.py` `scaled_font()` builds, once per process, a font from
`psi/fonts/kanji_16.font`: every glyph test_11 lacks (7,137), scaled to
11 x 14 with test_11's bias. Scaling is area sampling: a dot is set when
at least half of what it covers is set. On a device whose `fallback` is
set, the `glyph/6` model sends a font-0 code that test_11 lacks to this
font. The font gets the next font id at its first use, so a run that never
draws such a code streams and numbers its fonts as before.

Since the font sweep's merge (2026-12-12) every device takes the
default font's whole ladder (`windev.Device.partner`; `Device.fallback`
now True everywhere, kept for psi/kwic_esp.py): test_11, then the held
b_8_14 (17 row-0x21 symbols at test_11's height), then M+ kanji_11 (a
free JIS font designed at test_11's size), and only then this scaled
font, entered under the fixed id 253 (`windev.SCALED_ID`) so load_font's
ids do not move.  It now draws only what M+ lacks: the PSI extension
rows 0x2b-0x2e that kanji_16 holds.  Why M+ before scaled grape_16 (KWIC
round two ranked the scaled held font first, as rung 2): the rule's
order is a held font at its own size, another held ICOT font, a free
JIS font, then scaled; a scaled font is rung 4 whatever its source, and
grape_16 cut from 16 to 11 dots merges strokes (選 and 識 not readable,
MEASURED 2026-12-12; "The font sweep" below).  An owner decision if the
held source should outrank legibility.  Tests: `psi/test_kanji_font.py`
`test_default_font_fallback`; `psi/test_font_sweep.py`; injections in
`tools/injections/kanji_font.json` and `font_sweep.json`.

| codes | source, in the rule's order | label |
|---|---|---|
| test_11's 128 | test_11 itself (archive) | as before |
| JIS rows 0x2b-0x2e (what b_8_14 and M+ lack; since the sweep's merge) | grape_16 (HELD, above), 16 x 16 scaled to 11 x 14 | OURS-SCALED of HELD |
| (before the sweep's merge, KWIC only) rows 0x21-0x28, level 1 / level 2 | grape_16 / Shinonome 16, scaled | OURS-SCALED; now drawn by b_8_14 and kanji_11 (the sweep's table below) |

Why scaled:
- font_13's own kanji are not held, and no held ICOT font has an 11 x 14 or
  14-dot JIS font. The held fonts searched are grape_16 and euod's
  key_font, both 16 x 16.
- Shinonome also has a 14-dot font (shnmk14), but it is 14 x 14, so it
  too would need scaling across, to 11. It is not on disk, so the 16-dot
  file already committed is used for all three ranges.
- (KWIC round two) Rank (2), a held font scaled, came before (3) for the
  rows grape_16 holds; the sweep's merge puts it after M+ (above).

The file is read from the repository path (`windev.KANJI_FONT`), not from
the mounted `font:` directory. A machine that never loads
font:kanji_16.font still draws these glyphs. A missing file raises an
error rather than falling back to the box.

### ICOT Free Software terms (grape_16's glyphs)

`ifs/INFO.tar.Z` member `COPYRIGHT`, "TERMS AND CONDITIONS FOR USE OF
"ICOT FREE SOFTWARE"", section 2: users "may freely modify and copy the
Program" and "freely distribute the Program, whether in its original form
or modified, ... PROVIDED that the provisions of Section 3 ("NO WARRANTY")
will ALWAYS appear on, or be attached to, the Program". Section 3, attached
as required:

```
3. NO WARRANTY

    The program was produced on an experimental basis in the course of
the research   and development   conducted during the  project and  is
provided   to users  as   so    produced on an   experimental   basis.
Accordingly, the program is provided without any  warranty whatsoever,
whether express, implied, statutory or otherwise.  The term "warranty"
used  herein includes, but is  not  limited  to,  any warranty of  the
quality, performance, merchantability  and  fitness for a   particular
purpose  of the  program and  the nonexistence  of any infringement or
violation of any right of any third party.

    Each user of the program will agree and understand, and  be deemed
to  have agreed and understood,  that there is no  warranty whatsoever
for  the program and, accordingly, the  entire risk  arising   from or
otherwise connected with the program is assumed by the user.

    Therefore, neither ICOT,  the   copyright holder,  or   any  other
organization that participated in   or was  otherwise  related to  the
development of the program  and their respective officials, directors,
officers and other  employees shall  be held liable  for  any and  all
damages, including,  without limitation,  general, special, incidental
and consequential damages, arising out  of or otherwise  in connection
with the use or inability to use the  program or any product, material
or result  produced  or  otherwise  obtained by using   the   program,
regardless of whether  they  have  been advised  of,  or otherwise had
knowledge of, the possibility of  such damages at  any time during the
project or thereafter.  Each user will be deemed to have agreed to the
foregoing by his or her commencement of  use of the program.  The term
"use" as used herein   includes,  but is  not   limited to,  the  use,
modification,    copying and  distribution   of the   program  and the
production of secondary products from the program.

    In the case  where  the  program, whether in its original  form or
modified, was distributed or delivered  to or received by  a user from
any person, organization or entity other than ICOT, unless it makes or
grants independently  of ICOT any specific  warranty  to the   user in
writing,  such person, organization  or  entity, will also be exempted
from and not be held liable to the user for any such damages  as noted
above as far as the program is concerned.
```

### Shinonome terms (level 2's glyphs)

The archive's `LICENSE` (EUC-JP in the archive, here as UTF-8, unchanged):

```
●東雲フォントライセンス
                                                                    2001
                                     The Electronic Font Open Laboratory
                                        http://openlab.ring.gr.jp/efont/

このアーカイブに含まれるすべてのフォントデータ、ドキュメント、スクリプ
ト類はすべて Public Domain で提供されています 。

但し、日本に於いては現時点で著作権を放棄することは法律上不可能であり、
AUTHORS に列挙されている作者がその権利を行使しないと宣言することで実質
的な Public Domain であるとします。

自由な改造、他フォーマットへの変換、組込み、再配布を行うことができます。
同時に、これらはすべて完全に無保証です。
```

(In English: all font data, documents and scripts in the archive are
provided as Public Domain; as copyright cannot be waived under Japanese law,
the authors declare they will not exercise it; free modification,
conversion to other formats, embedding and redistribution are allowed; all
of it comes with no warranty.) `shnmk16.bdf`'s own header says: "The
original is designed by Yasuyuki Furukawa, 2000. (Public Domain)" and
"Some characters of XFree86 "jiskanji16" are included as symbols' design
pattern."

### Not committed: jiskan16 (JIS X 9051-1984)

X.Org's `font-jis-misc-1.0.4` (`jiskan16.bdf`, the 16-dot display patterns
of JIS X 9051-1984; https://www.x.org/releases/individual/font/font-jis-misc-1.0.4.tar.xz,
sha256 `78d1eff6c471f7aa6802a26d62cccf51d8e5185586406d9b6e1ee691b0bffad0`)
states only "from JIS X 9051-1984, by permission to use": no redistribution
grant, so it stays out of git (agent_rules "Sources and the public repo").
`python3 -I psi/kanji_font.py build-bdf jiskan16.bdf OUT.font` builds the same
format from it, on disk only, if it is ever wanted. Which font the PSI used is
recorded in docs/simpos/subsystems/window.md §3.6 "kanji_16": its
level-1 glyphs differ from grape_16's (median 70 of 256 dots, none equal).
`python3 -I psi/kanji_font.py build-bdf F.bdf OUT.font` builds a font from
one BDF alone (Shinonome's, or jiskan16 on disk).

### jiskan terms (2026-12-09)

Searched from public sources only; nobody was contacted.  Summary: no primary
source grants redistribution of the JIS X 9051/9052 patterns, so
jiskan16 and jiskan24 stay disk-only, and kanji_24.font is not built.

1. **The record of origin: X11R5, not X11R3/R4.**  X11R4 (1989) shipped Sony's
   `k14.bdf` only (`mit/fonts/bdf/misc/k14.bdf` in
   https://xorg.freedesktop.org/archive/X11R4/tape-1/FILES.Z; RELNOTES.txt
   l.1442: "Sony  has  donated  a  set of Kanji and Kana fonts").  X11R3's
   CHANGES files say nothing of kanji.  The JIS fonts first appear in X11R5's
   release notes (https://xorg.freedesktop.org/archive/X11R5/RELNOTES.TXT,
   l.2329 "Kanji in JISX0208.1983-0  encoding" and footnote 6, l.2362-2369),
   verbatim:
   > The JIS Kanji fonts were purchased on behalf of the MIT X  Consortium  from
   > the  Japanese  Standards  Association,  1-24,  Akasaka 4, Minato-ku, Tokyo 107,
   > Japan.  They were converted to BDF format, keeping within the  JIS  rules.   In
   > keeping with JIS rules, these fonts should not be transformed into other encod-
   > ings, they should only be used in the JISX0208.1983-0  encoding.   It  is  also
   > strongly  recommended  that  companies wishing to use these fonts in commercial
   > products should purchase the original JIS font  standards  directly  from  JSA.
   > The purchase price is nominal.

   It names the purchaser (the MIT X Consortium) and the seller (JSA), but it
   does not quote the JIS rules and grants nothing to anyone downstream.
2. **The files themselves** (font-jis-misc 1.0.4, sha above): `jiskan16.bdf`
   has `COPYRIGHT "from JIS X 9051-1984, by permission to use"`.
   `jiskan24.bdf` has `COMMENT from Japanese Industrial Standard, JIS X
   9052-1983` / `COMMENT named "24-dots Matrix Character Patterns for Dot
   Printer"` / `COPYRIGHT "from JIS X 9052-1983, by permission to use"`.
   COPYING repeats the 16-dot lines only.
3. **Distributions.**
   - Debian ships both in `xfonts-base`. They are in the file list
     https://packages.debian.org/sid/all/xfonts-base/filelist, and the
     copyright file is under changelogs/main:
     https://metadata.ftp-master.debian.org/changelogs/main/x/xfonts-base/unstable_copyright.
     That file gives only `font-jis-misc/COPYING` ("from JIS X 9051-1984, by
     permission to use"). It has no License: name. Debian's main archive
     carrying it is a de facto DFSG judgment, not a stated licence.
   - Fedora ships both in `xorg-x11-fonts-misc`:
     https://packages.fedoraproject.org/pkgs/xorg-x11-fonts/xorg-x11-fonts-misc/.
     Its License tag, "HPND AND Adobe-Utopia AND Cronyx AND MIT AND
     Lucida-Bitmap-Fonts AND Bitstream-Charter AND X11", names no JIS term.
     The spec at src.fedoraproject.org refused automated fetches.
   - FreeBSD's port has `License: UNKNOWN`:
     https://www.freshports.org/x11-fonts/font-jis-misc.
   - GNU intlfonts as Debian packages it says "Non-free fonts were removed"
     without naming them:
     https://metadata.ftp-master.debian.org/changelogs/main/i/intlfonts/stable_xfonts-intl-japanese.copyright.
4. **ja.wikipedia "jiskan"**:
   - The infobox's "public domain" has no footnote.
   - The article itself cites JISC's own position (jis-copyright.doc, footnote
     10) that copyright in a JIS rests with the drafting body (JEITA). It
     argues from a court ruling (footnote 11) that a typeface without notable
     features is not protected in Japan.
   - These are arguments, not a grant.
5. **The standards.** kikakurui's X 9052-1983 page carries no use or
   copying terms for the patterns in its annex. JISC's pages for X 9051 and
   X 9052 returned 502.

What an owner letter to JSA (and JEITA, as the drafting body) would need to
ask:
(a) who holds the rights to the dot patterns in JIS X 9051-1984 and JIS X
9052-1983 (and their annexes);
(b) whether the X Consortium's 1991 permission ("by permission to use") extends
to redistribution by third parties of copies or derived files;
(c) whether a derived file in a different container (f822 records indexed
by the JIS code, the same JISX0208.1983 code points; cf. "should not be
transformed into other encodings") may be published in a public repository,
non-commercially, with the source credited;
(d) the wording of the credit line they require.

kanji_28 options: no held 28-dot kanji font is known. Candidates are:
- a 28-dot font scaled from grape_16 or Shinonome (OURS, labelled);
- a public-domain 24-dot JIS font (`jksp24` is Adobe/CBS-licensed and
  JIS X 0212, so it does not fit);
- grape_16.font's 24-row strips A and C (header w0 and w10), which are not
  yet examined for 24-dot glyphs.

Until one is built, the runs that open font:kanji_28.font enter the name
for kanji_16.font's file (`mendels.substitute_font`, OURS-SUBSTITUTE, the
owner's 2026-12-03 substitute rule): psi/gog_esp.py, psi/icotext.py,
psi/sum.py, and psi/utter.py since 2026-12-11 (owner, "do recommended"). And
psi/cbcdss.py since 2026-12-27 (its label fonts). The four arrows of
cbcdss's scroll commands, codes 0x2b21-0x2b24, are HELD: kanji_16.font has
them in its row 0x2b (the archive's Shift-JIS writes them 0x8640-0x8643,
`asm/simpos_census/esplex.py` sjis_decode).

## GRAPE's boxes removed (2026-12-12, owner rule "Fonts")

GRAPE (psi/fuzclust.py, psi/readme/fuzclust.md "Past the average tree"
item 5) places its own held fonts; no file is added here. Two boxes on
its screens are gone, each glyph from source (1) of the rule, the held
font the program names at its own size:

| glyphs | label | source |
|---|---|---|
| the GRAPE mark in the main window's title (window.net:104; also sh_window.net:53, matrix.clu:126, 959) | HELD glyph; code 0x2020 INFERENCE; drawn as 0x2121, OURS alias | `fuzclust/install/grape_28.font` (IFS `solver-prover/simpos/fuzclust.tar.Z`, sha256 above; ICOT Free Software terms above): records 0x2020 and 0x2121 hold the same 28 x 24 dots bit for bit. The device index (winfb.jis_indexable) has no row 0x20, hence the alias |
| the message windows' kanji and kana (dispmsg.grape's help lines; the coordinator's message window and its title, g_menu_pro.ctl:17-25) | HELD | `fuzclust/install/grape_16.font` (the same archive), the font the program names in the create option font(F); before, they drew in the default font |

Still a box on GRAPE's screens when written: the status band's name of the
selected window, drawn in the status line's OURS test_11 (no kanji). The
font sweep (below) draws a code test_11 lacks from kanji_16 in the band
(psi/standin/status_band.esp), so that box is gone too.

## The font sweep (2026-12-12): no boxes, and what fills each gap

agent_rules.md "Fonts: greatest fidelity, no boxes" (owner, 2026-12-12).
Every glyph drawn now goes through one counter: psi/winfb.py Frame.glyph
counts each MISSING draw (a code the font lacks) in `winfb.MISSING_DRAWS`,
and `WINFB_MISSING_LOG` logs it with the app and the drawing class
(tools/font_sweep.py `table`, `check`; `scan` finds the boxes in a PNG's
dots).  Before the sweep, 1,141 boxes stood in 66 of the 317 committed
screens (all test_11's box), and the 38 driver routes drew 9,399 missing
glyphs of 241 codes (run 1 of the sweep; one route's draws counted per
draw, redraws included).  What draws each code now, per range, in the rule's order:

| font a window names | codes | drawn from | label |
|---|---|---|---|
| test_11 (the default font, id 0; OURS stand-in for the unheld font_13) | its own 128: JIS rows 0x21 (33 symbols) and 0x23 | test_11.font (psdpim FONT.DIR) | HELD |
| test_11 | 17 row-0x21 symbols it lacks: ・ ´ ｀ ￣ ∥ 〔 〕 〈 〉 《 》 ÷ ≧ ≦ ∞ ′ ″ | b_8_14.font, 8 x 14 (IFS exper-apps/pimos/examds.tar.Z, `examds/font/b_8_14.font`, ICOT Free Software; decoded by psi/euod.py f822_of; its row 0x22-0x24 records are blank, not taken) | HELD (another held ICOT font, test_11's height, unscaled) |
| test_11 | every other JIS X 0208 code: rows 0x21-0x28, kana, Greek, Cyrillic, rules, both kanji levels (6,963 glyphs less the above) | kanji_11.font (psi/kanji11_font.py): M+ BITMAP FONTS mplus_j12r, each glyph cut from 12 to 11 columns, set on test_11's baseline in its 11 x 14 cell | OURS-SUBSTITUTE (37 glyphs OURS-CUT: column 11 dropped, below) |
| EUODHILOS's font.font (held, `euod.tar.Z` Font/) | the keypad's keys (0x82xx, codes OURS) and 0x212e, which it lacks and the software keyboard draws | the same font's digits, `-` `,` `.`, and 0x2146 for 0x212e (psi/euod.py SUBSTITUTES, 2026-12-28) | OURS-SUBSTITUTE (14 codes) |
| test_11 | PSI extension rows 0x2b-0x2e, JIS row 0x2f and above 0x7426 | nothing holds them at 11 dots: test_11's box, counted | the box (no run draws one: the sweep's table) |
| the status band (its font test_11) | a code test_11 lacks | kanji_16.font's glyph at its own 16 dots, the band's box as wide as its codes (psi/standin/status_band.esp) | as kanji_16.font above: HELD (rows 0x21-0x28, 0x2b-0x2e, level 1), OURS-SUBSTITUTE (level 2) |
| a host font (id >= 1) | any code its records hold | that font: winfb no longer refuses a code outside the JIS chart for a host font (euod's ifr_icon.font keys its icons 0x0100-0x0205; two drew nothing before) | HELD (the program's own file) |

After the sweep (2026-12-12): the routes draw no missing glyph (GRAPE's
〓 in grape_28.font was the last, fixed by GRAPE round two), and
52 committed screens were re-rendered by their own drivers: 48 of the 66
that held boxes, plus utter_1_start, utter_5_repair_turn (both were the
old look, no stippled background, unlike their routes' renders at master
aa5a06dd; each new one differs from the master render only in box cells
and the band; utter_1_start is now the route's `situation` stage, the one
nearest it), mendels_mixins_icotext
and euod_14_rule_new (its two icons).  Each re-render was compared dot by
dot with the committed PNG: every changed dot lies in an old box's cell or
the band (rows 944 on), none elsewhere.  GRAPE's screens were left to the
GRAPE agent while it was in flight; after its round two merged, its 12
screens that still held band and default-font boxes (fuzclust_3-5, 7-13,
15, 16) were re-rendered the same way, and the scan finds no box in any
committed screen (ALLOW_SCREENS empty).  After KWIC round two merged, utter_2_menu_ll,
kwic_esp_6_dtc, kwic_esp_7_alias_dbm (the “ now M+'s, 19 dots) and
kwic_esp_12_command (its menu in kanji_16) were re-rendered too.  Enforced by psi/test_font_sweep.py, run_tests.sh's
`font_sweep.py check` on the PSI section's log, and its `scan`.

Menus (the sweep's second step, 2026-12-12): a temporary_menu drew every
item and its title in test_11 whatever font the program gave it
(set_font/2, label_font/1).  Now psi/standin/menu_pane.esp create/9 draws
the items in the program's font and the title in its label font, each
row its font's cell high: disc's, MENDELS's, Utter's and KWIC's menus
read in kanji_16 (HELD glyphs) at 16 x 16 instead of test_11 with a
partner or scaled glyph.  Utter's editor menu click moved with its rows
(psi/utter.py POS goal_and_plan 244 -> 261); KWIC's command menu's
`command_end` (psi/kwic_esp.py) moved 337 -> 351 the same way (owner
approved, 2026-12-12).

How the default font reaches its partner: psi/windev.py Device.partner, for
font 0 only: a code test_11 holds stays test_11's; else b_8_14's if it holds
it (font id 254), else kanji_11's (id 255); the stream says which id drew
each glyph, so a replay with the device's font table draws the same frame.
Why font 0 has a partner at all: the held applications write kana and kanji
into windows they give no font (the debugger's and the stand-ins' menus;
Utter's Tour windows were first counted here, but WIN.esp:84-127 and
STA.esp:33 give them kanji_16, which basic_window/window_pane drop: a
FONT_LOST site, the table below), and TM-112 p16 says a 1.0 write fails on a code the
font has no glyph for, so SIMPOS's default font held kanji (INFERENCE); its
file, font_13, is not held.

The sources searched for a kana/kanji glyph at test_11's size (2026-12-12;
every `.font`/`.icon` member of the held archives, tools/font_sweep.py's
census in the commit message): psdpim FONT.DIR (csppestate 17, performance
40, test_10 11, test_11 14, test_11b 14, tiny_7 9 dots high: no kana or
kanji); kappa2 (test_11, tiny_7, scroll, opicon2); euod (font 11 x 14,
key_font 16, icon, ifr_icon); fuzclust (grape 16, grape_16 16, grape_28);
celplace (title, GRID36io, arrow); examds (b_8_14, test_11, tiny6); gog-kl1
and gog-esp (suuji, suuji2).  Only grape_16 (and key_font's copy of its
rows) holds kana or kanji, all 16 x 16.  Rung 2 of the rule (a held font
scaled when the size differs) was tried and passed over: grape_16 cut from
16 to 11 dots (by area or by any-ink) merges rows and columns, 選 and 識
not readable (MEASURED 2026-12-12, the scaled grids in the commit
message); M+ j12r's kanji are designed at 11 x 12 (column 11 inked in 37 of
6,963 glyphs), the size of test_11's 11 x 11 box, so rung 3 (a free JIS
font of the same size) is the better fidelity.  Its 37 OURS-CUT glyphs:
the row-0x28 rules ─ ┌ └ ├ ┬ ┴ ┼ ━ ┏ ┗ ┣ ┳ ┻ ╋ ┠ ┯ ┷ ┿ ┝ ┰ ┸ ╂, ￣ ＿ ―
Щ and 掛 卦 鯨 什 朴 箕 仆 帙 恁 褂 醪 (none drawn by a run in the sweep).

### Open: fonts the held code names that a stand-in drops

The partner removed every box, but where the held code names a font and
a stand-in does not pass it to the pane, the glyph is the partner's, not
the named font's (the sweep's partner log, `WINFB_PARTNER_LOG`, by the
drawing class).  Each such site is in tools/font_sweep.py ALLOW_PARTNER,
so a new one fails the suite:

| app | window | font the held code names | stand-in that drops it |
|---|---|---|---|
| ICOTEXT | the window titles | kanji_16, set_label_font/2 (ki_window.esp:194-205) | pmacs_window.esp set_label_font/2 (kept, not passed to its pane) |
| Utter | the Tour windows' labels | kanji_16 (WIN.esp:91-92, set_font and set_label_font on a pmacs_window) | pmacs_window.esp (as ICOTEXT) |
| GOG | the sound editor's title (効果音編集) | kanji_28, as kanji_16 (KE_WINDOW.ESP:163-168, label_font(K28) on a standard_io_window) | the standard_io_window stand-in (label_font not passed to its pane; integrate-2, 2026-12-27) |

Fixed in the window clean-up milestone (2026-12-13): KNOV's choice sheets
(kvs_menu.esp:32-125, set_font/2 after create), TXTSTRCT's file and rule
menus (ctx_system.esp:513-532): standard_choice_window makes its pane in
the font popup_choice_window's set_font/2 kept, or the option font(F)
gave (THE NAMED FONT). The font(F) path (GRAPE g_menu_pro.ctl:23-77, KWIC
outDev.esp:72, 622-669) is in the stand-in but unproven on the routes:
the injection font_option_dropped is caught by neither test_kwic_esp nor
test_fuzclust; KNOV's POS row_h 14 -> 16 and
atms_both re-measured, screens knov_11-12, txtstrct_3 and 5. Utter's body
text was reclassified: its window_pane draws are traces in the debugger
window, which names no font (NO_FONT). KWIC's two sites are pmacs_windows
made with no font (dbDM.esp:27, dtCompiler.esp:29; NO_FONT). The two rows
left need pmacs_window.esp, which the Pmacs agent holds: a follow-up.

Not fixed in the sweep (history): the same two classes carry GRAPE's and KWIC's
sheets and GRAPE's message windows, which the GRAPE and KWIC agents were
changing when the sweep ran; giving the pane the named font changes the
sheets' cell (16 dots for kanji_16) and so the click positions their
drivers pin.  Next step (no decision needed, the rule asks for it): after
those merges, standard_choice_window/popup_choice_window make their pane
in the font font/1 or set_font/2 gave, pmacs_window passes
set_label_font/2 to its pane, and KNOV's, TXTSTRCT's and ICOTEXT's POS
tables are measured again.  Where no font is named (utter's Tour windows,
the debugger's and the stand-ins' own menus, CAL's context-pane menu, the
MENDELS mixins test's kkr bar given font 0; Pmacs's converted text and
its KANAKAN menu, 2026-12-12, Pmacs being lost; the yen sign, kana and
kanji typed into the debugger's listener from the host's layout or input
method, 2026-12-14, simpos_live and test_live), the partner is the
choice.

### kanji_11.font

| | |
|---|---|
| file | `kanji_11.font`, 264,330 bytes, sha256 `7f328216072df836ba055b13b9cadfcc58b442785cd3de6eee2ee0cd14ab73e4` |
| built by | `python3 -I psi/kanji11_font.py build mplus_j12r.bdf psi/fonts/kanji_11.font` |
| records | 6,963 at 11 x 14, bias 3 (test_11's cell); no 0xffff record |
| source | `fonts_j/mplus_j12r.bdf` (sha256 `72bf51cd7266b2a4cb2ae07400b960c7d914eb8decfe9eee36fb77538ed109cd`) of M+ BITMAP FONTS 2.2.4 (COZ, 2002-2005; upstream https://mplus-fonts.osdn.jp/mplus-bitmap-fonts/ as debian/copyright names it), fetched 2026-12-12 as Debian's source tarball http://deb.debian.org/debian/pool/main/x/xfonts-mplus/xfonts-mplus_2.2.4.orig.tar.xz, sha256 `4c973ef85e3e17cb3894a6193b85256ca75aab94d01919175d308a76fa420b94` (the BDF is upstream's, unchanged) |
| terms | the archive's LICENSE_E and LICENSE_J, below: use, copy and distribute, modified or not, commercially or not |

M+ terms, `LICENSE_E` (verbatim, its header line and body):

```
M+ BITMAP FONTS            Copyright 2002-2005  COZ <coz@users.sourceforge.jp>

LICENSE

These fonts are free softwares.
Unlimited permission is granted to use, copy, and distribute it, with
or without modification, either commercially and noncommercially.
THESE FONTS ARE PROVIDED "AS IS" WITHOUT WARRANTY.
```

`LICENSE_J` (EUC-JP in the archive, here as UTF-8, unchanged):

```
これらのフォントはフリー（自由な）ソフトウエアです。
あらゆる改変の有無に関わらず、また商業的な利用であっても、自由にご利用、
複製、再配布することができますが、全て無保証とさせていただきます。
```

b_8_14.font is not copied into git: psi/kanji11_font.py held_partner reads
it from the tracked examds archive in memory, as kanji_font.py reads
grape_16 (the ICOT Free Software terms and NO WARRANTY text above apply).

## kanji_7.font: tiny_7's kana and kanji (2026-12-27, the cloud/integrate-1 merge)

HELIC-II (IFS No.54) gives its output window tiny_7.font when the demo is
not Japanese (held `LEGAL/ESP/LWindows.esp:61-66`, `LOutputWin.esp:15-16`),
and its English system writes Japanese there: the causation sentence of
the held `EXPLAIN/cbrtrans.esp` and the held English case base's
`theory= 因果関係条件説` (`LEGAL/CBR/KS/ENGLISH/case.kl1`). tiny_7 (HELD,
psdpim FONT.DIR, 7 or 8 x 9, bias 2) has no kana or kanji, so the suite's
sweep found 36 codes drawn as boxes in test_helic2.py once the merged tree
ran it. The rule's order: (1) tiny_7 lacks them; (2) the held 16-dot kana
and kanji (grape_16, kanji_16) cut to 8 lose more than the 16 -> 11 cut
already did (kanji_11.font above), and no held font of 7-10 dots has
kana or kanji; (3) Misaki Gothic, a free JIS X 0208 bitmap font drawn at
8 x 8 (its full-width glyphs 7 x 7, 6 dots above the baseline, 1 below),
taken as drawn and set on tiny_7's baseline. psi/windev.py
`Device.tiny_partner` draws a code tiny_7 lacks from it under id 252.
Label: OURS-SUBSTITUTE (glyphs), OURS (the file's layout).

| | |
|---|---|
| file | `kanji_7.font`, 179,650 bytes, sha256 `3bd60e5dc024bb2bec434dd0805c8c11d3665ae83a92fe8297e9993c422ba28a` |
| built by | `python3 -I psi/kanji7_font.py build misaki_gothic.bdf psi/fonts/kanji_7.font` |
| records | 6,784 at 8 x 9, bias 2: every JIS X 0208 code of the BDF that tiny_7 lacks; no 0xffff record |
| source | `misaki_gothic.bdf` (sha256 `28a8745552c844f7c73f11bdf4470225f5e08645a98c5404b2e25bb326a5cabd`) of 美咲フォント BDF 版 2021-05-05 (Num Kadoma), fetched 2026-12-27 from https://littlelimit.net/arc/misaki/misaki_bdf_2021-05-05.zip, sha256 `a275f173cf5935890f84d3e65d05b1bf73028e4d4bf41cb3de0ef3b5ebe8e217` (XLFD `-Kadoma-MisakiGothic-Regular-R-Normal--8-80-75-75-C-79-ISO10646-1`; codes mapped to JIS by EUC-JP) |
| terms | the archive's `misaki.txt` "ライセンス", below: use, copy and distribute, modified or not, commercially or not, no warranty |

Misaki terms, `misaki.txt` (verbatim):

```
　These fonts are free softwares.
　Unlimited permission is granted to use, copy, and distribute it, with or without modification, either commercially and noncommercially.
　THESE FONTS ARE PROVIDED "AS IS" WITHOUT WARRANTY.

　これらのフォントはフリー（自由な）ソフトウエアです。
　あらゆる改変の有無に関わらず、また商業的な利用であっても、自由にご利用、複製、再配布することができますが、全て無保証とさせていただきます。
```

Screens re-rendered: `docs/simpos/screens/helic2_5_case.png` (the output
window's RuleInfo line: janeがkenを海岸に放置しなければ ..., theory=
因果関係条件説, no boxes). The tests: psi/test_font_sweep.py TinyPartner.
