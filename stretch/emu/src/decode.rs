//! Instruction decode.
//!
//! PORTED from bsv/StretchDecode.bsv and the field layouts in
//! bsv/StretchTypes.bsv, field for field: the opcode tables there cite the
//! pocket card X22-6533, the opcode list and Reference Manual Figures 6 and
//! 25.  Agreement with the Bluespec on an encoding is therefore NOT
//! independent evidence for it.

/// The index arithmetic of a VFL or connective instruction's address part.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct VflAddr {
    pub addr: u32, // 24-bit bit address
    pub i1: u8,
    pub p: u8,
    pub length: u8, // 0 means 64
    pub bs: u8,     // 0 means 8
    pub offset: u8,
    pub i2: u8,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Instr {
    VflInt { a: VflAddr, unsign: bool, invert: bool, decimal: bool, code: u8 },
    Conn { a: VflAddr, conn: u8, suffix: ConnKind },
    Fp { addr: u32, unnorm: bool, abs: bool, neg: bool, code: u8, idx: u8 },
    DirIndex { addr: u32, j: u8, code: u8, idx: u8 },
    ImmIndex { imm: u32, j: u8, code: u8 },
    CountBranch { addr: u32, j: u8, v: u8, refill: bool, if_zero: bool, idx: u8 },
    BranchInd { addr: u32, ind: u8, clear: bool, on: bool, idx: u8 },
    Branch { addr: u32, code: u8, idx: u8 },
    Misc { addr: u32, code: u8, idx: u8 },
    Transmit { addr1: u32, i1: u8, addr2: u32, j: u8, backward: bool, imm: bool, swap: bool, i2: u8 },
    Io { addr1: u32, i1: u8, addr2: u32, op: u8, i2: u8 },
    Sic { addr: u32, idx: u8, inner: u32 },
    BitBranch { addr1: u32, i1: u8, addr2: u32, abc: u8, idx: u8 },
    /// No operation has this code: the machine sets OP (operation invalid).
    Invalid,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum ConnKind { C, CM, CT }

/// Bits `hi..=lo` of `w`, numbered with bit 0 as the LEAST significant (as
/// the Bluespec slices are).
pub fn f(w: u64, hi: u32, lo: u32) -> u32 {
    ((w >> lo) & ((1u64 << (hi - lo + 1)) - 1)) as u32
}

/// Bits 24-27 = 1000 mark a full-word instruction; everything else is a half.
pub fn is_full(hw0: u32) -> bool { (hw0 >> 4) & 0xf == 0b1000 }

pub fn decode(hw0: u32, hw1: u32) -> Instr {
    if is_full(hw0) { decode_full(((hw0 as u64) << 32) | hw1 as u64) } else { decode_half(hw0) }
}

fn embedded_branch(hw: u32) -> bool {
    let h = hw as u64;
    (matches!(f(h, 12, 10), 0 | 1 | 2 | 3 | 4 | 6) && f(h, 9, 4) == 0)
        || f(h, 6, 3) == 0b1001
        || f(h, 6, 3) == 0b1000
}

fn vfl_code(c: u32) -> bool {
    matches!(c, 0b000001 | 0b100001 | 0b000101 | 0b100101 | 0b001001 | 0b101001
        | 0b101011 | 0b001101 | 0b101101 | 0b010001 | 0b110001 | 0b010011
        | 0b110011 | 0b010101 | 0b110101 | 0b111101 | 0b011001 | 0b001011
        | 0b111001 | 0b011101 | 0b000011 | 0b100011 | 0b011011 | 0b111011)
}

fn decode_full(w: u64) -> Instr {
    let op9 = f(w, 12, 4);
    let a = VflAddr {
        addr: f(w, 63, 40), i1: f(w, 35, 32) as u8, p: f(w, 31, 29) as u8,
        length: f(w, 28, 23) as u8, bs: f(w, 22, 20) as u8,
        offset: f(w, 19, 13) as u8, i2: f(w, 3, 0) as u8,
    };
    if op9 == 0b111000000 {
        return Instr::BitBranch { addr1: a.addr, i1: a.i1, addr2: f(w, 31, 13),
            abc: f(w, 3, 1) as u8, idx: f(w, 0, 0) as u8 };
    }
    if f(w, 8, 4) == 0b10000 {
        return Instr::Io { addr1: a.addr, i1: a.i1, addr2: f(w, 31, 13), // bits 32-50 are indexed (p.111)
            op: f(w, 12, 9) as u8, i2: a.i2 };
    }
    if matches!(f(w, 6, 4), 0b010 | 0b110) {
        return Instr::Transmit { addr1: a.addr, i1: a.i1, addr2: f(w, 31, 13),
            j: f(w, 12, 9) as u8, backward: f(w, 8, 8) == 1, imm: f(w, 7, 7) == 1,
            swap: f(w, 6, 6) == 1, i2: a.i2 };
    }
    if embedded_branch(w as u32) {
        return Instr::Sic { addr: a.addr, idx: a.i1, inner: w as u32 };
    }
    let conn = (op9 >> 5) as u8;
    match op9 & 0x1f {
        0b00111 => return Instr::Conn { a, conn, suffix: ConnKind::C },
        0b01111 => return Instr::Conn { a, conn, suffix: ConnKind::CM },
        0b10111 => return Instr::Conn { a, conn, suffix: ConnKind::CT },
        _ => {}
    }
    if vfl_code(op9 & 0x3f) {
        return Instr::VflInt { a, unsign: op9 >> 8 & 1 == 1, invert: op9 >> 7 & 1 == 1,
            decimal: op9 >> 6 & 1 == 1, code: (op9 & 0x3f) as u8 };
    }
    Instr::Invalid
}

pub fn decode_half(hw: u32) -> Instr {
    let h = hw as u64;
    let (hi19, j, c5, idx) = (f(h, 31, 13), f(h, 12, 9) as u8, f(h, 8, 4), f(h, 3, 0) as u8);
    // All sixteen odd codes are assigned, LX (00001) to RNX (11111).
    if c5 & 1 == 1 {
        return Instr::DirIndex { addr: hi19, j, code: c5 as u8, idx };
    }
    if c5 == 0b10000 { return Instr::ImmIndex { imm: hi19, j, code: idx }; }
    if f(h, 6, 3) == 0b1001 {
        return Instr::CountBranch { addr: hi19, j, v: f(h, 8, 7) as u8,
            refill: f(h, 2, 2) == 1, if_zero: f(h, 1, 1) == 1, idx: f(h, 0, 0) as u8 };
    }
    if f(h, 6, 3) == 0b1000 {
        return Instr::BranchInd { addr: hi19, ind: f(h, 12, 7) as u8,
            clear: f(h, 2, 2) == 1, on: f(h, 1, 1) == 1, idx: f(h, 0, 0) as u8 };
    }
    let (op, lit) = (f(h, 12, 10) as u8, f(h, 9, 4));
    if lit == 0 && matches!(op, 0 | 1 | 2 | 3 | 4 | 6) {
        return Instr::Branch { addr: hi19, code: op, idx };
    }
    if lit == 0b100000 && op <= 4 { return Instr::Misc { addr: hi19, code: op, idx }; }
    let code = f(h, 10, 4) as u8;
    if crate::fp::valid(code) {
        return Instr::Fp { addr: f(h, 31, 14), unnorm: f(h, 13, 13) == 1,
            abs: f(h, 12, 12) == 1, neg: f(h, 11, 11) == 1, code, idx };
    }
    Instr::Invalid
}


pub const DIX: [&str; 16] = ["LX", "LV", "LC", "LR", "KV", "V+", "V+C", "V+CR",
    "SX", "SV", "SC", "SR", "KC", "LVE", "SVA", "RNX"];
pub const IMM: [&str; 16] = ["C+I", "LVI", "LCI", "LRI", "KVI", "V+I", "V+IC", "V+ICR",
    "C-I", "LVNI", "KCI", "LVS", "KVNI", "V-I", "V-IC", "V-ICR"];

/// A mnemonic for the trace and for messages.  Not an assembler's spelling.
pub fn name(i: &Instr) -> String {
    match *i {
        Instr::VflInt { code, decimal, unsign, invert, .. } => {
            let n = match code {
                0b000001 => "+", 0b100001 => "+MG", 0b000101 => "L", 0b100101 => "LWF",
                0b001001 => "M+", 0b101001 => "M+MG", 0b101011 => "M+1",
                0b001101 => "ST", 0b101101 => "SRD", 0b010001 => "K", 0b110001 => "KF",
                0b010011 => "KE", 0b110011 => "KFE", 0b010101 => "KR", 0b110101 => "KFR",
                0b111101 => "LTRS", 0b011001 => "*", 0b001011 => "LFT", 0b111001 => "*+",
                0b011101 => "/", 0b000011 => "LCV", 0b100011 => "LTRCV", 0b011011 => "CV",
                _ => "DCV",
            };
            format!("{}{}({}{})", if invert { "N:" } else { "" }, n,
                if decimal { "D" } else { "B" }, if unsign { "U" } else { "" })
        }
        Instr::Conn { conn, suffix, .. } => format!("{:?}{:04b}", suffix, conn),
        Instr::Fp { code, unnorm, .. } =>
            format!("FP {}{}", crate::fp::name(code), if unnorm { "(U)" } else { "(N)" }),
        Instr::DirIndex { code, .. } => DIX[(code >> 1) as usize].into(),
        Instr::ImmIndex { code, .. } => IMM[code as usize].into(),
        Instr::CountBranch { refill, .. } => if refill { "CBR" } else { "CB" }.into(),
        Instr::BranchInd { ind, .. } => format!("B(ind {})", ind),
        Instr::Branch { code, .. } => ["BE", "BD", "B", "BR", "BEW", "?", "NOP", "?"][code as usize].into(),
        Instr::Misc { code, .. } => ["R", "RCZ", "EX", "EXIC", "Z"][code as usize].into(),
        Instr::Transmit { swap, .. } => if swap { "SWAP" } else { "T" }.into(),
        Instr::Io { op, .. } => format!("IO {:04b}", op),
        Instr::Sic { .. } => "SIC".into(),
        Instr::BitBranch { .. } => "BB".into(),
        Instr::Invalid => "INVALID".into(),
    }
}
