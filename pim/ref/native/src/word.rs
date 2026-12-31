//! Words, tags and the layout constants (pimm.py's module level and
//! asm/pimm_layout.py).  A word is pimm.py's (tag, value) pair; values
//! are 32 bits (the exporter checks every cell of the snapshot).

#[derive(Clone, Copy, PartialEq, Eq, Debug, Hash)]
pub struct W {
    pub t: u32,
    pub v: u32,
}

#[inline(always)]
pub const fn w(t: u32, v: u32) -> W {
    W { t, v }
}

impl W {
    /// the tag without its MRB bit (`w[0] & ~1`)
    #[inline(always)]
    pub fn k(self) -> u32 {
        self.t & !1
    }
    pub fn hex(self) -> String {
        format!("{:02x}{:08x}", self.t, self.v)
    }
    /// Python's repr of the tuple, for messages: `(6, 3848773323)`
    pub fn repr(self) -> String {
        format!("({}, {})", self.t, self.v)
    }
}

pub const INT: u32 = 0x00;
pub const ATOM: u32 = 0x02;
pub const REF: u32 = 0x06;
pub const UNDF: u32 = 0x08;
pub const HOOK: u32 = 0x0a;
pub const STRG: u32 = 0x0e;
pub const CDESC: u32 = 0x25;
pub const MOD: u32 = 0x27;
pub const COD: u32 = 0x26;
pub const PREDH: u32 = 0x24;
pub const VDESC: u32 = 0x0d;
pub const LIST: u32 = 0x04;
pub const NIL: W = w(ATOM, 0);
pub const FLT: u32 = 0x30;
pub const M32: u64 = 0xffff_ffff;
pub const EXFLT: u32 = 0x3f;
pub const NEW_ATOM0: u32 = 0x10000;
pub const VECT0: u32 = 0x10;
pub const SHREC: u32 = 0x38;
pub const MGHOK: u32 = 0x28;
pub const GOAL: u32 = 0x3c;
pub const FPREC: u32 = 0x39;
pub const MERGER_SIZE: u32 = 5;
pub const PRIO_HIGH: u64 = 0xffff_ffff;
pub const PRIO_LOW: u64 = 0;
pub const INSTRUCTIONS_PER_TICK: u64 = 423;
pub const R_VOID: u32 = 31;

pub const EXC_UNIFICATION_FAILURE: u32 = 10;
pub const EXC_ILLEGAL_INPUT: u32 = 0;
pub const EXC_OUT_OF_BOUNDS: u32 = 2;
/// the firmware's exception codes (kernel/builtin/excpt_tbl.kl1 41-47)
pub const EXC_RANGE_OVERFLOW: u32 = 1;
pub const EXC_INTEGER_OVERFLOW: u32 = 3;
pub const EXC_ZERO_DIVISION: u32 = 4;
pub const EXC_INVALID_FLOAT: u32 = 5;
pub const EXC_ARITY_MISMATCH: u32 = 6;
/// undefined_module and undefined_predicate (excpt_tbl.kl1 51-52)
pub const EXC_UNDEFINED: u32 = 7;
pub const EXC_ILLEGAL_MERGER_INPUT: u32 = 8;
/// the module word's value standing for the firmware's D-code area in
/// a built-in exception (row 4, OURS; Machine::blt_site)
pub const DCODE_MODULE: u32 = 0;
pub const EXC_DEADLOCK: u32 = 11;
pub const EXC_MERGER_DEADLOCK: u32 = 12;

// asm/pimm_layout.py
pub const G_LINK: u32 = 0;
pub const G_STATUS: u32 = 1;
pub const G_CODE: u32 = 2;
pub const G_ARGN: u32 = 3;
pub const G_ARGS: u32 = 4;
pub const READY: u32 = 0;
pub const SUSPENDED: u32 = 1;
pub const TAKEN: u32 = 2;
pub const S_NEXT: u32 = 0;
pub const S_GOAL: u32 = 1;
pub const S_SIZE: u32 = 2;
pub const SH_COUNT: u32 = 0;
pub const SH_STATUS: u32 = 1;
pub const SH_PARENT: u32 = 2;
pub const SH_REPORT: u32 = 3;
pub const SH_GOAL: u32 = 4;
pub const SH_SIZE: u32 = 11;
pub const SH_REDUCTIONS: u32 = 5;
pub const SH_REMOVE: u32 = 6;
pub const SH_MASK: u32 = 7;
pub const SH_RSC_HI: u32 = 8;
pub const SH_RSC_LO: u32 = 9;
pub const SH_RSC_FLAGS: u32 = 10;
pub const RSC_REPORT_DISALLOWED: u32 = 1;
/// resource_low near the limit (pimm_layout.RSC_NEAR, pimm.py near_report)
pub const RSC_NEAR: i64 = 0x10000;
pub const DORMANT: u32 = 0;
pub const STARTED: u32 = 1;
pub const TERMINATED: u32 = 2;
pub const REMOVED: u32 = 3;
pub const STOPPED: u32 = 4;
pub const REPORT_STARTED: u32 = 8;
pub const REPORT_TERMINATED: u32 = 12;
pub const REPORT_STATISTICS_STARTED: u32 = 10;
pub const REPORT_STATISTICS: u32 = 9;
pub const REPORT_RETURN_RESOURCE: u32 = 14;
pub const REPORT_ABORTED: u32 = 1;
pub const REPORT_EXCEPTION: u32 = 2;
pub const REPORT_STOPPED: u32 = 11;
pub const REPORT_RESOURCE_ADDED: u32 = 5;
pub const REPORT_RESOURCE_REPORT_ALLOWED: u32 = 7;
pub const REPORT_RESOURCE_LOW: u32 = 6;
pub const EXC_REDUCTION_FAILURE: u32 = 9;
pub const EXC_RAISED: u32 = 16;
pub const HEAP: u32 = 0x8000;
pub const HEAP_INSURANCE: u64 = 4096;
pub const TO_PROCESSOR_MAX: u32 = 11;

#[inline(always)]
pub fn sx24(v: u32) -> i64 {
    let v = v as i64;
    if v & 0x80_0000 != 0 {
        v - (1 << 24)
    } else {
        v
    }
}

#[inline(always)]
pub fn sx16(v: u32) -> i64 {
    let v = (v & 0xffff) as i64;
    if v & 0x8000 != 0 {
        v - 0x10000
    } else {
        v
    }
}

#[inline(always)]
pub fn signed(v: u32) -> i64 {
    v as i32 as i64
}

/// pimm.py marked(): the MRB on for a pointer tag 4..1f other than
/// UNDF and HOOK
#[inline(always)]
pub fn marked(x: W) -> W {
    if 4 <= x.t && x.t < 0x20 && (x.t & !1) != UNDF && (x.t & !1) != HOOK {
        w(x.t | 1, x.v)
    } else {
        x
    }
}

/// `pc + 2 + sx16(c16)` and the like, as a code index (pimm.py keeps
/// Python ints; every address here fits 32 bits)
#[inline(always)]
pub fn rel(base: u32, off: i64) -> u32 {
    (base as i64 + off) as u32
}

/// A word built from a Python int: checked to be 32 bits
#[inline(always)]
pub fn iw(t: u32, v: i64) -> W {
    debug_assert!((0..1i64 << 32).contains(&v), "word value out of range: {}", v);
    w(t, v as u32)
}
