#!/usr/bin/env python3
"""The display device of the SIMPOS window stand-ins (OURS, 2026-11-25).

docs/simpos/window_environment_plan.md §4.1 puts the window classes in ESP
stand-ins (package simpos) over "one narrow device layer, written in
Python through the existing SIMPOS_MODELS hook in psi/kl0.py".  This file
is that hook's target.  It does no window management: the stand-ins
(psi/standin/window_pane.esp, standard_io_window.esp, pmacs_window.esp)
decide every rectangle, glyph position, scroll and cursor; they send the
primitives below and this device runs each one as ONE command of the
frozen winfb command set (psi/winfb.py, the H0/H1 contract), on one
winfb.Frame per machine.  That is the PSI/UX split the plan cites (Giho
9106 p86, PROSE: SIMPOS's window manager made the drawing requests and a
"SIMPOS window server" outside SIMPOS drew them), and it means that what
a live kl0 run drew is a winfb command stream: `stream_text()` replays
through `winfb.run_stream` (and so through bsv/WinFbBox.bsv's bench) to
the same frame.

THE SELECTORS (class methods of simpos##bitmap_display; the class name is
SIMPOS's, USAGE window.md §2.13 `get_mouse/2`; every selector and its
argument order here is OURS, as the plan §4.1 says it would be):

  :fill(#bitmap_display, X, Y, W, H, Op)            winfb `fill`
  :glyph(#bitmap_display, Font, Code, X, Y, Op)     winfb `glyph`
  :copy(#bitmap_display, SX, SY, W, H, DX, DY, Op)  winfb `copy`
  :line(#bitmap_display, X1, Y1, X2, Y2, Wd, Op)    winfb `line`, solid
  :line(#bitmap_display, X1, Y1, X2, Y2, Wd, St, Op) winfb `line`, style St
                                                    (window M8's rest: the
                                                    same frozen command,
                                                    its style operand used)
  :save(#bitmap_display, Id, X, Y, W, H, Base)      winfb `save` (window M7)
  :restore(#bitmap_display, Id, Op)                 winfb `restore` (M7)
  :read(#bitmap_display, X, Y, W, H, S, ^N)         winfb `read` (the
                                                    2026-11-26 extension):
                                                    its N words into the
                                                    string S from element 0
  :surface(#bitmap_display, frame)                  winfb `target` (step 3 of
  :surface(#bitmap_display, Base, Pitch, W, H)      m8_stops.md): both
                                                    surfaces, sent on change
  :show(#bitmap_display, Base, Pitch, W, H, DX, DY) the area copied to the
                                                    frame (target, copy)
  :load_font(#bitmap_display, File, ^Id, ^W, ^H)    the plan's font_load
  :default_font(#bitmap_display, ^Id, ^W, ^H)       OURS (see below)
  :bias(#bitmap_display, Font, Code, ^B)            the glyph record's bias
                                                    (f822 word 6): rows from
                                                    draw_string's Y to the
                                                    glyph's top (2026-11-26,
                                                    INFERENCE, psi/readme/window_m8-m11.md
                                                    "The PSI's line geometry")
  :get_size(#bitmap_display, ^W, ^H)                1280 x 944
  :save_words(#bitmap_display, ^N)                  the bitmap memory's
                                                    words (2026-12-13, OURS)

Op is an atom: set, reset, exclusive_or (W§2.5's drawing operations),
copy, reverse (W§2.5's transfer operations).  save/restore (window M7,
2026-11-25) are the save areas of TM-225 p10 / TM-126 p5 (PROSE, window.md
§4.1: "a hidden window's image is kept in a per-window save area in bitmap
memory"): the slot Id (0-15) and the word Base in the device's bitmap memory
(1,310,720 words since 2026-12-13, SAVE_WORDS below; 65,536 on the
board) are chosen by the ESP stand-in standin/save_memory.esp, not
here; a slot or area the memory cannot hold is winfb's BADSAVE, so a
Refusal, and a restore of a slot never saved is NOSAVE, also a Refusal.  A refused command (winfb
status BADOP, BADFONT, BADSAVE, NOSAVE) is a kl0 Refusal: nothing is ever
dropped silently.  MISSING (a code the font lacks) draws the font's 0xffff
box and succeeds, so a gap shows on the screen (the plan §1.4).

Fonts.  `load_font` reads a file of the mounted file system
(psi/simpos_fs.py places psdpim's FONT.DIR under `font:`, HELD
placement) and decodes it as f822 (winfb.Font, the plan §1.4, MEASURED).
A file whose words are test_11's gets id 0 and any other font a new id,
entered in the frame's font table (winfb's 2026-12-09 extension, OURS),
so its glyphs are drawn: font:kanji_16.font (psi/kanji_font.py).  Until
2026-12-09 the command set drew only font 0 (winfb's freeze) and another
font's glyphs refused; bsv/WinFbBox.bsv still holds test_11 only.  The cell the
stand-ins step by is the font's space character (16#2121), as TM-115
p16-17 says the cursor size is reset from it (PROSE, window.md §2.2).
`default_font` answers test_11 straight from the archive: it is the OURS
substitute for the window's default font_13, which is not held (the plan
§1.4), used only when a window is drawn before any set_font/2.

Screen.  winfb's frame is 1,280 x 1,024 (OURS, hardware plan §2.1);
get_size answers the logical 1,280 x 944 (INFERENCE, the plan §1.1: TM-785
p9 and kl1graph's full-screen window); the rows below 944 are left for the
status band (status_band.esp, window M6).

Views (the plan §4.2): `png_bytes` (a 1-bit PNG at the frame's real
size, stdlib zlib; 0 = black in PNG greyscale, so the frame's bits are
inverted), `read_cells` (the text of a window read back from the
FRAMEBUFFER by matching each cell against the font's glyphs, so a
transcript proves dots, not a shadow), `stream_text` and `pbm_sha256`.

Use:  python3 -I psi/windev.py png IN.pbm OUT.png     (any winfb PBM)
The live screens are made by psi/winshot.py; the tests are
psi/test_espc.py `test_win_*`.

The tee (window M11, OURS): Device.tees is a list of sinks, each called
with (op, operands) after every command is run; tools/simpos_live.py uses
it to drive the viewer tools/winview from a live kl0 run (psi/test_live.py).
"""
import hashlib
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import winfb  # noqa: E402

