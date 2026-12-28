//! The screen under Python: `Raster`, which psi/winfb.py's Frame keeps its
//! dots in (draw.py puts it there), and psi/windev.py's `bitmap_display`
//! selectors run on it straight from the machine's registers.
//!
//! What a selector cannot finish as windev.py would (an operand that is no
//! dot coordinate, a refused command, a code no font holds) it leaves,
//! nothing changed, to windev.py's own function.
use crate::exec;
use crate::g;
use crate::obj::*;
use crate::raster::*;
use crate::state::*;
use pyo3_ffi as f;
use std::collections::HashMap;
use std::os::raw::{c_int, c_void};
use std::ptr::{addr_of_mut, null_mut};

#[repr(C)]
struct Ras {
    head: f::PyObject,
    r: Raster,
    /// the save memory's array.array and its words
    save: O,
    view: f::Py_buffer,
    /// winfb.Frame's lists and its font table
    status: O,
    reads: O,
    dumps: O,
    fonts: O,
}
static mut RAS_T: T = null_mut();
static mut ROWS_T: T = null_mut();
/// windev.Device and winfb.Frame as they were installed: (the class, its
/// version, which changes when a program replaces one of its methods)
static mut CLASSES: [(T, u32); 2] = [(null_mut(), 0); 2];
/// lockstep.py's: called (raster, op, operands, status) after each command
static mut TRACE: O = null_mut();
/// the names looked up at each draw
struct Names {
    e: O,
    windev: O,
    frame: O,
    r: O,
    log: O,
    tees: O,
    aim: O,
    fonts: O,
    records: O,
    rows: O,
    wpr: O,
    ops: [O; 5],
}
static mut NM: Option<Names> = None;
/// the strips of the fonts drawn from, by the Font object (kept)
static mut STRIPS: Option<HashMap<usize, Strip>> = None;
/// the partner font's id for a code test_11 lacks (windev Device.partner)
static mut PARTNER: Option<HashMap<i64, i64>> = None;

unsafe fn nm() -> &'static Names {
    (*std::ptr::addr_of!(NM)).as_ref().unwrap_unchecked()
}
unsafe fn ras(o: O) -> &'static mut Ras {
    &mut *(o as *mut Ras)
}
unsafe fn get(o: O, n: O) -> R<O> {
    ck(f::PyObject_GetAttr(o, n))
}
unsafe fn as_installed(o: O, k: usize) -> bool {
    ty(o) == CLASSES[k].0 && (*ty(o)).tp_version_tag == CLASSES[k].1
}
/// an integer of 0 .. 65,535
#[inline(always)]
unsafe fn word(o: O) -> Option<usize> {
    match int_of(o) {
        Some(v) if (0..=0xffff).contains(&v) => Some(v as usize),
        _ => None,
    }
}
fn jis(code: usize) -> bool {
    let (hi, lo) = (code >> 8, code & 0xff);
    code < 0x20 || code == 0xffff || (0x21..=0x7e).contains(&hi) && (0x21..=0x7e).contains(&lo)
}

// ------------------------------------------------------------------ fonts
/// font FID of the table FONTS (borrowed)
unsafe fn font_of(fonts: O, fid: usize) -> R<Option<O>> {
    if f::PyDict_Check(fonts) == 0 {
        return Ok(None);
    }
    let k = mkint(fid as i64);
    let v = f::PyDict_GetItemWithError(fonts, k);
    dec(k);
    if v.is_null() {
        return if f::PyErr_Occurred().is_null() { Ok(None) } else { Err(Exc) };
    }
    Ok(Some(v))
}
/// CODE's record (x, y, width, height, bias) in FONT's own table
unsafe fn record(font: O, code: usize) -> R<Option<[usize; 5]>> {
    let t = get(font, nm().records)?;
    let k = mkint(code as i64);
    let v = if f::PyDict_Check(t) != 0 { f::PyDict_GetItemWithError(t, k) } else { null_mut() };
    dec(k);
    let mut out = None;
    if !v.is_null() && f::PyTuple_Check(v) != 0 && f::PyTuple_GET_SIZE(v) == 5 {
        let mut a = [0; 5];
        let mut good = true;
        for (i, x) in a.iter_mut().enumerate() {
            match word(f::PyTuple_GET_ITEM(v, i as isize)) {
                Some(n) => *x = n,
                None => good = false,
            }
        }
        if good {
            out = Some(a);
        }
    }
    dec(t);
    if f::PyErr_Occurred().is_null() {
        Ok(out)
    } else {
        Err(Exc)
    }
}
unsafe fn strip(font: O) -> R<&'static Strip> {
    let m = (*addr_of_mut!(STRIPS)).get_or_insert_with(HashMap::new);
    if !m.contains_key(&(font as usize)) {
        let (rows, w) = (get(font, nm().rows)?, get(font, nm().wpr)?);
        let wpr = int_of(w).unwrap_or(0) as usize;
        dec(w);
        let mut s = Strip { wpr, rows: 0, words: Vec::new() };
        if f::PyList_Check(rows) != 0 {
            for i in 0..llen(rows) {
                words_of(lget(rows, i), wpr, &mut s.words)?;
                s.rows += 1;
            }
        }
        dec(rows);
        inc(font);
        m.insert(font as usize, s);
    }
    Ok(&m[&(font as usize)])
}
/// font(bytes): what winfb.Font makes of an f822 file, (words, glyphs, the
/// strip's width, its height, words a row, where it starts, {code: record},
/// rows), or None when winfb.Font has something to say
pub unsafe extern "C" fn m_font(_o: O, a: O) -> O {
    if f::PyBytes_Check(a) == 0 || f::PyBytes_Size(a) % 2 != 0 {
        return inc(f::Py_None());
    }
    let d = std::slice::from_raw_parts(f::PyBytes_AsString(a) as *const u8, f::PyBytes_Size(a) as usize);
    let w = crate::ptf::words(d);
    if w.len() < 21 || w[0] != 0xf822 {
        return inc(f::Py_None());
    }
    let (n, strip, height) = (w[4] as usize, w[5] as usize, w[6] as usize);
    let (wpr, base) = (strip.div_ceil(16), 21 + 8 * n);
    if w.len() != base + height * wpr {
        return inc(f::Py_None());
    }
    let words = f::PyList_New(w.len() as isize);
    for (i, x) in w.iter().enumerate() {
        f::PyList_SetItem(words, i as isize, mkint(*x as i64));
    }
    let records = f::PyDict_New();
    for r in w[21..base].chunks(8) {
        let (k, v) = (mkint(r[0] as i64), tuple(&[1, 2, 3, 4, 5].map(|i| r[i] as usize)));
        f::PyDict_SetItem(records, k, v);
        dec(k);
        dec(v);
    }
    let rows = f::PyList_New(height as isize);
    for j in 0..height {
        f::PyList_SetItem(rows, j as isize, int_from(&w[base + j * wpr..base + (j + 1) * wpr]));
    }
    let i = [n, strip, height, wpr, base].map(|x| mkint(x as i64));
    let t = f::PyTuple_Pack(8, words, i[0], i[1], i[2], i[3], i[4], records, rows);
    for x in i.into_iter().chain([words, records, rows]) {
        dec(x);
    }
    t
}
/// N words of the Python integer V, the highest first
unsafe fn words_of(v: O, n: usize, out: &mut Vec<u16>) -> R<()> {
    let b = ck(f::PyObject_CallMethod(v, c"to_bytes".as_ptr(), c"ns".as_ptr(), 2 * n as isize, c"big".as_ptr()))?;
    let p = f::PyBytes_AsString(b) as *const u8;
    out.extend((0..n).map(|i| u16::from_be_bytes([*p.add(2 * i), *p.add(2 * i + 1)])));
    dec(b);
    Ok(())
}
unsafe fn int_from(words: &[u16]) -> O {
    let mut b = Vec::with_capacity(2 * words.len());
    b.extend(words.iter().flat_map(|w| w.to_be_bytes()));
    // big-endian, unsigned; _PyLong_FromByteArray is gone from pyo3-ffi on 3.13+
    #[cfg(Py_3_13)]
    return f::PyLong_FromUnsignedNativeBytes(b.as_ptr() as *const _, b.len(), f::Py_ASNATIVEBYTES_BIG_ENDIAN);
    #[cfg(not(Py_3_13))]
    return f::_PyLong_FromByteArray(b.as_ptr(), b.len(), 0, 0);
}

