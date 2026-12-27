//! src/raster.rs against a dot-by-dot model of winfb.py's rules (the whole
//! command set against winfb.py itself: test_psinative.py Screen).
#[path = "../src/raster.rs"]
#[allow(dead_code)]
mod raster;
use raster::*;

struct Rnd(u64);
impl Rnd {
    fn n(&mut self, n: usize) -> usize {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        (self.0 >> 11) as usize % n
    }
}
fn at(r: &Raster, x: usize, y: usize) -> bool {
    r.px[y * WPR + x / 16] >> (15 - x % 16) & 1 != 0
}
fn op(r: u8, s: bool, d: bool) -> bool {
    match r {
        0 => d | s,
        1 => d & !s,
        2 => d ^ s,
        3 => s,
        _ => !s,
    }
}

#[test]
fn fills_and_copies_dot_by_dot() {
    let mut mem = vec![0u16; BOARD];
    let mut r = Raster::new(mem.as_mut_ptr(), mem.len());
    let mut m = vec![false; W * H];
    let mut q = Rnd(20261227);
    for _ in 0..400 {
        let (x, y, w, h, o) = (q.n(W + 30), q.n(H + 30), q.n(90), q.n(20), q.n(5) as u8);
        let (dx, dy) = (q.n(W + 30), if q.n(2) == 0 { y + q.n(9) } else { q.n(H) });
        let copy = q.n(2) == 0;
        let old = m.clone();
        if copy {
            assert_eq!(r.copy(x, y, w, h, dx, dy, o), OK);
        } else {
            assert_eq!(r.fill(dx, dy, w, h, o), OK);
        }
        for j in 0..h {
            for i in 0..w {
                if dx + i < W && dy + j < H && (!copy || x + i < W && y + j < H) {
                    let s = !copy || old[(y + j) * W + x + i];
                    let d = &mut m[(dy + j) * W + dx + i];
                    *d = op(o, s, *d);
                }
            }
        }
    }
    for y in 0..H {
        for x in 0..W {
            assert_eq!(at(&r, x, y), m[y * W + x], "{x} {y}");
        }
    }
}

#[test]
fn saved_and_restored() {
    let mut mem = vec![0xffffu16; BOARD];
    let mut r = Raster::new(mem.as_mut_ptr(), mem.len());
    r.fill(100, 50, 37, 9, 0);
    let was = r.px.clone();
    assert_eq!(r.save_area(3, 90, 40, 61, 30, 1000), OK);
    // 61 dots are 4 words; the last word's 3 pad dots stay as they were
    assert_eq!(mem[1003], 0b111);
    r.fill(0, 0, W, H, 2);
    assert_eq!(r.restore(3, 3), OK);
    r.fill(0, 0, W, H, 2);
    assert_eq!(r.restore(3, 3), OK);
    assert_eq!(r.px, was);
    assert_eq!(r.restore(4, 3), NOSAVE);
    assert_eq!(r.save_area(16, 0, 0, 1, 1, 0), BADSAVE);
    assert_eq!(r.save_area(0, 0, 0, 16, 2, BOARD - 1), BADSAVE);
}

#[test]
fn surfaces() {
    let mut mem = vec![0u16; BOARD];
    let mut r = Raster::new(mem.as_mut_ptr(), mem.len());
    assert_eq!(r.target(0, 1, 1000, 5, 70, 30), OK);
    r.fill(0, 0, 200, 200, 0);
    assert_eq!((mem[1004], mem[1005]), (0xfc00, 0xffff));
    assert_eq!(mem[1000 + 5 * 30], 0);
    assert_eq!(r.target(1, 1, 1003, 5, 70, 30), OK);
    assert_eq!(r.copy(0, 0, 10, 10, 0, 0, 3), BADSURF);
    assert_eq!(r.target(1, 1, 0, 1, 17, 4), BADSURF);
    assert_eq!(r.target(2, 0, 0, 0, 0, 0), BADOP);
}