SCREEN_W, SCREEN_H = 1280, 944          # INFERENCE (module docstring)
OPS = {'set': 0, 'reset': 1, 'exclusive_or': 2, 'copy': 3, 'reverse': 4}
SPACE = 0x2121
PARTNER_ID = 255        # the default font's kanji partner (Device.partner), OURS
HELD_PARTNER_ID = 254   # its held partner ahead of it, b_8_14's row 0x21 symbols
SCALED_ID = 253         # the last rung: kanji_16 scaled (scaled_font, below)
TINY_PARTNER_ID = 252   # tiny_7.font's kana/kanji partner, Misaki (psi/kanji7_font.py), OURS


# The bitmap memory of the devices made here (2026-12-13, owner: the
# 65,536-word limit "seems wrong"): the software model's, winfb.SAVE_WORDS
# (1,310,720 words, 16 frames: INFERENCE within TM-225 p10's "several to
# several tens of times" the frame memory).  tools/win_kl0_host.py, whose
# device log is sent to the board (bsv/WinFbBox.bsv's 65,536-word block
# RAM), sets it to winfb.BOARD_SAVE_WORDS before its first device; the
# allocator (standin/save_memory.esp) asks save_words/2 for the size, so it
# never hands out a base the device cannot hold.  A base past 65,535 goes
# out in winfb's WIDE BASE form (target_args, save/7 below).
SAVE_WORDS = winfb.SAVE_WORDS


def target_args(which, area):
    """winfb `target` operands for WHICH and AREA (base, pitch, w, h)."""
    base, pitch, w, h = area
    a, c = winfb.wide_base(which, base)
    return [a, 1, c, pitch, w, h]


