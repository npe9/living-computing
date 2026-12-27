"""psi/winfb.py's Frame, five of its operations a row at a time (OURS,
speed only; psinative.py puts them in with the engine).

winfb.py is the screen's reference and is not changed: it works as the
board's logic does, a 16-bit word or a dot at a time, and in a window
session that was most of the time once the instructions ran natively (CAL
in ESP: 13.0 of 14.6 s).  Each function here gives what winfb.py's gives:
the same rows, the same save memory, the same status.  test_psinative.py
Screen runs both on random operations; psi/test_winfb.py runs on these with
PSI_ENGINE=native."""
import array
import sys

SWAP = sys.byteorder == 'little'


def words(save, at, n):
    """N words of the save memory as an int, the first the highest"""
    a = save[at:at + n]
    if SWAP:
        a.byteswap()
    return int.from_bytes(a.tobytes(), 'big')


def put_words(save, at, n, v):
    a = array.array('H', v.to_bytes(2 * n, 'big'))
    if SWAP:
        a.byteswap()
    save[at:at + n] = a


def install(FB):
    """the operations in FB (the winfb module)'s Frame"""
    F, W, H, rop = FB.Frame, FB.W, FB.H, FB.rop
    slow = dict(line=F.line)

    def get_row(self, s, y):
        if s is None:
            return self.rows[y]
        return words(self.save, s[0] + y * s[1], s[1])

    def set_row(self, s, y, v):
        if s is None:
            self.rows[y] = v
        else:
            put_words(self.save, s[0] + y * s[1], s[1], v & ((1 << 16 * s[1]) - 1))

    def save_area(self, sid, x, y, w, h, base):
        if self.wide():
            sid, base = sid & 0xff, (sid >> 8) << 16 | base
        if sid >= FB.SAVE_SLOTS:
            return FB.BADSAVE
        if x >= W or y >= H or w == 0 or h == 0:
            w = h = 0
        else:
            w, h = min(w, W - x), min(h, H - y)
        pitch = (w + 15) // 16
        save = self.save
        if base + pitch * h > len(save):
            return FB.BADSAVE
        if h:
            rows, down, m, up = self.rows, W - x - w, (1 << w) - 1, 16 * pitch - w
            # the dots past the area's right edge keep what was there
            keep, last = (1 << up) - 1, pitch - 1
            for j in range(h):
                at = base + j * pitch
                put_words(save, at, pitch, ((rows[y + j] >> down) & m) << up | (save[at + last] & keep))
        self.slots[sid] = (x, y, w, h, base)
        return FB.OK

    def restore(self, sid, r):
        if sid >= FB.SAVE_SLOTS:
            return FB.BADSAVE
        if self.slots[sid] is None:
            return FB.NOSAVE
        x, y, w, h, base = self.slots[sid]
        pitch = (w + 15) // 16
        up = 16 * pitch - w
        self.put_rect(x, y, w, h, r, [words(self.save, base + j * pitch, pitch) >> up for j in range(h)])
        return FB.OK

    def line(self, x1, y1, x2, y2, width, style, r):
        if width == 0:
            return FB.OK
        if y1 != y2 and x1 != x2:
            return slow['line'](self, x1, y1, x2, y2, width, style, r)
        s = self.dst
        sw, sh = self.dims(s)
        nb = self.bits(s)
        if y1 == y2:
            # one row's dots at once: dot i of the line is style bit 15 - i mod 16
            n = abs(x2 - x1) + 1
            if style == 0xffff:
                m = (1 << n) - 1                        # MSB: the leftmost dot
            else:
                k = (n + 15) // 16
                m = int.from_bytes(style.to_bytes(2, 'big') * k, 'big') >> (16 * k - n)
                if x1 > x2:
                    m = int(format(m, '0%db' % n)[::-1], 2)
            lo = min(x1, x2)
            if lo >= sw:
                return FB.OK
            if lo + n > sw:
                m >>= lo + n - sw
                n = sw - lo
            m <<= nb - lo - n
            for py in range(y1, min(y1 + width, sh)):
                set_row(self, s, py, rop(r, m, get_row(self, s, py), m))
            return FB.OK
        if x1 >= sw:
            return FB.OK
        n = min(width, sw - x1)
        m = ((1 << n) - 1) << (nb - x1 - n)
        step = 1 if y1 < y2 else -1
        for i in range(abs(y2 - y1) + 1):
            py = y1 + step * i
            if py < sh and (style >> (15 - (i & 15))) & 1:
                set_row(self, s, py, rop(r, m, get_row(self, s, py), m))
        return FB.OK

    F.get_row, F.set_row, F.save_area, F.restore, F.line = get_row, set_row, save_area, restore, line
