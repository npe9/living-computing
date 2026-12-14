# What to look for: PSI / SIMPOS software (ask list, 2026-12-13)

A one-page list for anyone who may hold PSI material: a museum, a
library, a former Mitsubishi or ICOT engineer, a former MELCOM PSI site.
It names concrete things a holder can check on a shelf or a disk, so a
quick look can answer it. Everything named here is cited in this
repository (`docs/esp_census.md`, `docs/simpos/subsystems/`,
`docs/icot_software_survey.md` §5.2).

日本語の要旨: PSI（MELCOM PSI, PSI-II, PSI-III, PSI/UX）用の SIMPOS（逐次型推論マシン
のオペレーティングシステム）および ESP 言語のソフトウェアを探しています。以下の
名前・ファイル・媒体のいずれかがお手元にあれば、内容の一覧（ラベルやディレクトリ一覧
だけでも）を教えていただけると大変助かります。

## 1. The machines and the system, by name

| Look for | Also written |
|---|---|
| PSI, PSI-II, PSI-III, MELCOM PSI, PSI/UX | 逐次型推論マシン, パーソナル逐次型推論マシン |
| SIMPOS (any version: 1.00, 1.5, 2.00, 2.20, 2.50, 2.52, 4.2, 5.1, 6.1, 7) | SIMPOS Version n.nn on the screen's status band |
| ESP (the language), Common ESP / CESP | ESP言語, 拡張自己記述型言語 |
| KL0 (the PSI's machine language) | KL0 マイクロプログラム |

## 2. Media and labels

- Cartridge tape (CMT), floppy disks, disk packs labelled SIMPOS, PSI,
  ESP, library, system, or a SIMPOS version number.
- Install, recovery or maintenance kits for MELCOM PSI (保守, 再インストール,
  システムディスク).
- On PSI/UX: a UNIX file system with `/usr/psi/simpos`.
- Printed manuals: SIMPOS user's or reference manuals, ESP manuals,
  window-system or librarian manuals (any edition). One title known only
  from a citation: 「MELCOM-PSI Extended Self-Contained Prolog説明書」
  (三菱電機, 1986).
- PSI machines named by host, such as `mzpsi003` and `mzpsi004` (a
  university's PSIs in 1995), and their backup cartridges.
- From ICOT's 1983-84 development: DEC-2060 (TOPS-20) backup tapes holding
  the ESP cross compiler, simulator and early SIMPOS sources, and the IPL
  flexible disks of partially linked modules (TR-087 §5.3; TR-086 p8;
  TM-143 p6).

## 3. Directory and file names (SIMPOS paths use `>`)

| Path or file | What it is |
|---|---|
| `>sys>simpos`, `>sys>library>`, `>sys>font>` (`kanji_16`, `kanji_24`, ...) | the system, its class library and fonts |
| `>sys>user>...` with `login.com` | user directories and the login command file |
| `*.esp` (source), `*.pak` (packages), `*.template`, `*.com` (command files) | ESP source, compiled packages, templates, scripts |
| `>sys>tcpip>net_config` | the network configuration |
| `FONT.DIR` | the font directory |

## 4. Class and package names (most wanted)

These are SIMPOS classes the surviving applications call but no copy
holds. Any file containing one of these words is worth a look.

| Name | Part of SIMPOS |
|---|---|
| `library_utility`, `librarian`, `librarian_class_generator` | the Librarian (the class library manager) |
| `coordinator`, `system_menu`, `whiteboard` | the desktop: menu, key table, the whiteboard |
| `pmacs`, `standard_editor`, `editor_text_buffer` | Pmacs, the editor |
| `debugger`, `inspector`, `interpreter` | the debugger, inspector, the ESP interpreter |
| `file_manipulator`, `permanent_directory` | files and directories |
| `spooler`, `printer` | the printer spooler |
| `window`, `basic_window`, `window_pane`, `standard_io_window`, `as_menu` | the window system |
| `error`, `throw`, `process` | errors, non-local exits, processes |
| `edips` | the Edips structure editor |
| mail / メール | SIMPOS e-mail (IPSJ national convention paper 114015) |
| `font_editor` | the font editor (on the system menu) |

## 5. What would help most, in order

1. Any SIMPOS system disk or tape, or a PSI/UX disk: the whole
   environment at once.
2. The cross-development host backups ICOT used to build SIMPOS: the
   DEC 2060 ("main-frame") cross system and the LSI-11/PDP-11/23 SVP it
   downloaded through (TR-087 PDF p10-11; TR-086 PDF p8; TM-143 PDF p6).
3. Common ESP distribution tapes, which may carry ported SIMPOS classes.
4. Manuals and listings, even partial.

A photograph of a label or a directory listing is enough to start. We do
not need the media itself unless the holder wishes to lend or copy it,
and nothing would be published without the holder's agreement and terms.