// --------------------------------------------------------------- commands
const NARGS: [usize; 12] = [0, 4, 6, 4, 6, 6, 1, 0, 0, 0, 4, 6];
/// what a command came to
enum Did {
    St(u8),
    /// winfb.py's own code is to run it: nothing was changed
    Slow,
}
use Did::*;

unsafe fn glyph(d: &mut Ras, fid: usize, code: usize, x: usize, y: usize, r: u8) -> R<Did> {
    let Some(font) = font_of(d.fonts, fid)? else { return Ok(St(2)) };
    if fid == 0 && !jis(code) {
        return Ok(Slow);
    }
    // a code it lacks is counted and logged by winfb.py
    let Some([gx, gy, w, h, _]) = record(font, code)? else { return Ok(Slow) };
    let s = strip(font)?;
    if !s.holds(gx, gy, w, h) {
        return Ok(Slow);
    }
    d.r.glyph(s, gx, gy, w, h, x, y, r);
    Ok(St(OK))
}
/// one command of the stream but `end`: winfb Frame.command without its
/// status entry
unsafe fn command(d: &mut Ras, op: usize, a: &[usize; 6]) -> R<Did> {
    let (prim, r) = (op >> 4, (op & 15) as u8);
    if prim > 11 || prim == 8 || prim == 9 || r > 4 {
        return Ok(St(BADOP));
    }
    Ok(St(match prim {
        1 => d.r.fill(a[0], a[1], a[2], a[3], r),
        2 => d.r.line(a[0], a[1], a[2], a[3], a[4], a[5] as u16, r),
        3 => return glyph(d, a[0], a[1], a[2], a[3], r),
        4 => d.r.copy(a[0], a[1], a[2], a[3], a[4], a[5], r),
        5 => d.r.save_area(a[0], a[1], a[2], a[3], a[4], a[5]),
        6 => d.r.restore(a[0], r),
        10 => {
            let reads = d.reads;
            for w in d.r.read(a[0], a[1], a[2], a[3]) {
                let v = mkint(*w as i64);
                let x = f::PyList_Append(reads, v);
                dec(v);
                cks(x)?;
            }
            OK
        }
        11 => d.r.target(a[0], a[1], a[2], a[3], a[4], a[5]),
        7 => {
            let p = pbm(d);
            let x = f::PyList_Append(d.dumps, p);
            dec(p);
            cks(x)?;
            OK
        }
        _ => return Ok(Slow),
    }))
}
unsafe fn put_status(d: &mut Ras, st: u8) -> R<()> {
    let v = mkint(st as i64);
    let x = f::PyList_Append(d.status, v);
    dec(v);
    cks(x)?;
    Ok(())
}
unsafe fn traced(d: O, op: usize, a: &[usize; 6], st: u8) -> R<()> {
    if !TRACE.is_null() {
        let (o, l, s) = (mkint(op as i64), args_list(a), mkint(st as i64));
        let v = [d, o, l, s];
        let r = f::PyObject_Vectorcall(TRACE, v.as_ptr(), 4, null_mut());
        dec(o);
        dec(l);
        dec(s);
        dec(ck(r)?);
    }
    Ok(())
}
unsafe fn args_list(a: &[usize; 6]) -> O {
    let l = f::PyList_New(6);
    for (i, v) in a.iter().enumerate() {
        f::PyList_SetItem(l, i as isize, mkint(*v as i64));
    }
    l
}
/// Raster.command(op, operands): the status, or None when winfb.py's own
/// command is to run it
unsafe extern "C" fn r_command(o: O, t: O) -> O {
    if f::PyTuple_GET_SIZE(t) != 2 {
        type_err(c"command(op, operands)");
        return null_mut();
    }
    let (Some(op), l) = (word(f::PyTuple_GET_ITEM(t, 0)), f::PyTuple_GET_ITEM(t, 1)) else { return inc(f::Py_None()) };
    let (n, list) = if f::PyList_Check(l) != 0 {
        (llen(l), true)
    } else if f::PyTuple_Check(l) != 0 {
        (f::PyTuple_GET_SIZE(l) as usize, false)
    } else {
        return inc(f::Py_None());
    };
    let mut a = [0; 6];
    // `end`, and what the reference would raise on
    if op >> 4 == 0 || n > 6 || op >> 4 < 12 && n < NARGS[op >> 4] {
        return inc(f::Py_None());
    }
    for (i, x) in a.iter_mut().enumerate().take(n) {
        match word(if list { lget(l, i) } else { f::PyTuple_GET_ITEM(l, i as isize) }) {
            Some(v) => *x = v,
            None => return inc(f::Py_None()),
        }
    }
    let r = (|| -> R<O> {
        match command(ras(o), op, &a)? {
            Slow => Ok(inc(f::Py_None())),
            St(st) => {
                put_status(ras(o), st)?;
                traced(o, op, &a, st)?;
                Ok(mkint(st as i64))
            }
        }
    })();
    r.unwrap_or(null_mut())
}
/// Raster.draw(op, operand, ...): one primitive with no status entry, for
/// Frame.fill, .line, ...
unsafe extern "C" fn r_draw(o: O, t: O) -> O {
    let n = f::PyTuple_GET_SIZE(t) as usize;
    let mut a = [0; 7];
    if !(1..=7).contains(&n) {
        return inc(f::Py_None());
    }
    for (i, x) in a.iter_mut().enumerate().take(n) {
        // a base may be given whole here, past 16 bits
        match int_of(f::PyTuple_GET_ITEM(t, i as isize)) {
            Some(v) if (0..=i32::MAX as i64).contains(&v) => *x = v as usize,
            _ => return inc(f::Py_None()),
        }
    }
    match command(ras(o), a[0], &[a[1], a[2], a[3], a[4], a[5], a[6]]) {
        Ok(St(st)) => mkint(st as i64),
        Ok(Slow) => inc(f::Py_None()),
        Err(_) => null_mut(),
    }
}

