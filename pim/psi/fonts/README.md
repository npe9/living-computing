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