class Device:
    """One machine's screen: a winfb frame and the commands run on it."""

    def __init__(self, save_words=None):
        # the bitmap memory: SAVE_WORDS (below) unless given
        self.frame = winfb.Frame(winfb.test_11(), SAVE_WORDS if save_words is None else save_words)
        self.log = []                   # [(op byte, [A..F])], in order
        self.fonts = []                 # id -> winfb.Font (id 0 test_11)
        self.aim = None                 # the surface drawn on: None = the frame
        self.tees = []                  # the tee (window M11, OURS): see run()
        # the default font's missing glyphs (KWIC round two's opt-in, below):
        # since the font sweep's merge (2026-12-12) every device takes the
        # whole ladder (partner/3); the flag is kept for psi/kwic_esp.py
        self.fallback = True

    def run(self, prim, rop, args):
        op = prim << 4 | rop
        args = list(args) + [0] * (6 - len(args))
        st = self.frame.command(op, args)
        self.log.append((op, args))
        # the tee (window M11's live view, 2026-11-26, OURS): every command
        # run here, in order, also goes to each sink in `tees` as (op, the
        # six operands); tools/simpos_live.py runs them on its own frame,
        # whose dots go to tools/winview.  The log and the stream are not
        # touched by it.
        for t in self.tees:
            t(op, list(args))
        return st

    def aim_at(self, area):
        """M8 stops step 3: the destination and source surfaces both set
        to AREA ((base, pitch, w, h), or None = the frame) as winfb target
        records, sent only when the surface changes, so a run that draws
        only on the frame streams what it streamed before."""
        if area == self.aim:
            return winfb.OK
        for which in (0, 1):
            a = [which, 0, 0, 0, 0, 0] if area is None else target_args(which, area)
            st = self.run(winfb.TARGET, 0, a)
            if st != winfb.OK:
                return st
        self.aim = area
        return winfb.OK

    def stream_text(self):
        return ''.join(winfb.line_of(op, a) + '\n' for op, a in self.log) + \
            winfb.line_of(winfb.END << 4, []) + '\n'

    def font_id(self, font):
        if font.words == winfb.test_11().words:
            return 0
        for i, f in enumerate(self.fonts):
            if i and f.words == font.words:
                return i
        if not self.fonts:
            self.fonts.append(winfb.test_11())
        self.fonts.append(font)
        # the 2026-12-09 extension (winfb's header): the frame draws it
        self.frame.fonts[len(self.fonts) - 1] = font
        return len(self.fonts) - 1

    def font_table(self):
        """{id: Font} of the fonts loaded (ids >= 1), for winfb.run_stream
        and for a tee's own frame."""
        out = {i: f for i, f in enumerate(self.fonts) if i}
        for pid in (TINY_PARTNER_ID, SCALED_ID, HELD_PARTNER_ID, PARTNER_ID):
            if pid in self.frame.fonts:
                out[pid] = self.frame.fonts[pid]
        return out

    def partner(self, fid, code, log=True):
        """The font id to draw CODE of font FID with: FID itself, or, for a
        code the default font (id 0, test_11) lacks that kanji_11.font
        holds, the partner's id PARTNER_ID (the font sweep, 2026-12-12,
        OURS; psi/kanji11_font.py).  The partner is entered in the frame's
        font table at its first use, under a fixed id, so the ids
        load_font/5 gives are not moved."""
        if fid != 0:
            return self.tiny_partner(fid, code, log)
        if code in winfb.test_11().records:
            return fid
        import kanji11_font
        h = kanji11_font.held_partner()
        if code in h.records:               # held first (the rule's rung 2)
            pid, f = HELD_PARTNER_ID, h
        elif code in kanji11_font.font().records:   # rung 3, a free JIS font
            pid, f = PARTNER_ID, kanji11_font.font()
        elif winfb.jis_indexable(code) and code in scaled_font().records:
            # rung 4: the held kanji_16 scaled (KWIC round two's
            # scaled_font): the PSI extension rows 0x2b-0x2e M+ lacks
            pid, f = SCALED_ID, scaled_font()
        else:
            return fid
        self.frame.fonts[pid] = f
        # audited apart from the missing glyphs: WINFB_PARTNER_LOG=PATH gets
        # a line a draw, as winfb's WINFB_MISSING_LOG (tools/font_sweep.py)
        path = os.environ.get('WINFB_PARTNER_LOG') if log else None
        if path:
            ctx = winfb.CONTEXT() if callable(winfb.CONTEXT) else winfb.CONTEXT
            app = os.environ.get('WINFB_APP') or os.path.basename(sys.argv[0] or '?')
            with open(path, 'a') as fh:
                fh.write('%s %s %04x - - - %s\n' % (app, f.name, code, str(ctx).replace(' ', '_')))
        return pid

    def tiny_partner(self, fid, code, log=True):
        """FID itself, or, for a code held tiny_7.font lacks that kanji_7.font
        holds, TINY_PARTNER_ID (2026-12-27, OURS; psi/kanji7_font.py: HELIC-II's
        English output window, held LWindows.esp:61-66, writes kana and kanji
        in tiny_7)."""
        f = self.fonts[fid] if 0 < fid < len(self.fonts) else None
        if f is None or code in f.records or not is_tiny_7(f):
            return fid
        import kanji7_font
        p = kanji7_font.font()
        if code not in p.records:
            return fid
        self.frame.fonts[TINY_PARTNER_ID] = p
        path = os.environ.get('WINFB_PARTNER_LOG') if log else None
        if path:
            ctx = winfb.CONTEXT() if callable(winfb.CONTEXT) else winfb.CONTEXT
            app = os.environ.get('WINFB_APP') or os.path.basename(sys.argv[0] or '?')
            with open(path, 'a') as fh:
                fh.write('%s %s %04x - - - %s\n' % (app, p.name, code, str(ctx).replace(' ', '_')))
        return TINY_PARTNER_ID


_TINY_7 = []


def is_tiny_7(font):
    """FONT is the held tiny_7.font (its words, as Device.font_id compares)"""
    if not _TINY_7:
        import kanji7_font
        try:
            _TINY_7.append(kanji7_font.tiny_7().words)
        except Exception:                   # no >sys>font here: no tiny_7 to match
            _TINY_7.append(None)
    return font.words == _TINY_7[0]


def device(m):
    """The device of kl0 machine M (made at its first use; it lives as long
    as the machine, across m.reset(), as a screen does)."""
    d = getattr(m, 'windev', None)
    if d is None:
        d = m.windev = Device()
    return d