// ------------------------------------------------------- the rows, the PBM
unsafe fn frame_bytes(d: &Ras, head: &[u8], lead: Option<u8>, flip: u16, h: usize) -> O {
    let line = 2 * WPR + lead.is_some() as usize;
    let b = f::PyBytes_FromStringAndSize(std::ptr::null(), (head.len() + line * h) as isize);
    if b.is_null() {
        return b;
    }
    let mut p = f::PyBytes_AsString(b) as *mut u8;
    std::ptr::copy_nonoverlapping(head.as_ptr(), p, head.len());
    p = p.add(head.len());
    for j in 0..h {
        if let Some(c) = lead {
            *p = c;
            p = p.add(1);
        }
        for w in &d.r.px[j * WPR..(j + 1) * WPR] {
            let [a, b] = (w ^ flip).to_be_bytes();
            *p = a;
            *p.add(1) = b;
            p = p.add(2);
        }
    }
    b
}
unsafe fn pbm(d: &Ras) -> O {
    frame_bytes(d, format!("P4\n{W} {H}\n").as_bytes(), None, 0, H)
}
unsafe extern "C" fn r_pbm(o: O, _a: O) -> O {
    pbm(ras(o))
}
/// the lines of a PNG of the first H rows: filter byte 0, 1 = white
unsafe extern "C" fn r_png(o: O, h: O) -> O {
    let h = word(h).unwrap_or(H).min(H);
    frame_bytes(ras(o), b"", Some(0), 0xffff, h)
}
unsafe extern "C" fn r_dots(o: O, _a: O) -> O {
    mkint(ras(o).r.px.iter().map(|w| w.count_ones() as i64).sum())
}
unsafe extern "C" fn r_row(o: O, y: O) -> O {
    match word(y) {
        Some(y) if y < H => int_from(&ras(o).r.px[y * WPR..(y + 1) * WPR]),
        _ => {
            f::PyErr_SetString(f::PyExc_IndexError, c"list index out of range".as_ptr());
            null_mut()
        }
    }
}
/// set_row(y, integer)
unsafe extern "C" fn r_set_row(o: O, t: O) -> O {
    let y = if f::PyTuple_GET_SIZE(t) == 2 { word(f::PyTuple_GET_ITEM(t, 0)) } else { None };
    let Some(y) = y.filter(|y| *y < H) else {
        f::PyErr_SetString(f::PyExc_IndexError, c"list assignment index out of range".as_ptr());
        return null_mut();
    };
    let mut v = Vec::with_capacity(WPR);
    if words_of(f::PyTuple_GET_ITEM(t, 1), WPR, &mut v).is_err() {
        return null_mut();
    }
    ras(o).r.px[y * WPR..(y + 1) * WPR].copy_from_slice(&v);
    inc(f::Py_None())
}
// --------------------------------------------------------------- the rows
/// Frame.rows: the frame's 1,024 rows as integers, a list to read and to
/// assign to, over the Raster's dots
#[repr(C)]
struct Rows {
    head: f::PyObject,
    r: O,
}
unsafe fn of_rows(o: O) -> O {
    (*(o as *mut Rows)).r
}
/// index I of the rows, as a list takes it
unsafe fn row_at(i: O) -> R<Option<usize>> {
    if f::PyLong_Check(i) == 0 {
        return Ok(None);
    }
    let n = f::PyLong_AsSsize_t(i);
    let n = if n < 0 { n + H as isize } else { n };
    if !(0..H as isize).contains(&n) {
        f::PyErr_SetString(f::PyExc_IndexError, c"list index out of range".as_ptr());
        return Err(Exc);
    }
    Ok(Some(n as usize))
}
unsafe extern "C" fn w_get(o: O, i: O) -> O {
    let r = of_rows(o);
    match row_at(i) {
        Ok(Some(y)) => int_from(&ras(r).r.px[y * WPR..(y + 1) * WPR]),
        Ok(None) => {
            let l = r_rows(r, null_mut());
            let v = f::PyObject_GetItem(l, i);
            dec(l);
            v
        }
        Err(_) => null_mut(),
    }
}
/// all the rows from a list of them
unsafe fn put_rows(r: O, l: O) -> R<()> {
    if f::PyList_Check(l) == 0 || llen(l) != H {
        f::PyErr_SetString(f::PyExc_ValueError, c"ref/psinative: a frame has 1,024 rows".as_ptr());
        return Err(Exc);
    }
    let mut v = Vec::with_capacity(WPR * H);
    for y in 0..H {
        words_of(lget(l, y), WPR, &mut v)?
    }
    ras(r).r.px.copy_from_slice(&v);
    Ok(())
}
unsafe extern "C" fn w_set(o: O, i: O, v: O) -> c_int {
    let r = of_rows(o);
    if v.is_null() {
        type_err(c"a frame's rows cannot be deleted");
        return -1;
    }
    let done = (|| {
        if let Some(y) = row_at(i)? {
            let mut w = Vec::with_capacity(WPR);
            words_of(v, WPR, &mut w)?;
            ras(r).r.px[y * WPR..(y + 1) * WPR].copy_from_slice(&w);
            return Ok(());
        }
        let l = r_rows(r, null_mut());
        let x = cks(f::PyObject_SetItem(l, i, v)).and_then(|_| put_rows(r, l));
        dec(l);
        x
    })();
    if done.is_ok() {
        0
    } else {
        -1
    }
}
unsafe extern "C" fn w_len(_o: O) -> isize {
    H as isize
}
unsafe extern "C" fn w_iter(o: O) -> O {
    let l = r_rows(of_rows(o), null_mut());
    let i = f::PyObject_GetIter(l);
    dec(l);
    i
}
unsafe extern "C" fn w_repr(o: O) -> O {
    let l = r_rows(of_rows(o), null_mut());
    let s = f::PyObject_Repr(l);
    dec(l);
    s
}
/// O as a list, a new reference
unsafe fn listed(o: O) -> O {
    if ty(o) == ROWS_T {
        r_rows(of_rows(o), null_mut())
    } else {
        inc(o)
    }
}
unsafe extern "C" fn w_cmp(a: O, b: O, op: c_int) -> O {
    if ty(a) == ROWS_T && ty(b) == ROWS_T && (op == f::Py_EQ || op == f::Py_NE) {
        let same = ras(of_rows(a)).r.px == ras(of_rows(b)).r.px;
        return inc(if same == (op == f::Py_EQ) { f::Py_True() } else { f::Py_False() });
    }
    if ty(b) != ROWS_T && f::PyList_Check(b) == 0 {
        return inc(f::Py_NotImplemented());
    }
    let (x, y) = (listed(a), listed(b));
    let r = f::PyObject_RichCompare(x, y, op);
    dec(x);
    dec(y);
    r
}
unsafe extern "C" fn w_add(a: O, b: O) -> O {
    let (x, y) = (listed(a), listed(b));
    let r = if f::PyList_Check(x) != 0 && f::PyList_Check(y) != 0 {
        f::PySequence_Concat(x, y)
    } else {
        inc(f::Py_NotImplemented())
    };
    dec(x);
    dec(y);
    r
}
unsafe extern "C" fn w_dealloc(o: O) {
    dec(of_rows(o));
    let t = ty(o);
    f::PyObject_Free(o as *mut c_void);
    dec(t as O);
}
unsafe extern "C" fn g_view(o: O, _c: *mut c_void) -> O {
    let w = alloc(ROWS_T);
    if !w.is_null() {
        (*(w as *mut Rows)).r = inc(o);
    }
    w
}
unsafe extern "C" fn s_view(o: O, v: O, _c: *mut c_void) -> c_int {
    if v.is_null() {
        type_err(c"a frame's rows cannot be deleted");
        return -1;
    }
    let l = listed(v);
    let r = put_rows(o, l);
    dec(l);
    if r.is_ok() {
        0
    } else {
        -1
    }
}
unsafe extern "C" fn r_rows(o: O, _a: O) -> O {
    let l = f::PyList_New(H as isize);
    for y in 0..H {
        f::PyList_SetItem(l, y as isize, int_from(&ras(o).r.px[y * WPR..(y + 1) * WPR]));
    }
    l
}
// ----------------------------------------------------------- its attributes
unsafe fn area_obj(a: Option<Area>) -> O {
    match a {
        None => inc(f::Py_None()),
        Some(a) => tuple(&[a.base, a.pitch, a.w, a.h]),
    }
}
unsafe fn tuple(v: &[usize]) -> O {
    let t = f::PyTuple_New(v.len() as isize);
    for (i, x) in v.iter().enumerate() {
        f::PyTuple_SetItem(t, i as isize, mkint(*x as i64));
    }
    t
}
unsafe fn area_from(o: O, save: usize) -> Result<Option<Area>, ()> {
    if o.is_null() {
        return Err(());
    }
    if o == f::Py_None() {
        return Ok(None);
    }
    if f::PyTuple_Check(o) == 0 || f::PyTuple_GET_SIZE(o) != 4 {
        return Err(());
    }
    let mut v = [0; 4];
    for (i, x) in v.iter_mut().enumerate() {
        *x = int_of(f::PyTuple_GET_ITEM(o, i as isize)).and_then(|n| usize::try_from(n).ok()).ok_or(())?;
    }
    let a = Area { base: v[0], pitch: v[1], w: v[2], h: v[3] };
    if a.fits(save) {
        Ok(Some(a))
    } else {
        Err(())
    }
}
unsafe extern "C" fn g_dst(o: O, _c: *mut c_void) -> O {
    area_obj(ras(o).r.dst)
}
unsafe extern "C" fn g_src(o: O, _c: *mut c_void) -> O {
    area_obj(ras(o).r.src)
}
unsafe fn set_area(o: O, v: O, dst: bool) -> c_int {
    match area_from(v, ras(o).r.save_len) {
        Ok(a) => {
            if dst {
                ras(o).r.dst = a
            } else {
                ras(o).r.src = a
            }
            0
        }
        Err(()) => {
            f::PyErr_SetString(f::PyExc_ValueError, c"not an area of the save memory".as_ptr());
            -1
        }
    }
}
unsafe extern "C" fn s_dst(o: O, v: O, _c: *mut c_void) -> c_int {
    set_area(o, v, true)
}
unsafe extern "C" fn s_src(o: O, v: O, _c: *mut c_void) -> c_int {
    set_area(o, v, false)
}
unsafe extern "C" fn g_slots(o: O, _c: *mut c_void) -> O {
    let l = f::PyList_New(ras(o).r.slots.len() as isize);
    for (i, s) in ras(o).r.slots.iter().enumerate() {
        let v = match s {
            None => inc(f::Py_None()),
            Some((x, y, w, h, b)) => tuple(&[*x, *y, *w, *h, *b]),
        };
        f::PyList_SetItem(l, i as isize, v);
    }
    l
}
/// slots := a list of None and (x, y, w, h, base)
unsafe extern "C" fn s_slots(o: O, v: O, _c: *mut c_void) -> c_int {
    let mut out = Vec::new();
    let ok = !v.is_null() && f::PyList_Check(v) != 0 && llen(v) <= 256 && (0..llen(v)).all(|i| {
        let t = lget(v, i);
        if t == f::Py_None() {
            out.push(None);
            return true;
        }
        if f::PyTuple_Check(t) == 0 || f::PyTuple_GET_SIZE(t) != 5 {
            return false;
        }
        let n: Vec<usize> =
            (0..5).filter_map(|k| int_of(f::PyTuple_GET_ITEM(t, k)).and_then(|x| usize::try_from(x).ok())).collect();
        if let [x, y, w, h, b] = n[..] {
            // as save_area cuts it, within the frame and the save memory
            let fits = x + w <= W && y + h <= H && b + w.div_ceil(16) * h <= ras(o).r.save_len;
            out.push(Some((x, y, w, h, b)));
            return fits;
        }
        false
    });
    if !ok {
        f::PyErr_SetString(f::PyExc_ValueError, c"slots: None or areas of the frame and the save memory".as_ptr());
        return -1;
    }
    ras(o).r.slots = out;
    0
}
macro_rules! field {
    ($g:ident, $s:ident, $f:ident, $ck:ident, $msg:expr) => {
        unsafe extern "C" fn $g(o: O, _c: *mut c_void) -> O {
            inc(ras(o).$f)
        }
        unsafe extern "C" fn $s(o: O, v: O, _c: *mut c_void) -> c_int {
            if v.is_null() || f::$ck(v) == 0 {
                type_err($msg);
                return -1;
            }
            dec(std::mem::replace(&mut ras(o).$f, inc(v)));
            0
        }
    };
}
field!(g_status, s_status, status, PyList_Check, c"status: a list");
field!(g_reads, s_reads, reads, PyList_Check, c"reads: a list");
field!(g_dumps, s_dumps, dumps, PyList_Check, c"dumps: a list");
field!(g_fonts, s_fonts, fonts, PyDict_Check, c"fonts: a dict");
unsafe extern "C" fn g_save(o: O, _c: *mut c_void) -> O {
    inc(ras(o).save)
}

