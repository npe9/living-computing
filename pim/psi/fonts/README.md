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

The fallback is opt-in per device. The KWIC driver sets it. Turned on for
every run, it moves the pins of the other apps that draw boxes today:
- test_cal_esp and test_gog_esp (screen dots);
- test_fuzclust (dots);
- test_kl1graph (its committed screens' sha256);
- test_espc test_win_pane, which pins the box itself.

Turning it on everywhere, and re-rendering and re-pinning those apps, is a
milestone of its own. It is listed as an open item in psi/readme/kwic_esp.md. Tests: `psi/test_kanji_font.py`
`test_default_font_fallback`; injection `default_font_fallback_off` in
`tools/injections/kanji_font.json`.

| codes | source, in the rule's order | label |
|---|---|---|
| test_11's 128 | test_11 itself (archive) | as before |
| JIS rows 0x21-0x28, 0x2b-0x2e, level 1 | (2) grape_16 (HELD, above), 16 x 16 scaled to 11 x 14 | OURS-SCALED of HELD |
| level 2 (0x5021-0x7426) | (3) Shinonome Gothic 16 (above), scaled the same way | OURS-SCALED of OURS-SUBSTITUTE |

Why scaled:
- font_13's own kanji are not held, and no held ICOT font has an 11 x 14 or
  14-dot JIS font. The held fonts searched are grape_16 and euod's
  key_font, both 16 x 16.
- Shinonome also has a 14-dot font (shnmk14), but it is 14 x 14, so it
  too would need scaling across, to 11. It is not on disk, so the 16-dot
  file already committed is used for all three ranges.
- Rank (2), a held font scaled, comes before (3) for the rows grape_16
  holds.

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
psi/sum.py, and psi/utter.py since 2026-12-11 (owner, "do recommended").

## GRAPE's boxes removed (2026-12-12, owner rule "Fonts")

GRAPE (psi/fuzclust.py, psi/readme/fuzclust.md "Past the average tree"
item 5) places its own held fonts; no file is added here. Two boxes on
its screens are gone, each glyph from source (1) of the rule, the held
font the program names at its own size:

| glyphs | label | source |
|---|---|---|
| the GRAPE mark in the main window's title (window.net:104; also sh_window.net:53, matrix.clu:126, 959) | HELD glyph; code 0x2020 INFERENCE; drawn as 0x2121, OURS alias | `fuzclust/install/grape_28.font` (IFS `solver-prover/simpos/fuzclust.tar.Z`, sha256 above; ICOT Free Software terms above): records 0x2020 and 0x2121 hold the same 28 x 24 dots bit for bit. The device index (winfb.jis_indexable) has no row 0x20, hence the alias |
| the message windows' kanji and kana (dispmsg.grape's help lines; the coordinator's message window and its title, g_menu_pro.ctl:17-25) | HELD | `fuzclust/install/grape_16.font` (the same archive), the font the program names in the create option font(F); before, they drew in the default font |

Still a box on GRAPE's screens: the status band's name of the selected
window, drawn in the status line's OURS test_11 (no kanji). The status
band is shared by every app (psi/standin/status_band.esp), so it is left
to that owner (FINDING).
