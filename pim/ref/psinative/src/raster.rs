//! The screen's dots: psi/winfb.py's Frame and its commands (OURS, the
//! frozen command set of winfb.py's header) on 16-bit words, the leftmost
//! dot in bit 15.  No Python here; tests/raster.rs has its own checks and
//! draw.rs puts it under winfb.Frame.
//!
//! winfb.py stays the reference: every function gives its dots, its save
//! memory and its status.

pub const W: usize = 1280;
pub const H: usize = 1024;
pub const WPR: usize = W / 16;
pub const SLOTS: usize = 16;
pub const BOARD: usize = 65536;

pub const OK: u8 = 0;
pub const BADOP: u8 = 1;
pub const BADSAVE: u8 = 4;
pub const NOSAVE: u8 = 5;
pub const BADSURF: u8 = 6;

/// an area of the save memory: (base, pitch, w, h)
#[derive(Clone, Copy, PartialEq, Debug)]
pub struct Area {
    pub base: usize,
    pub pitch: usize,
    pub w: usize,
    pub h: usize,
}
impl Area {
    pub fn fits(&self, save: usize) -> bool {
        self.pitch > 0
            && 16 * self.pitch >= self.w
            && self.pitch.checked_mul(self.h).and_then(|n| n.checked_add(self.base)).is_some_and(|n| n <= save)
    }
}

pub struct Raster {
    pub px: Vec<u16>,
    /// the save memory, held by whoever made this (draw.rs: an array.array)
    pub save: *mut u16,
    pub save_len: usize,
    /// SLOTS of them, the board's; a driver may give up to 256
    pub slots: Vec<Option<(usize, usize, usize, usize, usize)>>,
    /// None: the frame
    pub dst: Option<Area>,
    pub src: Option<Area>,
    buf: Vec<u16>,
}

/// a surface's words
#[derive(Clone, Copy)]
struct Surf {
    p: *mut u16,
    pitch: usize,
    w: usize,
    h: usize,
}

/// a glyph font's strip of dots: rows of `wpr` words
pub struct Strip {
    pub wpr: usize,
    pub rows: usize,
    pub words: Vec<u16>,
}

#[inline(always)]
fn rop(r: u8, s: u16, d: u16) -> u16 {
    match r {
        0 => d | s,
        1 => d & !s,
        2 => d ^ s,
        3 => s,
        _ => !s,
    }
}
/// the mask of the dots of word K among dots X .. X+W
#[inline(always)]
fn mask(k: usize, x: usize, w: usize) -> u16 {
    let (a, b) = (x.max(16 * k) - 16 * k, (x + w).min(16 * k + 16) - 16 * k);
    let left = 0xffffu32 >> a;
    let right = 0xffffu32 << (16 - b);
    (left & right) as u16
}
/// W dots of ROW from X on, to OUT's bit 15 on, zeros after the last
#[inline(always)]
unsafe fn get_row(row: *const u16, x: usize, w: usize, out: *mut u16) {
    let (k, s, n) = (x / 16, x % 16, w.div_ceil(16));
    let last = (x + w - 1) / 16;
    for i in 0..n {
        let mut v = *row.add(k + i) << s;
        if s != 0 && k + i < last {
            v |= *row.add(k + i + 1) >> (16 - s);
        }
        *out.add(i) = v;
    }
    if w % 16 != 0 {
        *out.add(n - 1) &= 0xffff << (16 - w % 16);
    }
}
/// W dots of SRC (from its bit 15 on, N words of it readable) onto ROW at X
#[inline(always)]
unsafe fn put_row(row: *mut u16, x: usize, w: usize, src: *const u16, n: usize, r: u8) {
    let (k0, k1, s) = (x / 16, (x + w - 1) / 16, x % 16);
    for k in k0..=k1 {
        let i = k - k0;
        let mut v = if i < n { *src.add(i) >> s } else { 0 };
        if s != 0 && i > 0 {
            v |= *src.add(i - 1) << (16 - s);
        }
        let (d, m) = (*row.add(k), mask(k, x, w));
        *row.add(k) = (d & !m) | (rop(r, v, d) & m);
    }
}