/// Raster(save): SAVE an array.array('H'), its words used in place
unsafe extern "C" fn r_new(t: T, a: O, _k: O) -> O {
    if f::PyTuple_GET_SIZE(a) != 1 {
        type_err(c"Raster(save)");
        return null_mut();
    }
    let save = f::PyTuple_GET_ITEM(a, 0);
    let mut view: f::Py_buffer = std::mem::zeroed();
    if f::PyObject_GetBuffer(save, &mut view, f::PyBUF_WRITABLE) < 0 {
        return null_mut();
    }
    if view.itemsize != 2 || view.len < 2 {
        f::PyBuffer_Release(&mut view);
        type_err(c"Raster(save): an array of 16-bit words");
        return null_mut();
    }
    let o = alloc(t);
    if o.is_null() {
        f::PyBuffer_Release(&mut view);
        return o;
    }
    let d = ras(o);
    std::ptr::write(&mut d.r, Raster::new(view.buf as *mut u16, view.len as usize / 2));
    std::ptr::write(&mut d.view, view);
    d.save = inc(save);
    d.status = f::PyList_New(0);
    d.reads = f::PyList_New(0);
    d.dumps = f::PyList_New(0);
    d.fonts = f::PyDict_New();
    o
}
unsafe extern "C" fn r_dealloc(o: O) {
    let d = ras(o);
    std::ptr::drop_in_place(&mut d.r);
    f::PyBuffer_Release(&mut d.view);
    for v in [d.save, d.status, d.reads, d.dumps, d.fonts] {
        dec(v);
    }
    let t = ty(o);
    f::PyObject_Free(o as *mut c_void);
    dec(t as O);
}