# The default font's missing glyphs (owner rule, 2026-12-12, "Fonts have to
# be restored to the greatest fidelity possible. Don't leave boxes.",
# pim/tools/agent_rules.md "Fonts"; first case KWIC, IFS No.47: the status
# band's kanji process name and the shell's full-width quote).  The
# default font (id 0) is test_11, the OURS substitute for font_13 (not
# held), with 128 glyphs: JIS row 0x23 and part of row 0x21 at 11 x 14.  A
# code it lacks drew its 0xffff box.  Now such a code is drawn from
# psi/fonts/kanji_16.font (HELD grape_16 glyphs for the symbol rows and
# level 1, Shinonome for level 2: psi/fonts/README.md), each 16 x 16 glyph
# scaled to test_11's cell, 11 x 14 with its bias (OURS-SCALED: the
# rule's source (2)/(3) scaled, (4); font_13's own kanji are not held).
# The scaled glyphs are a font of their own, entered in the frame's font
# table at the first missing code (Device.font_id), and the GLYPH command
# is sent with its id.  OPT-IN per device (Device.fallback, set by the
# KWIC driver, psi/kwic_esp.py, 2026-12-12): turned on for every run it
# moves the pins of the other apps that draw boxes today (test_cal_esp,
# test_fuzclust, test_gog_esp, test_kl1graph's committed screens,
# test_espc test_win_pane's pinned box), which is a milestone of its own
# (psi/fonts/README.md).
KANJI_FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts', 'kanji_16.font')
_SCALED = []


