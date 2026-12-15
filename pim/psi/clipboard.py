#!/usr/bin/env python3
"""The host clipboard's text <-> the whiteboard's string (OURS, 2026-12-14).

The live view's clipboard bridge (tools/simpos_live.py, tools/winview):
the Mac's clipboard text is put on the SIMPOS whiteboard as a string
(psi/standin/whiteboard.esp), and a string written to the whiteboard by a
SIMPOS tool goes to the Mac's clipboard.  A SIMPOS string is 16-bit codes
(TR-061 PDF p6: "SIMPOS uses a 16-bit code based on JIS kanji-code").

  to_codes(text): the host's text -> codes
    - printable ASCII as the codes the keyboard gives it (tools/wininput.py
      jis/1: 'a' 0x2361, '.' 0x2125, ' ' 0x2121), so a paste reads as typing;
    - a line break (LF, CR LF or CR) 10, the line end the Pmacs stand-in's
      buffers keep (editor_text_buffer.esp: "a line ends at code 10");
      a tab 9;
    - any other character by its JIS X 0208 code (EUC-JP's two bytes less
      0x8080), so Japanese is kept;
    - a character with no JIS X 0208 code (JIS X 0212, emoji, ...) as the
      geta mark 〓 (0x222e), the JIS convention for a missing character.
  to_text(codes): the inverse: the keyboard's ASCII codes back to ASCII
    (so a full-width letter such as 'Ａ', whose JIS code is the typed 'A',
    comes back as 'A'),
    10 and 13 a line break, 9 a tab, a code below 0x80 itself, a JIS X
    0208 code its character, anything else 〓.
  term_text(term): the text of a whiteboard object for the host: a string
    by to_text; any other term (an object, a list, a number) as kl0 prints
    it (OWNER DECISION: how a non-text object reaches the Mac clipboard;
    the default, its printed form, is the text Pmacs's From Whiteboard
    puts in for it, whiteboard.esp text/3).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))

import wininput as W  # noqa: E402

GETA = 0x222e
ASCII = {W.jis(chr(c)): chr(c) for c in range(0x20, 0x7f)}


def to_codes(text):
    out = []
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    for ch in text:
        if ch == '\n':
            out.append(10)
        elif ch == '\t':
            out.append(9)
        elif ' ' <= ch <= '~':
            out.append(W.jis(ch))
        else:
            try:
                b = ch.encode('euc_jp')
            except UnicodeEncodeError:
                b = b''
            if len(b) == 2 and b[0] >= 0xa1 and b[1] >= 0xa1:
                out.append(((b[0] & 0x7f) << 8) | (b[1] & 0x7f))
            else:
                out.append(GETA)
    return out


def to_text(codes):
    out = []
    for c in codes:
        if c in (10, 13):
            out.append('\n')
        elif c == 9:
            out.append('\t')
        elif c in ASCII:
            out.append(ASCII[c])
        elif c < 0x80:
            out.append(chr(c))
        else:
            hi, lo = c >> 8, c & 0xff
            ch = '〓'
            if 0x21 <= hi <= 0x7e and 0x21 <= lo <= 0x7e:
                try:
                    ch = bytes([hi | 0x80, lo | 0x80]).decode('euc_jp')
                except UnicodeDecodeError:
                    pass
            out.append(ch)
    return ''.join(out)


def string(text):
    """the host's text as a kl0 16-bit string"""
    import kl0 as K
    s = K.Str('')
    s.set_codes(to_codes(text))
    return s


def term_text(term):
    import kl0 as K
    t = K.deref(term)
    if isinstance(t, K.Str):
        return to_text(t.codes())
    return str(t)


def selftest():
    s = 'ls -l ~/a_b.c\n日本語のテキスト、\ttab'
    assert to_text(to_codes(s)) == s, to_text(to_codes(s))
    # a full-width letter has the typed letter's code, so it comes back ASCII
    assert to_text(to_codes('ＡＢ')) == 'AB'
    assert to_codes('a.') == [0x2361, 0x2125]
    assert to_codes('é😀') == [GETA, GETA]
    assert to_text([0x467c, 0x4b5c, 10, 13]) == '日本\n\n'
    return 'ok'


if __name__ == '__main__':
    print(selftest())