// ------------------------------------------------- windev.py's selectors
/// the machine's engine and its windev.Device with that one's Raster
struct Dev {
    e: *mut Eng,
    d: O,
    r: O,
}
impl Dev {
    unsafe fn of(m: O) -> R<Option<Dev>> {
        let n = nm();
        let e = get(m, n.e)?;
        // the machine owns it
        dec(e);
        let d = f::PyObject_GetAttr(m, n.windev);
        if d.is_null() {
            // no screen yet: windev.device makes it
            f::PyErr_Clear();
            return Ok(None);
        }
        if ty(e) != ENG_T || !as_installed(d, 0) {
            dec(d);
            return Ok(None);
        }
        let fr = get(d, n.frame);
        let r = match fr {
            Ok(fr) => {
                let r = if as_installed(fr, 1) { f::PyObject_GetAttr(fr, n.r) } else { null_mut() };
                dec(fr);
                r
            }
            Err(_) => null_mut(),
        };
        if r.is_null() || ty(r) != RAS_T {
            f::PyErr_Clear();
            xdec(r);
            dec(d);
            return Ok(None);
        }
        Ok(Some(Dev { e: e as *mut Eng, d, r }))
    }
    /// the integers in registers 0 .. N, or None; a bitmap-memory base at BASE
    unsafe fn ints(&self, n: usize, base: usize) -> Option<[usize; 10]> {
        let s = &mut *(*self.e).cur;
        let mut out = [0; 10];
        for (i, x) in out.iter_mut().enumerate().take(n) {
            let top = if i == base { ras(self.r).r.save_len as i64 - 1 } else { 0xffff };
            *x = match int_of(s.xd(i)) {
                Some(v) if (0..=top).contains(&v) => v as usize,
                _ => return None,
            };
        }
        Some(out)
    }
    unsafe fn op(&self, i: usize) -> Option<usize> {
        let v = (*(*self.e).cur).xd(i);
        if is_bar(v) || !is_atom(v) {
            return None;
        }
        let s = *slot(v, g!(o_name_atom));
        nm().ops.iter().position(|o| *o == s || f::PyUnicode_Compare(*o, s) == 0)
    }
    /// windev Device.run, for a command winfb takes: false, and nothing
    /// changed, when it would not
    unsafe fn run(&self, op: usize, a: [usize; 6]) -> R<bool> {
        let d = ras(self.r);
        match command(d, op, &a)? {
            St(OK) => {}
            _ => return Ok(false),
        }
        put_status(d, OK)?;
        traced(self.r, op, &a, OK)?;
        let n = nm();
        let (l, o) = (args_list(&a), mkint(op as i64));
        let ent = f::PyTuple_Pack(2, o, l);
        dec(l);
        let r = (|| -> R<()> {
            let log = get(self.d, n.log)?;
            let x = f::PyList_Append(log, ent);
            dec(log);
            cks(x)?;
            let tees = get(self.d, n.tees)?;
            if f::PyList_Check(tees) != 0 {
                let mut i = 0;
                while i < llen(tees) {
                    let (t, l) = (inc(lget(tees, i)), args_list(&a));
                    let v = [o, l];
                    let r = f::PyObject_Vectorcall(t, v.as_ptr(), 2, null_mut());
                    dec(l);
                    dec(t);
                    if r.is_null() {
                        break;
                    }
                    dec(r);
                    i += 1;
                }
            }
            dec(tees);
            if f::PyErr_Occurred().is_null() {
                Ok(())
            } else {
                Err(Exc)
            }
        })();
        dec(ent);
        dec(o);
        r?;
        Ok(true)
    }
    /// Device.aim_at's record of the surface in use
    unsafe fn set_aim(&self, a: Option<[usize; 4]>) -> R<()> {
        let v = match a {
            None => inc(f::Py_None()),
            Some(a) => tuple(&a),
        };
        let x = f::PyObject_SetAttr(self.d, nm().aim, v);
        dec(v);
        cks(x)?;
        Ok(())
    }
    /// windev Device.partner: the font to draw CODE with, asked for FONT
    unsafe fn partner(&self, fid: usize, code: usize) -> R<Option<usize>> {
        let fonts = ras(self.r).fonts;
        if fid != 0 {
            // windev Device.tiny_partner (2026-12-27): a code the font lacks
            // may be drawn from kanji_7 when the font is tiny_7; rare, so
            // the whole operation goes to windev.py
            return match font_of(fonts, fid)? {
                Some(f) if record(f, code)?.is_none() => Ok(None),
                _ => Ok(Some(fid)),
            };
        }
        let Some(t11) = font_of(fonts, 0)? else { return Ok(None) };
        if record(t11, code)?.is_some() {
            return Ok(Some(0));
        }
        if std::env::var_os("WINFB_PARTNER_LOG").is_some() {
            return Ok(None);
        }
        let m = (*addr_of_mut!(PARTNER)).get_or_insert_with(HashMap::new);
        if let Some(p) = m.get(&(code as i64)) {
            if *p == 0 || font_of(fonts, *p as usize)?.is_some() {
                return Ok(Some(*p as usize));
            }
        }
        let (z, c) = (mkint(0), mkint(code as i64));
        let r = call_method(self.d, c"partner", &[self.d, z, c][1..]);
        dec(z);
        dec(c);
        let r = r?;
        let p = int_of(r);
        dec(r);
        if let Some(p) = p {
            m.insert(code as i64, p);
        }
        Ok(p.map(|p| p as usize))
    }
}
impl Drop for Dev {
    fn drop(&mut self) {
        unsafe {
            dec(self.d);
            dec(self.r);
        }
    }
}
/// winfb.wide_base
fn wide(first: usize, base: usize) -> (usize, usize) {
    (first | (base >> 16) << 8, base & 0xffff)
}
fn target(which: usize, a: [usize; 4]) -> [usize; 6] {
    let (w, b) = wide(which, a[0]);
    [w, 1, b, a[1], a[2], a[3]]
}