impl Raster {
    pub fn new(save: *mut u16, save_len: usize) -> Raster {
        Raster {
            px: vec![0; WPR * H],
            save,
            save_len,
            slots: vec![None; SLOTS],
            dst: None,
            src: None,
            buf: Vec::new(),
        }
    }
    fn surf(&mut self, a: Option<Area>) -> Surf {
        match a {
            None => Surf { p: self.px.as_mut_ptr(), pitch: WPR, w: W, h: H },
            // Area::fits was asked when it was set
            Some(a) => Surf { p: unsafe { self.save.add(a.base) }, pitch: a.pitch, w: a.w, h: a.h },
        }
    }
    pub fn wide(&self) -> bool {
        self.save_len > BOARD
    }

    pub fn fill(&mut self, x: usize, y: usize, w: usize, h: usize, r: u8) -> u8 {
        let s = self.surf(self.dst);
        ones(s, x, y, w, h, r);
        OK
    }

    pub fn copy(&mut self, sx: usize, sy: usize, w: usize, h: usize, dx: usize, dy: usize, r: u8) -> u8 {
        if let (Some(s), Some(d)) = (self.src, self.dst) {
            if (s.base, s.pitch) != (d.base, d.pitch)
                && s.base < d.base + d.pitch * d.h
                && d.base < s.base + s.pitch * s.h
            {
                return BADSURF;
            }
        }
        let (s, d) = (self.surf(self.src), self.surf(self.dst));
        if sx >= s.w || dx >= d.w || sy >= s.h || dy >= d.h {
            return OK;
        }
        let w = w.min(s.w - sx).min(d.w - dx);
        let h = h.min(s.h - sy).min(d.h - dy);
        if w == 0 || h == 0 {
            return OK;
        }
        // read whole, then written
        let n = w.div_ceil(16);
        self.buf.resize(n * h, 0);
        let b = self.buf.as_mut_ptr();
        unsafe {
            for j in 0..h {
                get_row(s.p.add((sy + j) * s.pitch), sx, w, b.add(j * n));
            }
            for j in 0..h {
                put_row(d.p.add((dy + j) * d.pitch), dx, w, b.add(j * n), n, r);
            }
        }
        OK
    }

    #[allow(clippy::too_many_arguments)]
    pub fn line(&mut self, x1: usize, y1: usize, x2: usize, y2: usize, width: usize, style: u16, r: u8) -> u8 {
        if width == 0 {
            return OK;
        }
        let s = self.surf(self.dst);
        if style == 0xffff && y1 == y2 {
            ones(s, x1.min(x2), y1, x1.abs_diff(x2) + 1, width, r);
            return OK;
        }
        if style == 0xffff && x1 == x2 {
            ones(s, x1, y1.min(y2), width, y1.abs_diff(y2) + 1, r);
            return OK;
        }
        let (dx, dy) = (x1.abs_diff(x2) as i64, -(y1.abs_diff(y2) as i64));
        let (sx, sy) = (if x1 < x2 { 1 } else { -1 }, if y1 < y2 { 1 } else { -1 });
        let xmajor = dx >= -dy;
        let (mut err, mut x, mut y, mut i) = (dx + dy, x1 as i64, y1 as i64, 0u32);
        loop {
            if (style >> (15 - (i & 15))) & 1 != 0 {
                let (px, py) = (x as usize, y as usize);
                if px < s.w && py < s.h {
                    // the pen, cut at the edge it runs to
                    let n = if xmajor { width.min(s.h - py) } else { width.min(s.w - px) };
                    for k in 0..n {
                        let (px, py) = if xmajor { (px, py + k) } else { (px + k, py) };
                        let m = 0x8000u16 >> (px % 16);
                        unsafe {
                            let p = s.p.add(py * s.pitch + px / 16);
                            *p = (*p & !m) | (rop(r, m, *p) & m);
                        }
                    }
                }
            }
            if x == x2 as i64 && y == y2 as i64 {
                return OK;
            }
            let e2 = 2 * err;
            if e2 >= dy {
                err += dy;
                x += sx;
            }
            if e2 <= dx {
                err += dx;
                y += sy;
            }
            i = i.wrapping_add(1);
        }
    }