def scaled_font():
    """The kanji_16 glyphs scaled to test_11's cell (above), a winfb.Font
    built as f822 words: PER glyphs to a band of the strip, glyph i at
    x = 11 (i mod PER), y = 14 (i div PER).  Scaling: a
    target dot is set when at least half of the source dots it covers are
    (area sampling, OURS)."""
    if _SCALED:
        return _SCALED[0]
    with open(KANJI_FONT, 'rb') as fh:
        src = winfb.Font(fh.read())
    base = winfb.test_11()
    cw, ch = cell_of(base)
    bias = base.records[SPACE][4]
    have = set(base.records)
    codes = sorted(c for c in src.records if c not in have and c != 0xffff)
    n = len(codes)
    per = 400
    strip = per * cw
    wpr = (strip + 15) // 16
    height = ch * ((n + per - 1) // per)
    rows = [0] * height
    recs = []
    for i, c in enumerate(codes):
        gx, gy, gw, gh, _b = src.records[c]
        g = [src.bits(gx, gy, gw, j) for j in range(gh)]
        for ty in range(ch):
            y0, y1 = ty * gh / ch, (ty + 1) * gh / ch
            for tx in range(cw):
                x0, x1 = tx * gw / cw, (tx + 1) * gw / cw
                on = tot = 0.0
                for sy in range(int(y0), min(gh, int(y1 + 0.999))):
                    fy = min(y1, sy + 1) - max(y0, sy)
                    for sx in range(int(x0), min(gw, int(x1 + 0.999))):
                        a = fy * (min(x1, sx + 1) - max(x0, sx))
                        if a <= 0:
                            continue
                        tot += a
                        if (g[sy] >> (gw - 1 - sx)) & 1:
                            on += a
                if tot and on * 2 >= tot:
                    rows[ch * (i // per) + ty] |= 1 << (wpr * 16 - 1 - ((i % per) * cw + tx))
        recs.append((c, (i % per) * cw, ch * (i // per), cw, ch, bias))
    words = [0xf822, 0, 0, 0, n, strip, height] + [0] * 14
    words[13], words[14] = cw, ch
    for c, x, y, w, h, b in recs:
        words += [c, x, y, w, h, b, 0, 0]
    for r in rows:
        words += [(r >> (16 * (wpr - 1 - k))) & 0xffff for k in range(wpr)]
    f = winfb.Font(struct.pack('>%dH' % len(words), *words))
    f.name = 'kanji_16_scaled.font'     # the font sweep's logs (OURS name)
    _SCALED.append(f)
    return f


def fallback(d, fid, code):
    """(font id, code) GLYPH draws: since the font sweep's merge
    (2026-12-12) Device.partner's ladder (held b_8_14, M+ kanji_11, then
    this scaled font), for every device; before, the scaled font alone,
    on KWIC's device only"""
    if not d.fallback:
        return fid
    return d.partner(fid, code)


def cell_of(font):
    rec = font.records.get(SPACE)
    if rec is None:
        return font.words[13], font.words[14]
    return rec[2], rec[3]


def callers(m, depth=40):
    """The class drawing (the code at m.pc) and the first caller outside
    the simpos## stand-ins, as 'stand-in<-caller' (the font sweep's log)."""
    def cid(pc):
        return str(getattr(pc[0], 'id', pc[0])).split(':')[0]
    pc = getattr(m, 'pc', None)
    if not pc or pc[0] == 'halt':
        return '?'
    first, outer = cid(pc), None
    k, n = getattr(m, 'cont', None), 0
    if os.environ.get('WINFB_STACK'):           # the whole chain, for a reading
        out = [first]
        while k and k != ('halt',) and n < depth:
            out.append('%s@%x' % (cid(k), k[1]))
            env = k[2]
            k = env.cont if env is not None else None
            n += 1
        return '<-'.join(out)
    while k and k != ('halt',) and n < depth:
        c = cid(k)
        if not c.startswith('simpos##') and not c.startswith('<'):
            outer = c
            break
        env = k[2]
        k = env.cont if env is not None else None
        n += 1
    return first + ('<-' + outer if outer else '')


# ------------------------------------------------------------- the models
def install(models, K):
    """Add the device's selectors to kl0's SIMPOS_MODELS.  K is the kl0
    module object (passed in: kl0 may be __main__)."""
    D = 'simpos##bitmap_display'

    def ints(m, n, what, base=None):
        # BASE: the index of a bitmap-memory base argument, which may run
        # to the device's memory size (the WIDE BASE, winfb's header)
        out = []
        for i in range(n):
            v = K.deref(m.x[i])
            if isinstance(v, K.Var):
                raise K.Refusal('unbound argument', 'bitmap_display %s: argument %d unbound' % (what, i + 1))
            top = len(device(m).frame.save) - 1 if i == base else 0xffff
            if not isinstance(v, int) or not 0 <= v <= top:
                raise K.Refusal('simpos', 'bitmap_display %s: argument %d is %r, not a dot coordinate' % (what, i + 1, v))
            out.append(v)
        return out

    def op_of(m, i, what):
        v = K.deref(m.x[i])
        if not isinstance(v, K.Atom) or v.name not in OPS:
            raise K.Refusal('simpos', 'bitmap_display %s: operation %r' % (what, v))
        return OPS[v.name]

    def check(st, what):
        if st not in (winfb.OK, winfb.MISSING):
            raise K.Refusal('simpos', 'bitmap_display %s: winfb status %d' % (what, st))

    def fill(m):
        a = ints(m, 4, 'fill/6')
        check(device(m).run(winfb.FILL, op_of(m, 4, 'fill/6'), a), 'fill/6')
        return m.proceed()

    def glyph(m):
        a = ints(m, 4, 'glyph/6')
        # the callers, for winfb's missing-glyph counter (the font sweep):
        # computed only when a glyph is missing
        winfb.CONTEXT = lambda: callers(m)
        d = device(m)
        a[0] = d.partner(a[0], a[1])
        check(d.run(winfb.GLYPH, op_of(m, 4, 'glyph/6'), a), 'glyph/6')
        winfb.CONTEXT = None
        return m.proceed()

    def glyph_width(m):
        """celplace (IFS No.57, 2026-12-27; OURS): :glyph_width(#bitmap_display,
        Font, Code, ^W), the width of the glyph itself, for a label in a font
        whose glyphs differ (basic_window.esp titled/3); a code the font has
        not: the cell's"""
        a = ints(m, 2, 'glyph_width/4')
        f = device(m).fonts[a[0]] if a[0] else winfb.test_11()
        rec = f.records.get(a[1])
        return m.proceed() if m.unify(m.x[2], rec[2] if rec else cell_of(f)[0]) else m.fail()

    def transformed(m):
        """celplace (IFS No.57, 2026-12-27; OURS): :transformed(#bitmap_display,
        S, Wd, Ht, {A,B,C,D,E,F}, ^S1, ^Wd1, ^Ht1): the image S (window_pane
        read_in/6's: a row ceil(Wd/16) words, 1 white) with each black dot
        (x, y) put at (A x + B y + C, D x + E y + F), for as_graphics.esp
        copy/9 with a matrix"""
        src, mat = K.deref(m.x[0]), [K.deref(v) for v in K.deref(m.x[3]).args]
        wd, ht = K.deref(m.x[1]), K.deref(m.x[2])
        if not all(isinstance(v, int) for v in mat + [wd, ht]):
            raise K.Refusal('simpos', 'copy/9 with the matrix %r' % (mat,))
        codes, wpr, dots = src.codes(), (wd + 15) // 16, set()
        for y in range(ht):
            for x in range(wd):
                if not codes[y * wpr + x // 16] >> (15 - x % 16) & 1:
                    dots.add((mat[0] * x + mat[1] * y + mat[2], mat[3] * x + mat[4] * y + mat[5]))
        dots = {d for d in dots if min(d) >= 0}
        w1, h1 = [max((d[i] for d in dots), default=0) + 1 for i in (0, 1)]
        wpr1 = (w1 + 15) // 16
        out = [0xffff] * (wpr1 * h1)
        for x, y in dots:
            out[y * wpr1 + x // 16] &= ~(1 << (15 - x % 16))
        s = K.Str('')
        s.set_codes(out)
        return m.proceed() if m.unify(m.x[4], s) and m.unify(m.x[5], w1) and m.unify(m.x[6], h1) else m.fail()

    def copy(m):
        a = ints(m, 6, 'copy/8')
        check(device(m).run(winfb.COPY, op_of(m, 6, 'copy/8'), a), 'copy/8')
        return m.proceed()

    def line(m):
        a = ints(m, 5, 'line/7')
        check(device(m).run(winfb.LINE, op_of(m, 5, 'line/7'), a + [0xffff]), 'line/7')
        return m.proceed()

    def styled(m):
        # window M8's rest: the frozen line with its style operand (winfb
        # `line`'s F, a 16-bit dash pattern; bsv/WinFbBox.bsv's lStyle):
        # the stand-ins draw fill patterns and images as styled lines
        a = ints(m, 6, 'line/8')
        check(device(m).run(winfb.LINE, op_of(m, 6, 'line/8'), a), 'line/8')
        return m.proceed()

    def save(m):
        a = ints(m, 6, 'save/7', base=5)
        if a[0] > 0xff:
            # the wide form keeps the id's low byte (winfb's header): an id
            # past it is no slot, refused as winfb refuses id >= 16
            raise K.Refusal('simpos', 'bitmap_display save/7: winfb status %d' % winfb.BADSAVE)
        a[0], a[5] = winfb.wide_base(a[0], a[5])
        check(device(m).run(winfb.SAVE, 0, a), 'save/7')
        return m.proceed()

    def restore(m):
        a = ints(m, 1, 'restore/3')
        check(device(m).run(winfb.RESTORE, op_of(m, 1, 'restore/3'), a), 'restore/3')
        return m.proceed()

    def read(m):
        # the 2026-11-26 extension (psi/winfb.py's header, OURS): winfb
        # `read`'s words written into the string S from element 0, all in
        # one set_codes (kl0's Str decodes its whole text on every access);
        # N answers their count.  read(#bitmap_display, X, Y, W, H, S, ^N)
        a = ints(m, 4, 'read/7')
        s = K.deref(m.x[4])
        if not isinstance(s, K.Str):
            raise K.Refusal('simpos', 'bitmap_display read/7: %r is not a string' % (s,))
        d = device(m)
        d.frame.reads = []
        check(d.run(winfb.READ, 0, a), 'read/7')
        words, d.frame.reads = d.frame.reads, []
        codes = s.codes()
        if len(codes) < len(words):
            raise K.Refusal('simpos', 'bitmap_display read/7: %d words into a string of %d'
                            % (len(words), len(codes)))
        codes[:len(words)] = words
        s.set_codes(codes)
        return m.proceed() if m.unify(m.x[5], len(words)) else m.fail()

    def aimed(m, area, what):
        st = device(m).aim_at(area)
        if st != winfb.OK:
            raise K.Refusal('simpos', 'bitmap_display %s: winfb status %d' % (what, st))
        return m.proceed()

    def surface_frame(m):
        # M8 stops step 3 (OURS): surface(#bitmap_display, frame): fill,
        # glyph, line, copy and read act on the frame again
        v = K.deref(m.x[0])
        if not (isinstance(v, K.Atom) and v.name == 'frame'):
            raise K.Refusal('simpos', 'bitmap_display surface/2: %r is not frame' % (v,))
        return aimed(m, None, 'surface/2')

    def surface_area(m):
        # M8 stops step 3 (OURS): surface(#bitmap_display, Base, Pitch, W,
        # H): they act on that area of bitmap memory (winfb's target, the
        # 2026-11-26 extension) until the next surface/2 or /5
        return aimed(m, tuple(ints(m, 4, 'surface/5', base=0)), 'surface/5')

    def source_area(m):
        # cbcdss (2026-12-27, OURS): source(#bitmap_display, Base, Pitch, W,
        # H): copies and reads take their dots from that area while the
        # destination stays as surface/5 aimed it, until the next surface/2
        # or /5 (winfb's target 1; no new device command)
        area = tuple(ints(m, 4, 'source/5', base=0))
        d = device(m)
        check(d.run(winfb.TARGET, 0, target_args(1, area)), 'source/5')
        d.aim = ('source', area)
        return m.proceed()

    def show(m):
        # M8 stops step 3 (OURS): show(#bitmap_display, Base, Pitch, W, H,
        # DX, DY): the area's W x H dots copied to the frame at (DX, DY);
        # the surfaces are the frame after it
        base, pitch, w, h, dx, dy = ints(m, 6, 'show/7', base=0)
        d = device(m)
        check(d.run(winfb.TARGET, 0, target_args(1, (base, pitch, w, h))), 'show/7')
        check(d.run(winfb.TARGET, 0, [0, 0, 0, 0, 0, 0]), 'show/7')
        check(d.run(winfb.COPY, OPS['copy'], [0, 0, w, h, dx, dy]), 'show/7')
        check(d.run(winfb.TARGET, 0, [1, 0, 0, 0, 0, 0]), 'show/7')
        d.aim = None
        return m.proceed()

    def show_part(m):
        # the TM-134 tutorial (2026-12-03, OURS): show_part(#bitmap_display,
        # Base, Pitch, W, H, SX, SY, CW, CH, DX, DY): the CW x CH dots at
        # (SX, SY) of the area (Base, Pitch, W, H) copied to the frame at
        # (DX, DY); keep_part/11 the other way, the frame's CW x CH dots at
        # (SX, SY) copied into the area at (DX, DY).  Both are the
        # 2026-11-26 extension's target and copy (no new device command);
        # the surfaces are the frame after them.  standin/save_memory.esp
        # drawn_below/6 and kept_below/6 (the hidden-part lift).
        return part(m, 'show_part/11', 1)

    def keep_part(m):
        return part(m, 'keep_part/11', 0)

    def part(m, what, which):
        base, pitch, w, h, sx, sy, cw, ch, dx, dy = ints(m, 10, what, base=0)
        d = device(m)
        check(d.run(winfb.TARGET, 0, target_args(which, (base, pitch, w, h))), what)
        check(d.run(winfb.TARGET, 0, [1 - which, 0, 0, 0, 0, 0]), what)
        check(d.run(winfb.COPY, OPS['copy'], [sx, sy, cw, ch, dx, dy]), what)
        check(d.run(winfb.TARGET, 0, [which, 0, 0, 0, 0, 0]), what)
        d.aim = None
        return m.proceed()

    def answer(m, base, font_id, font):
        w, h = cell_of(font)
        ok = (m.unify(m.x[base], font_id) and m.unify(m.x[base + 1], w)
              and m.unify(m.x[base + 2], h))
        return m.proceed() if ok else m.fail()

    def load_font(m):
        f = K.deref(m.x[0])
        if not isinstance(f, K.Instance):
            raise K.Refusal('simpos', 'bitmap_display load_font/5 on %r, not a file' % (f,))
        name = m.get_slot(f, 'full_name')
        if not isinstance(name, K.Str):
            raise K.Refusal('simpos', 'bitmap_display load_font/5: %r has no full name' % (f,))
        import simpos_fs
        raw = simpos_fs.raw_of(name.text.rsplit('.', 1)[0])
        if raw is None:
            raise K.Refusal('simpos', 'bitmap_display load_font/5: %s holds no bytes here' % name.text)
        try:
            font = winfb.Font(raw)
        except ValueError:
            return m.fail()             # not an f822 font: create/3 fails
        # its file name, no version, for winfb's missing-glyph counter
        font.name = name.text.rsplit('.', 1)[0].rsplit('>', 1)[-1]
        return answer(m, 1, device(m).font_id(font), font)

    def default_font(m):
        return answer(m, 0, 0, winfb.test_11())

    def kanji_font(m):
        # the font sweep (2026-12-12, OURS): kanji_16.font's id and cell,
        # entered in the font table as load_font/5 would enter it, for a
        # stand-in that draws a code its own font lacks with the held
        # 16-dot glyph (status_band.esp)
        import kanji_font as KF
        f = KF.font()
        f.name = KF.NAME
        return answer(m, 0, device(m).font_id(f), f)

    def has_glyph(m):
        # the font sweep (OURS): succeeds when font Id holds Code (a query,
        # no command sent)
        fid, code = ints(m, 2, 'has_glyph/3')
        d = device(m)
        font = winfb.test_11() if fid == 0 else d.frame.fonts.get(fid)
        ok = font is not None and code in font.records and (fid or winfb.jis_indexable(code))
        return m.proceed() if ok else m.fail()

    def save_words(m):
        # 2026-12-13 (OURS): the device's bitmap memory in words, for the
        # allocator (standin/save_memory.esp allocate/3, save/6)
        if not m.unify(m.x[0], len(device(m).frame.save)):
            return m.fail()
        return m.proceed()

    def get_size(m):
        ok = m.unify(m.x[0], SCREEN_W) and m.unify(m.x[1], SCREEN_H)
        return m.proceed() if ok else m.fail()

    def bias(m):
        # a query only, no command sent: the f822 record's sixth word (the
        # missing-glyph box's for a code the font lacks, as `glyph` draws)
        fid, code = ints(m, 2, 'bias/4')
        d = device(m)
        font = winfb.test_11() if fid == 0 else (d.fonts[fid] if fid < len(d.fonts) else None)
        if font is None:
            raise K.Refusal('simpos', 'bitmap_display bias/4: no font %d' % fid)
        pid = d.partner(fid, code, log=False)
        if pid != fid:
            font = d.frame.fonts[pid]
        rec = font.records.get(code) if (fid or winfb.jis_indexable(code)) else None
        if rec is None:
            rec = font.records.get(0xffff)
        return m.proceed() if m.unify(m.x[2], rec[4] if rec else 0) else m.fail()

    models.update({
        (D, 'class', 'fill', 6): fill,
        (D, 'class', 'glyph', 6): glyph,
        (D, 'class', 'glyph_width', 4): glyph_width,
        (D, 'class', 'transformed', 8): transformed,
        (D, 'class', 'bias', 4): bias,
        (D, 'class', 'kanji_font', 4): kanji_font,
        (D, 'class', 'has_glyph', 3): has_glyph,
        (D, 'class', 'copy', 8): copy,
        (D, 'class', 'line', 7): line,
        (D, 'class', 'line', 8): styled,
        (D, 'class', 'save', 7): save,
        (D, 'class', 'restore', 3): restore,
        (D, 'class', 'read', 7): read,
        (D, 'class', 'surface', 2): surface_frame,
        (D, 'class', 'surface', 5): surface_area,
        (D, 'class', 'source', 5): source_area,
        (D, 'class', 'show', 7): show,
        (D, 'class', 'show_part', 11): show_part,
        (D, 'class', 'keep_part', 11): keep_part,
        (D, 'class', 'load_font', 5): load_font,
        (D, 'class', 'default_font', 4): default_font,
        (D, 'class', 'get_size', 3): get_size,
        (D, 'class', 'save_words', 2): save_words,
    })


# -------------------------------------------------------------- the views
def pbm_sha256(frame):
    return hashlib.sha256(frame.pbm()).hexdigest()


def png_bytes(frame, height=None):
    """FRAME (a winfb.Frame) as a 1-bit greyscale PNG (stdlib only)."""
    h = winfb.H if height is None else height
    nb = winfb.W // 8
    full = (1 << winfb.W) - 1
    raw = b''.join(b'\x00' + (full ^ r).to_bytes(nb, 'big') for r in frame.rows[:h])

    def chunk(kind, data):
        return (struct.pack('>I', len(data)) + kind + data +
                struct.pack('>I', zlib.crc32(kind + data) & 0xffffffff))
    return (b'\x89PNG\r\n\x1a\n' +
            chunk(b'IHDR', struct.pack('>IIBBBBB', winfb.W, h, 1, 0, 0, 0, 0)) +
            chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


def png_rows(data):
    """The frame rows of a PNG png_bytes wrote (for the round-trip check)."""
    assert data[:8] == b'\x89PNG\r\n\x1a\n'
    i, idat, w, h = 8, b'', None, None
    while i < len(data):
        n = struct.unpack('>I', data[i:i + 4])[0]
        kind, body = data[i + 4:i + 8], data[i + 8:i + 8 + n]
        if kind == b'IHDR':
            w, h, depth, ctype = struct.unpack('>IIBB', body[:10])
            assert (depth, ctype) == (1, 0)
        elif kind == b'IDAT':
            idat += body
        i += 12 + n
    raw = zlib.decompress(idat)
    nb = w // 8
    full = (1 << w) - 1
    rows = []
    for j in range(h):
        line = raw[j * (nb + 1):(j + 1) * (nb + 1)]
        assert line[0] == 0
        rows.append(full ^ int.from_bytes(line[1:], 'big'))
    return rows


def glyph_table(font):
    """{cell bits: code} for every glyph of FONT (one int per cell)."""
    out = {}
    for code in sorted(font.records):
        gx, gy, gw, gh, _ = font.records[code]
        v = 0
        for j in range(gh):
            v = (v << gw) | font.bits(gx, gy, gw, j)
        out.setdefault((gw, gh, v), code)
    return out


def read_cells(frame, x, y, cols, rows, font=None):
    """The text in the COLS x ROWS cells from (X, Y) of FRAME, read back
    from its dots: each cell is matched against the font's glyphs (and
    their inverse, which is how the block cursor shows: '#' marks a cursor
    over a blank cell, a lower-case glyph read inverted is wrapped in
    '[ ]').  '?' is a cell that matches no glyph.  -> list of strings,
    trailing blanks stripped."""
    import ptfdump as P
    font = font or winfb.test_11()
    cw, ch = cell_of(font)
    table = glyph_table(font)
    full = (1 << cw) - 1
    out = []
    for r in range(rows):
        s = ''
        for c in range(cols):
            px, py = x + c * cw, y + r * ch
            v = 0
            for j in range(ch):
                v = (v << cw) | ((frame.rows[py + j] >> (winfb.W - px - cw)) & full)
            inv = v ^ ((1 << (cw * ch)) - 1)
            if v == 0:
                s += ' '
            elif (cw, ch, v) in table:
                code = table[(cw, ch, v)]
                s += ' ' if code == SPACE else P.ch(code)
            elif inv == 0:
                s += '#'
            elif (cw, ch, inv) in table:
                s += '[%s]' % P.ch(table[(cw, ch, inv)])
            else:
                s += '?'
        out.append(s.rstrip())
    return out


def main(argv):
    if len(argv) == 3 and argv[0] == 'png':
        with open(argv[1], 'rb') as f:
            data = f.read()
        fr = winfb.Frame()
        hdr = winfb.PBM_HEADER
        assert data[:len(hdr)] == hdr, 'not a winfb PBM'
        body = data[len(hdr):len(hdr) + winfb.W // 8 * winfb.H]
        fr.rows = [int.from_bytes(body[j * 160:(j + 1) * 160], 'big') for j in range(winfb.H)]
        with open(argv[2], 'wb') as f:
            f.write(png_bytes(fr))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