#[derive(Clone, Copy, PartialEq)]
enum Sel {
    Fill,
    Glyph,
    Copy,
    Line,
    Styled,
    Save,
    Restore,
    SurfaceFrame,
    SurfaceArea,
    Show,
    ShowPart,
    KeepPart,
    Bias,
    HasGlyph,
    GetSize,
}
use Sel::*;
const SELS: [(&str, Sel); 15] = [
    ("fill/6", Fill),
    ("glyph/6", Glyph),
    ("copy/8", Copy),
    ("line/7", Line),
    ("line/8", Styled),
    ("save/7", Save),
    ("restore/3", Restore),
    ("surface/2", SurfaceFrame),
    ("surface/5", SurfaceArea),
    ("show/7", Show),
    ("show_part/11", ShowPart),
    ("keep_part/11", KeepPart),
    ("bias/4", Bias),
    ("has_glyph/3", HasGlyph),
    ("get_size/3", GetSize),
];
const COPY_OP: usize = 0x43;
const TARGET: usize = 0xb0;

unsafe fn answer(e: *mut Eng, v: &[(usize, usize)]) -> R<bool> {
    for (i, n) in v {
        let x = mkint(*n as i64);
        let t = inc((*(*e).cur).xg(*i));
        let r = exec::unify(e, t, x);
        dec(t);
        dec(x);
        if !r? {
            exec::fail(e)?;
            return Ok(true);
        }
    }
    exec::proceed(e)?;
    Ok(true)
}
/// true: done; false: nothing changed, windev.py's function is to do it
unsafe fn select(k: Sel, m: O) -> R<bool> {
    let Some(d) = Dev::of(m)? else { return Ok(false) };
    macro_rules! some {
        ($e:expr) => {
            match $e {
                Some(v) => v,
                None => return Ok(false),
            }
        };
    }
    let six = |a: &[usize; 10]| [a[0], a[1], a[2], a[3], a[4], a[5]];
    let did = match k {
        Fill => {
            let a = some!(d.ints(4, 99));
            d.run(0x10 | some!(d.op(4)), six(&a))?
        }
        Glyph => {
            let mut a = some!(d.ints(4, 99));
            let r = some!(d.op(4));
            a[0] = some!(d.partner(a[0], a[1])?);
            d.run(0x30 | r, six(&a))?
        }
        Copy => {
            let a = some!(d.ints(6, 99));
            d.run(0x40 | some!(d.op(6)), six(&a))?
        }
        Line => {
            let mut a = some!(d.ints(5, 99));
            a[5] = 0xffff;
            d.run(0x20 | some!(d.op(5)), six(&a))?
        }
        Styled => {
            let a = some!(d.ints(6, 99));
            d.run(0x20 | some!(d.op(6)), six(&a))?
        }
        Save => {
            let mut a = some!(d.ints(6, 5));
            if a[0] > 0xff {
                return Ok(false);
            }
            (a[0], a[5]) = wide(a[0], a[5]);
            d.run(0x50, six(&a))?
        }
        Restore => {
            let a = some!(d.ints(1, 99));
            d.run(0x60 | some!(d.op(1)), six(&a))?
        }
        SurfaceFrame | SurfaceArea => {
            let area = if k == SurfaceFrame {
                let v = (*(*d.e).cur).xd(0);
                if is_bar(v) || !is_atom(v) || f::PyUnicode_CompareWithASCIIString(*slot(v, g!(o_name_atom)), c"frame".as_ptr()) != 0 {
                    return Ok(false);
                }
                None
            } else {
                let a = some!(d.ints(4, 0));
                Some([a[0], a[1], a[2], a[3]])
            };
            let aim = get(d.d, nm().aim)?;
            let now = area_from(aim, usize::MAX);
            dec(aim);
            let now = some!(now.ok()).map(|a| [a.base, a.pitch, a.w, a.h]);
            if now != area {
                let a = area.map_or([0; 6], |a| target(0, a));
                // the first may be refused, and then the second would be
                if !d.run(TARGET, a)? {
                    return Ok(false);
                }
                let mut b = a;
                b[0] |= 1;
                d.run(TARGET, b)?;
                d.set_aim(area)?;
            }
            true
        }
        Show | ShowPart | KeepPart => {
            let n = if k == Show { 6 } else { 10 };
            let a = some!(d.ints(n, 0));
            let area = [a[0], a[1], a[2], a[3]];
            let which = (k != KeepPart) as usize;
            if !d.run(TARGET, target(which, area))? {
                return Ok(false);
            }
            d.run(TARGET, [1 - which, 0, 0, 0, 0, 0])?;
            let c = if k == Show { [0, 0, a[2], a[3], a[4], a[5]] } else { [a[4], a[5], a[6], a[7], a[8], a[9]] };
            // from the frame to an area or back: winfb refuses neither
            d.run(COPY_OP, c)?;
            d.run(TARGET, [which, 0, 0, 0, 0, 0])?;
            d.set_aim(None)?;
            true
        }
        GetSize => return answer(d.e, &[(0, 1280), (1, 944)]),
        HasGlyph => {
            let a = some!(d.ints(2, 99));
            let held = match font_of(ras(d.r).fonts, a[0])? {
                Some(t) => (a[0] != 0 || jis(a[1])) && record(t, a[1])?.is_some(),
                None => false,
            };
            if !held {
                exec::fail(d.e)?;
                return Ok(true);
            }
            true
        }
        Bias => {
            let a = some!(d.ints(2, 99));
            if a[0] != 0 {
                // a font of the device's own list, not of the frame's table
                let l = get(d.d, nm().fonts)?;
                let there = f::PyList_Check(l) != 0 && a[0] < llen(l);
                dec(l);
                if !there {
                    return Ok(false);
                }
            }
            if std::env::var_os("WINFB_PARTNER_LOG").is_some() {
                return Ok(false);
            }
            let p = some!(d.partner(a[0], a[1])?);
            let t = some!(font_of(ras(d.r).fonts, p)?);
            let mut rec = if a[0] != 0 || jis(a[1]) { record(t, a[1])? } else { None };
            if rec.is_none() {
                rec = record(t, 0xffff)?;
            }
            return answer(d.e, &[(2, rec.map_or(0, |r| r[4]))]);
        }
    };
    if did {
        exec::proceed(d.e)?;
    }
    Ok(did)
}
/// the model put in the place of windev.py's: SELF is (its number, that one)
unsafe extern "C" fn model(own: O, m: O) -> O {
    let k = SELS[int_of(f::PyTuple_GET_ITEM(own, 0)).unwrap_or(0) as usize].1;
    match select(k, m) {
        Ok(true) => inc(f::Py_None()),
        Ok(false) => f::PyObject_CallOneArg(f::PyTuple_GET_ITEM(own, 1), m),
        Err(_) => null_mut(),
    }
}
/// draw_model(name, windev.py's function) -> the engine's, or None
pub unsafe extern "C" fn m_model(_o: O, a: O) -> O {
    static mut DEF: f::PyMethodDef = unsafe { std::mem::zeroed() };
    if f::PyTuple_GET_SIZE(a) != 2 {
        type_err(c"draw_model(name, function)");
        return null_mut();
    }
    let Some(i) = SELS.iter().position(|(n, _)| {
        let s = pystr(n);
        let same = f::PyObject_RichCompareBool(s, f::PyTuple_GET_ITEM(a, 0), f::Py_EQ) == 1;
        dec(s);
        same
    }) else {
        return inc(f::Py_None());
    };
    DEF = meth(c"bitmap_display", model, f::METH_O);
    let n = mkint(i as i64);
    let own = f::PyTuple_Pack(2, n, f::PyTuple_GET_ITEM(a, 1));
    dec(n);
    let r = f::PyCFunction_NewEx(addr_of_mut!(DEF), own, null_mut());
    dec(own);
    r
}
/// draw_classes(windev.Device, winfb.Frame), their methods all in place
pub unsafe extern "C" fn m_classes(_o: O, a: O) -> O {
    for (i, name) in [c"run", c"command"].iter().enumerate() {
        let t = f::PyTuple_GetItem(a, i as isize);
        if t.is_null() || f::PyType_Check(t) == 0 {
            type_err(c"draw_classes(Device, Frame)");
            return null_mut();
        }
        // a look-up gives the class its version
        xdec(f::PyObject_GetAttrString(t, name.as_ptr()));
        CLASSES[i] = (inc(t) as T, (*(t as T)).tp_version_tag);
    }
    inc(f::Py_None())
}
/// draw_trace(function or None)
pub unsafe extern "C" fn m_trace(_o: O, a: O) -> O {
    xdec(std::mem::replace(&mut *addr_of_mut!(TRACE), if a == f::Py_None() { null_mut() } else { inc(a) }));
    inc(f::Py_None())
}