    /// the W x H dots at (GX, GY) of a font's strip, which holds them
    /// (`Strip::holds`), at (X, Y)
    #[allow(clippy::too_many_arguments)]
    pub fn glyph(&mut self, f: &Strip, gx: usize, gy: usize, w: usize, h: usize, x: usize, y: usize, r: u8) {
        let s = self.surf(self.dst);
        if x >= s.w || y >= s.h || w == 0 || h == 0 {
            return;
        }
        let (w, h) = (w.min(s.w - x), h.min(s.h - y));
        let n = w.div_ceil(16);
        self.buf.resize(n, 0);
        let b = self.buf.as_mut_ptr();
        for j in 0..h {
            unsafe {
                get_row(f.words.as_ptr().add((gy + j) * f.wpr), gx, w, b);
                put_row(s.p.add((y + j) * s.pitch), x, w, b, n, r);
            }
        }
    }

    pub fn save_area(&mut self, id: usize, x: usize, y: usize, w: usize, h: usize, base: usize) -> u8 {
        let (id, base) = if self.wide() { (id & 0xff, (id >> 8) << 16 | base) } else { (id, base) };
        if id >= self.slots.len() {
            return BADSAVE;
        }
        let (w, h) = if x >= W || y >= H || w == 0 || h == 0 { (0, 0) } else { (w.min(W - x), h.min(H - y)) };
        let pitch = w.div_ceil(16);
        if base + pitch * h > self.save_len {
            return BADSAVE;
        }
        self.buf.resize(pitch, 0);
        let b = self.buf.as_mut_ptr();
        for j in 0..h {
            unsafe {
                get_row(self.px.as_ptr().add((y + j) * WPR), x, w, b);
                // the pad dots of the last word are left as they were
                put_row(self.save.add(base + j * pitch), 0, w, b, pitch, 3);
            }
        }
        self.slots[id] = Some((x, y, w, h, base));
        OK
    }

    pub fn restore(&mut self, id: usize, r: u8) -> u8 {
        if id >= self.slots.len() {
            return BADSAVE;
        }
        let Some((x, y, w, h, base)) = self.slots[id] else { return NOSAVE };
        let pitch = w.div_ceil(16);
        for j in 0..h {
            // cut to the frame when it was saved
            unsafe {
                put_row(self.px.as_mut_ptr().add((y + j) * WPR), x, w, self.save.add(base + j * pitch), pitch, r);
            }
        }
        OK
    }

    /// the words `read` answers
    pub fn read(&mut self, x: usize, y: usize, w: usize, h: usize) -> &[u16] {
        let s = self.surf(self.src);
        if x >= s.w || y >= s.h || w == 0 || h == 0 {
            return &[];
        }
        let (w, h) = (w.min(s.w - x), h.min(s.h - y));
        let n = w.div_ceil(16);
        self.buf.resize(n * h, 0);
        let b = self.buf.as_mut_ptr();
        for j in 0..h {
            unsafe { get_row(s.p.add((y + j) * s.pitch), x, w, b.add(j * n)) }
        }
        &self.buf
    }

    pub fn target(&mut self, which: usize, kind: usize, base: usize, pitch: usize, w: usize, h: usize) -> u8 {
        let (which, base) = if self.wide() { (which & 0xff, (which >> 8) << 16 | base) } else { (which, base) };
        if which > 1 || kind > 1 {
            return BADOP;
        }
        let a = Area { base, pitch, w, h };
        let s = if kind == 0 {
            None
        } else if w == 0 || h == 0 || pitch > 255 || !a.fits(self.save_len) {
            return BADSURF;
        } else {
            Some(a)
        };
        if which == 0 {
            self.dst = s
        } else {
            self.src = s
        }
        OK
    }
}
impl Strip {
    pub fn holds(&self, x: usize, y: usize, w: usize, h: usize) -> bool {
        x + w <= 16 * self.wpr && y + h <= self.rows
    }
}

/// a rectangle of 1 dots through R, cut to S
fn ones(s: Surf, x: usize, y: usize, w: usize, h: usize, r: u8) {
    if x >= s.w || y >= s.h || w == 0 || h == 0 {
        return;
    }
    let (w, h) = (w.min(s.w - x), h.min(s.h - y));
    let (k0, k1) = (x / 16, (x + w - 1) / 16);
    for j in y..y + h {
        for k in k0..=k1 {
            let m = mask(k, x, w);
            unsafe {
                let p = s.p.add(j * s.pitch + k);
                *p = match r {
                    0 | 3 => *p | m,
                    1 | 4 => *p & !m,
                    _ => *p ^ m,
                };
            }
        }
    }
}