pub unsafe fn make_types() -> R<T> {
    let i = |s: &std::ffi::CStr| f::PyUnicode_InternFromString(s.as_ptr());
    NM = Some(Names {
        e: i(c"_e"),
        windev: i(c"windev"),
        frame: i(c"frame"),
        r: i(c"_r"),
        log: i(c"log"),
        tees: i(c"tees"),
        aim: i(c"aim"),
        fonts: i(c"fonts"),
        records: i(c"records"),
        rows: i(c"rows"),
        wpr: i(c"wpr"),
        ops: [i(c"set"), i(c"reset"), i(c"exclusive_or"), i(c"copy"), i(c"reverse")],
    });
    let gets = Box::leak(Box::new([
        gs!(c"view", Some(g_view), Some(s_view)),
        gs!(c"dst", Some(g_dst), Some(s_dst)),
        gs!(c"src", Some(g_src), Some(s_src)),
        gs!(c"slots", Some(g_slots), Some(s_slots)),
        gs!(c"save", Some(g_save), None),
        gs!(c"status", Some(g_status), Some(s_status)),
        gs!(c"reads", Some(g_reads), Some(s_reads)),
        gs!(c"dumps", Some(g_dumps), Some(s_dumps)),
        gs!(c"fonts", Some(g_fonts), Some(s_fonts)),
        std::mem::zeroed(),
    ]));
    let ms = Box::leak(Box::new([
        meth(c"command", r_command, f::METH_VARARGS),
        meth(c"draw", r_draw, f::METH_VARARGS),
        meth(c"pbm", r_pbm, f::METH_NOARGS),
        meth(c"png", r_png, f::METH_O),
        meth(c"dots", r_dots, f::METH_NOARGS),
        meth(c"row", r_row, f::METH_O),
        meth(c"set_row", r_set_row, f::METH_VARARGS),
        meth(c"rows", r_rows, f::METH_NOARGS),
        f::PyMethodDef::zeroed(),
    ]));
    ROWS_T = mktype(
        c"psinative.Rows",
        std::mem::size_of::<Rows>(),
        vec![
            (f::Py_tp_dealloc, w_dealloc as *mut c_void),
            (f::Py_mp_subscript, w_get as *mut c_void),
            (f::Py_mp_ass_subscript, w_set as *mut c_void),
            (f::Py_mp_length, w_len as *mut c_void),
            (f::Py_sq_length, w_len as *mut c_void),
            (f::Py_tp_iter, w_iter as *mut c_void),
            (f::Py_tp_repr, w_repr as *mut c_void),
            (f::Py_tp_richcompare, w_cmp as *mut c_void),
            (f::Py_tp_hash, f::PyObject_HashNotImplemented as *mut c_void),
            (f::Py_nb_add, w_add as *mut c_void),
        ],
    )?;
    RAS_T = mktype(
        c"psinative.Raster",
        std::mem::size_of::<Ras>(),
        vec![
            (f::Py_tp_new, r_new as *mut c_void),
            (f::Py_tp_dealloc, r_dealloc as *mut c_void),
            (f::Py_tp_getset, gets.as_mut_ptr() as *mut c_void),
            (f::Py_tp_methods, ms.as_mut_ptr() as *mut c_void),
        ],
    )?;
    Ok(RAS_T)
}
