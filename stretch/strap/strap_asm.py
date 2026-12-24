#!/usr/bin/env python3
"""strap_asm.py -- a STRAP-1 assembler for the IBM 7030 "Stretch",
targeting the encodings established in stretch/bsv/StretchDecode.bsv /
StretchExecute.bsv (see opcodes.py for the shared table and citations).

SCOPE (implemented / not, and why -- mirrors the "decode completely,
execute partially, document the rest" ethos of the Bluespec model):

  Pseudo-ops:  DD, DR, DRZ, VF, CF, RF, XW, CW, END, SYN, SLC, CNOP.
  Not yet:     DDI (raises AssemblerError citing C22-6531 rather than
               silently guessing).  EXT was built 2026-10-31 against
               C22-6531 printed p.35's worked example; see
               tests/check_ext_pseudo_op.py.

  ENTRY MODES: the "(IQS*)" style prefix in front of a DD (see
  parse_statement_text), the radix prefix "(8)7.0", and the
  PARENTHETICAL INTEGER ENTRY "(.n)A" -- C28-6129 Section II, printed
  pp.25-26, "Field Entry Mode" -- which ORs an n+1 bit field into
  bits 0..n of whatever the statement compiles, counting from the
  start of the instruction "no matter in which subfield" it is
  written.  See split_parenthetical_entries and
  apply_parenthetical_entries, decks/parenthetical_entry.strap, and
  MCP printed p.8 line 34 / p.30 line 27, the two rows that need it.

  CNOP (C22-6531 "CNOP": "the machine instruction NOP is compiled" to
  bridge a half-word-to-full-word rounding gap): rounds the location
  counter up to the next full word, compiling a NOP into the half-word
  skipped if there was one, nothing otherwise. Implemented as a
  zero-size, full-word-aligned statement that counts as an instruction
  for the automatic gap filler already used before every full-word
  instruction -- so the listing's explicit "CNOP" rows (docs/
  ja_ax1a_ibox-1.pdf p.45 005211.40 -> 0.30 00; p.46 005246.40 ->
  nothing) assemble to exactly what they print.

  SLC ("A | SLC, Y" -- C22-6531 p.32, "Set Location Counter"): resets
  the location counter to the bit-address expression Y; the next
  statement is compiled there, subject to the same rounding-upward
  alignment every statement already gets (a full-word instruction
  after `SLC, 5.32` lands at 6.0). Y must be evaluable when the SLC
  is reached in pass 1 -- location-counter symbols defined ABOVE it,
  or SYNs whose own chains are resolvable by then (resolved eagerly at
  that point, see assemble()) -- and must be non-negative; a forward
  reference is an AssemblerError, matching the manual's own
  restriction ("it must be evaluable by the time it is encountered in
  pass 2 of Strap-1"). A bare integer in Y counts as BITS, not words
  (p.32: "added in as a 24-bit address field; i.e., as an integral
  number of bits") -- write `2860.0` for word 2860, same as any other
  address expression here. The name field is ignored (p.32) -- an SLC
  never defines a symbol. Needed for real historical listings, whose
  routines sit at fixed addresses far above this assembler's default
  origin (I-Box 1's WEN/WEN2/VEN at octal 5454-5461, see
  decks/ibox1_wen_ven_original_addresses.strap).

  "(R)" radix literals are accepted in ANY expression, not only inside
  DD: "(8)37777", "IBR9+(8).04", "VF,(8)777777.70" -- both halves of a
  bit address in the given radix. C22-6531 defines the "(R)" entry
  mode for DD data (pp.27-28); that STRAP II applied the same prefix
  in address fields is established by the I-Box 4 listing's own
  printed machine code for those three forms (see tokenize_expr and
  verify_ibox4_listing.py). A bare "NOP," (empty address field, the
  listings' NOP-placeholder form, printed 0.30 00) compiles as
  address 0.

  SYN ("A | SYN(dds), Y" -- C22-6531 p.31): defines a symbol's value
  from its own operand expression Y, not the location counter --
  occupies no storage. An earlier version of this code treated SYN
  like a no-storage pseudo-op WITHOUT evaluating its operand and
  silently gave the name the current location counter instead -- wrong
  output with no error; that was caught during review and fixed by
  refusing to assemble SYN at all until done correctly. Now resolved
  by a forward-reference-tolerant fixpoint pass, run once every
  location-counter symbol is known: each SYN's expression may
  reference a symbol not yet resolved (another SYN, most commonly --
  C22-6531's own words, "this may possibly mean as late as pass 3 of
  Strap-1"), so unresolved SYNs are retried each round until a round
  makes no progress; whatever's left names a genuinely undefined or
  circular chain and raises with that chain shown. Verified against
  C22-6531's own worked example (p.31 "Example B": ALF=DDI(B),-142;
  JIM=SYN(B,24),389; RIP=SYN(B,24),-210; LI,ALF;+I,JIM;+I,JIM+RIP -->
  accumulator = 426, since JIM+RIP resolves to 179 through two chained
  SYN lookups -- see tests/test_syn.py or run_tests.sh). SYN's own (dds)
  modifier, when given, is also supposed to set the *data description*
  an instruction implicitly inherits by naming the symbol -- out of
  scope here, since this assembler's symtab only ever stores numeric
  values for any symbol, not per-symbol dds metadata (see
  emit_statement's SYN case for the same note in context).

  Instruction formats:
    1  Floating point            -- the N/U normalize mode bit
                                     (`unnorm`) and the sign modifiers
                                     N/A/NA (negative/absolute; suffix on
                                     the mnemonic, e.g. LN/LA/LNA -> the
                                     invSign/absSign bits, strip_fp_sign).
                                     The sign modifiers were added when
                                     the floating-point diagnostic
                                     jb_af1c needed them; verified
                                     bit-for-bit against its printed code
                                     (verify_fp_signmods.py).
    2  Misc / unconditional branch / SIC -- branch mnemonics only
       (B BR BE BD BEW NOP); R/RCZ/Z decode but are low-confidence
       (register-operand field placement not confirmed against a
       worked example). SIC ("SIC, Y(I)" -- Store Instruction Counter
       If, Reference Manual p.41) is a full-word prefix: it occupies
       one half-word itself (bits 0-23 = Y as a bit address, 24-27 =
       1000, 28-31 = I) and the NEXT statement in the source must be
       a half-word branch (B/BR/BE/BD/BEW/NOP, any CB variant, or a
       Branch on Indicator), which becomes bits 32-63 of the same
       64-bit instruction; anything else there is an AssemblerError.
       SIC itself is only half-word aligned -- the listings start
       them at either half of a word (docs/ja_ax1a_ibox-1.pdf p.50,
       ISCB2 at 005414.40), matching the Reference Manual's
       19-bit-address instruction fetch. Encoding verified against
       that page's printed machine code (verify_ibox1_listing.py).
    3  Direct index arithmetic    -- full.
    4  Immediate index arithmetic -- full (LVS excluded, see opcodes.py).
    5  Count and branch           -- full: all 16 CB[R][Z][H|+|-]
       mnemonic variants (v/refill/branch-on-zero), see opcodes.py's
       CB_CODES for the mnemonic grammar and its sourcing (pocket
       card + cross-checked against real occurrences transcribed from
       docs/jb_ax4b_ibox-4.pdf section 150).
    6  Branch on indicator        -- full (B[Z]<indicator>[Z] grammar,
       C22-6531 Appendix A footnote 2).
    7  VFL arithmetic             -- full (binary modes B/BU only;
       decimal D/DU encode but StretchExecute.bsv flags them OP
       invalid, matching the Bluespec model's own documented scope).
       Includes Immediate addressing (P=4, Appendix A footnote 4's
       I/N/NI suffixes -- only I is implemented; N/NI are parsed as
       ordinary unrecognized mnemonics, not yet stripped like I is):
       verified against C22-6578 Problem 2.2 Method 2's "LI(BU,7),127"
       and the manual's own worked bit-address derivation for it (see
       encode_vfl_immediate and strap/README.md "Gotchas").
    8  Progressive indexing        -- encoded in full: "OP(OP2)(dds),
       A24(J), OF7(J')" where OP2 in {V+I,V+IC,V+ICR,V-I,V-IC,V-ICR}
       sets the VflAddr.p field (1-3/5-7); shares the format-7 encoder,
       since it's the same instruction word shape with a different P
       value. NOT full end-to-end: J' (i2) is parsed and packed into
       the instruction word, but StretchExecute.bsv's VflInt case never
       reads vi.a.i2 -- the manual's "J' may be used to modify bits
       35-50 of the instruction" (p.21) is unimplemented on the model
       side, same as most of format 7's other unexecuted corners.
       Applies equally to Connectives (below): "OP(OP2)(dds)" is
       exactly as legal there as for VFL arithmetic, per p.75's own
       "Format" section.
    -  Connectives (Figure 6's "CONNECTIVE" row -- same full-word shape
       as format 7 above, opcode field split conn(4)+suffix(5) instead
       of abc(3)+code(6), see enc_connective/CONNECTIVE_SUFFIX) --
       C/CM/CT mnemonics, each followed immediately by exactly 4
       binary digits selecting one of 16 logical functions (Figure 20;
       classify_connective). Direct, immediate, and progressive
       addressing all share format 7's own encoding/parsing path.
       Verified against C22-6578 Problem 2.2 Method 3's "CT0110"
       (byte-equality test via XOR) -- see strap/README.md.
    9  Input-Output -- "OP1(OP2), C(I1), A(I2)" (X22-6533 pocket card).
       All six base mnemonics (RD, W, CTL, LOC, REL, CCW) and their
       SEOP forms (either spelling: "RD(SEOP)" or "RDSEOP") encode; see
       IO_OP in opcodes.py for the derived opcode bits and
       StretchIO.bsv for which of the six StretchExecute.bsv actually
       executes (RD/W/CCW/REL; CTL/LOC decode to Operation Code
       Invalid). C is deliberately NOT unit-converted -- see the
       comment at this format's emit_statement branch for why the
       channel-address field's own scaling (N<<5, not N) is
       characteristically unlike the rest of this codebase's "bare
       integer used as-is" rule and needs to be written explicitly by
       the caller until/unless verified enough to automate.
    10-12 -- BIT BRANCH is implemented (BB_CODES / enc_branch_on_bit)
       and so is TRANSMIT/SWAP (TRANSMIT_CODES / enc_transmit, added
       2026-09-22 from pocket card X22-6533 for jb_ax5b p.45's
       "TI,1,BIT0(X1),$IND").  LVS is not.  This entry used to say all
       three were unimplemented "because StretchExecute.bsv doesn't
       execute them either", which was wrong on both counts: the model
       executes Transmit forward, one word per instruction, and has a
       BranchOnBit arm.  NOTE the resulting hazard, also stated in
       opcodes.TRANSMIT_CODES: the model's Transmit arm IGNORES the
       immediate-count bit and J, so a count other than 1 assembles
       correctly and executes wrongly rather than failing loud.

UNITS -- the one subtlety worth flagging explicitly: this assembler's
internal location counter and every symbol value is a BIT count
(word*64 + bit), matching the 7030's own bit-address addressing and
the Bluespec model's BitAddr type. Two DIFFERENT 19-bit instruction
fields both look like "half-word addresses" but are NOT in the same
units:
  - A DirIndex/BranchInd/BranchOrMisc/CountBranch `addr` field names a
    MEMORY LOCATION at half-word granularity: encode as
    (bit_count >> 5) & 0x7FFFF (drop the 5 bits that select a position
    within a half-word).
  - An ImmIndex `imm` field is ALSO a 19-bit address field for the
    value operations (LVI/LVNI/V+I.../KVI/KVNI): Reference Manual p.25
    puts it into "bits 0-18 of the value field, bits 19-24 set to
    zero", so a bit-address operand is scaled >>5 exactly like the
    branch/DirIndex case, while a bare integer is inserted as an
    integer (C22-6531 p.11) -- eval_addr_field() applies that term by
    term. For the count/refill operations (LCI/LRI/C+I/C-I/KCI) the
    operand is an 18-bit integer in "bits 0-17 of the address part",
    i.e. the field's top 18 bits: (n & 0x3FFFF) << 1. An earlier
    version of this note claimed the field was an unshifted bit count
    for every ImmIndex op; that was wrong on both counts and the
    model agreed with it, so nothing noticed until
    verify_ibox1_listing.py compared "LCI,$X1,4" against the page
    (4.03 02 -- count 4 in bits 0-17) -- README.md "Gotchas" item 16.
    (The direct forms -- VF's value added via V+ -- really are
    bit-precise 25-bit fields, which is what misled the earlier note.)

A THIRD case with its own units, found later (after code already
existed that got it wrong -- see README.md "Gotchas" item 7): XW's
REFILL field packs IndexWord.refill (StretchTypes.bsv, Bit#(18)),
which StretchExecute.bsv feeds straight into st.readWord() -- a WORD
address, not a bit count, unlike VALUE/COUNT in the same XW statement.
Encode with a shift of 6 (bit_count >> 6) & 0x3FFFF, same conversion
as the A18 field above.

A FOURTH case, not a fixed shift this time: VFL Immediate addressing
(P=4)'s A24 field holds the literal operand value itself, but
LEFT-JUSTIFIED within the field's own length rather than placed at
A24's low bits -- see encode_vfl_immediate and README.md "Gotchas".
The shift amount depends on the instruction's OWN field length (dds
length, or 64 if omitted), not a fixed constant like the three cases
above. C22-6578 (p.13) frames this as one instance of a GENERAL STRAP
rule -- any bare (non-"point") integer used as an address is an
"integer address" STRAP must convert to a bit address using the
operation's implied subfield -- but this assembler implements that
conversion ONLY for the immediate-addressing case above; a bare
integer given as a normal (non-immediate) address field is NOT
converted, it's used as a raw bit count via eval_expr with no
subfield-aware scaling. Every program run through this assembler uses
dotted bit-address notation or a label for non-immediate addresses, so
this gap is untested and undocumented as a known limitation rather
than fixed -- see README.md "Next steps".
"""

import re
import sys

from charsets import ENTRY_MODES
from opcodes import (
    VFL_INT_CODES, VFL_INT_MINUS_BASE, FP_CODES, DIR_INDEX_CODES,
    IMM_INDEX_CODES, UNCOND_BRANCH_CODES, MISC_CODES, INDICATOR_BITS,
    INDICATOR_SYMBOLS,
    MODE_BITS, MODE_DEFAULT_BS, PROGRESSIVE_SECONDARY_OP, CONNECTIVE_SUFFIX,
    VFL_INT_WRITTEN_MINUS,
    IO_OP, CB_CODES, IMM_INDEX_COUNT_OPS, SYSTEM_SYMBOLS, MCP_PSEUDO_OPS, MCP_PSEUDO_OPS_1964, BB_CODES,
    TRANSMIT_CODES,
)

# Input-Output base mnemonics (before an optional "(SEOP)" modifier or
# equivalent "...SEOP" spelling folds into IO_OP's own keys -- see
# emit_statement's IO_OP branch).
IO_BASE_OPS = {'RD', 'W', 'CTL', 'LOC', 'REL', 'CCW'}

# STRAP-II's I-O FUNCTION PSEUDO-OPERATIONS -- a named CONTROL code.
#
# C28-6129 Appendix B (printed p.46, PDF 49) lists, among the 53
# STRAP-II pseudo-operations, a family that names a device control
# function: BS Backspace, CRDRUN Card Run-Out, ERG Erase Gap, EVEN
# Even Parity No ECC, GONG Sound Gong, HD High Density, KLN Check
# Light On, LD Low Density, NOECC, ODDECC, ODDNEC, REW Rewind, RLF
# Reserved Light Off, RLN Reserved Light On, SKIP Skip Paper, SP
# Space, SPFL Space File, TILF Tape Indicator Light Off, UNLOAD
# Unload, WEF Write End-of-File.  Each takes the channel operand a
# CONTROL instruction takes and supplies the control code itself, so
# "SPFL(SEOP),0.0($15)" is "CTL(SEOP),0.0($15),<Space File>".
#
# ONLY SPFL IS HERE, and the reason is AGENTS.md rule 4.  Two
# independent sources fix its code: MCP's own listing (printed p.3
# line 35 prints 000077 in the second address field, with .15 =
# 001101 in bits 50-55, which is CTLSEOP), and the Reference Manual's
# IBM 729 IV control-code table (p.132, transcribed in
# docs/exchange_and_io.md) which gives "077 Space File (forward past
# a tape mark; EE and EOP given)".  For every other member of the
# family the only evidence would be that Appendix B's NAME resembles
# a NAME in the p.132 table -- and some do not even match verbatim
# ("Backspace" against "Backspace Block", "Space" against "Space
# Block").  An encoding guessed by matching two documents' prose is
# what rule 4 forbids, and a wrong one here would assemble silently.
IO_FUNCTION_OPS = {
    'SPFL': 0o77,    # Space File, IBM 729 IV; Reference Manual p.132
    'GONG': 0o177,   # Sound Gong, IBM 7152 Operator's Console; RefMan p.150
    # REW joined on 2026-11-02 on the SAME bar SPFL met, not on a name
    # resemblance.  (1) C28-6129 Appendix B lists "REW Rewind";
    # (2) the Reference Manual's 729 IV table gives "136 | Rewind (EOP
    # given at initiation; CS when load point reached)"; and (3) MCP
    # printed p.165 line 11 PRINTS 000136 with .15 = CTLSEOP in bits
    # 50-55 -- the same three-way agreement, with the name matching
    # the table VERBATIM, which is precisely what "Backspace" against
    # "Backspace Block" does not do.  Until it landed, printed p.165
    # had to substitute "CTL(SEOP),0.0($14),(8)136." for the page's
    # own "REW(SEOP),0.0($14)", which strap_asm refused with "unknown
    # data-description mode 'SEOP'" because REW was not here and
    # "(SEOP)" fell through to the dds parser.
    'REW':  0o136,   # Rewind, IBM 729 IV; Reference Manual p.132
    # UNLOAD joined on 2026-11-12.  Its second leg is NOT verbatim: C28-6129
    # Appendix B says "UNLOAD Unload", and the Reference Manual p.132 table
    # says "137 | Rewind and Unload".  What admits it is the third leg, which
    # is stronger than a listing's usage: MCP printed p.196 line 36 is STRAP
    # II's OWN output for the statement "K FIRE UNLOAD(SEOP),0.0($14)", and
    # its machine-code column prints 000000.00 8E 000137.15 00 -- IBM's
    # assembler encoding this mnemonic as code 137 under CTL(SEOP).  That is
    # an encoding read from the assembler, not a meaning inferred from use
    # (AGENTS.md rule 4).  The other Appendix B names stay out until a listing
    # prints one.
    'UNLOAD': 0o137,  # Unload, IBM 729 IV; MCP printed p.196 line 36
}

# A NOTE ON 0o177, because the collision is real and deliberate.  The
# 729 IV's table gives 177 as "Backspace File" and the console's gives
# it as "Sound Gong" -- the same octal on two devices.  Control codes
# are per-device by design (the tape also redefines 016, 057 and 157),
# and which table applies is decided by the channel operand at run
# time, not by the mnemonic.  So the assembler encodes the code the
# mnemonic names and the DEVICE decides what it means, which is
# exactly what the hardware does.


class AssemblerError(Exception):
    def __init__(self, msg, lineno=None):
        self.lineno = lineno
        super().__init__(f"line {lineno}: {msg}" if lineno is not None else msg)


# ---------------------------------------------------------------------
# Bit concatenation helper -- mirrors BSV's `{a, b, c, ...}` operator so
# each encoder below reads as the literal field order from Figure 6 /
# StretchTypes.bsv, MSB (IBM bit 0) first.
# ---------------------------------------------------------------------

def cat(*fields):
    """fields: (value, width_bits) pairs, MSB-first. Returns (int, total_width)."""
    result = 0
    total = 0
    for val, width in fields:
        result = (result << width) | (val & ((1 << width) - 1))
        total += width
    return result, total


def encode_vfl_immediate(val, field_len, lineno=None):
    """Pack `val` (an unsigned magnitude, `field_len` bits wide -- 64
    if field_len is 0, the VFL "zero means 64" convention) into the
    24-bit A24 field of a VFL-immediate (P=4) instruction, the exact
    inverse of StretchExecute.bsv's immediateOperand(). Reference
    Manual p.56 "Field Definition": "the effective address itself is
    used as the operand. The field length specifies the number of
    bits in the field starting with the LEFTMOST bit of the effective
    address... If the field length designated is greater than 24,
    zeros are added to the right" -- so a short field is left-
    justified in the 24-bit word (shifted left by 24-field_len), not
    placed at addr24's low bits the way every other address-like
    operand in this assembler is. Getting this backwards packs a
    literal like 127 as addr24=127 (which immediateOperand would then
    read back as bits 0-127 relative to a nonexistent higher radix --
    silently wrong, no error) instead of addr24=127<<17.
    """
    actual_len = 64 if field_len == 0 else field_len
    if actual_len <= 24:
        return (val & ((1 << actual_len) - 1)) << (24 - actual_len)
    # field_len > 24: on real hardware, only the top 24 bits of the
    # value are representable -- immediateOperand always zero-fills
    # the rest, it can't reproduce arbitrary low-order bits. Rather
    # than silently dropping them (the exact "wrong output, no error"
    # failure mode this session's other two fixes were about), refuse
    # to encode a value whose low (actual_len-24) bits are nonzero.
    # Not exercised by any program yet.
    low_bits = actual_len - 24
    if val & ((1 << low_bits) - 1):
        raise AssemblerError(
            f"immediate value {val} has nonzero bits in the low {low_bits} "
            f"bits of a {actual_len}-bit field -- VFL Immediate addressing "
            f"can only represent the top 24 bits there (Reference Manual "
            f"p.56: 'zeros are added to the right')", lineno)
    return (val >> low_bits) & 0xFFFFFF


# ---------------------------------------------------------------------
# Encoders -- one per DecodedInstr shape, field order copied verbatim
# from StretchSmoke.bsv's enc* functions / StretchTypes.bsv structs.
# ---------------------------------------------------------------------

def enc_vfl_full(addr24, i1, p, length, bs, offset, a, b, c, code, i2=0):
    v, w = cat((addr24, 24), (0b1000, 4), (i1, 4), (p, 3), (length, 6),
               (bs, 3), (offset, 7), (a, 1), (b, 1), (c, 1), (code, 6), (i2, 4))
    assert w == 64
    return v

def enc_connective(addr24, i1, p, length, bs, offset, conn, suffix, i2=0):
    # Same full-word shape as enc_vfl_full -- "The connective operations
    # use basically the same full-word instruction format as the
    # integer arithmetic operations" (Reference Manual p.75) -- but the
    # 9-bit opcode field (bits 51-59, enc_vfl_full's a/b/c/code) splits
    # differently here: conn (4 bits, the logical function 0-15,
    # Figure 20) + suffix (5 bits, which of C/CM/CT -- CONNECTIVE_SUFFIX
    # in opcodes.py) instead of the arithmetic sign/decimal modifiers
    # and 6-bit op code.
    v, w = cat((addr24, 24), (0b1000, 4), (i1, 4), (p, 3), (length, 6),
               (bs, 3), (offset, 7), (conn, 4), (suffix, 5), (i2, 4))
    assert w == 64
    return v

def enc_io(addr24, i1, addr18, op4, i2=0):
    # Input-Output, pocket card "INPUT-OUTPUT OPERATIONS": full word,
    # ADDRESS(24, channel address in low 7 bits after indexing) + 1000
    # (24-27) + I(28-31) + ADDRESS(18, 32-49, second effective address)
    # + a 1-bit gap (50, unused but indexable -- Reference Manual p.111:
    # "index arithmetic extends over bits 32 through 50... but only
    # bits 32 through 49 are used") + OP(4, 51-54) + 10000(55-59) +
    # I(60-63). See StretchTypes.bsv's IoOp comment for op4's bit
    # layout (bit weight-4 = SEOP flag; base op in the other 3 bits).
    v, w = cat((addr24, 24), (0b1000, 4), (i1, 4), (addr18, 18), (0, 1),
               (op4, 4), (0b10000, 5), (i2, 4))
    assert w == 64
    return v

def enc_fp(addr18, unnorm, absSign, invSign, code, idx):
    v, w = cat((addr18, 18), (unnorm, 1), (absSign, 1), (invSign, 1), (code, 7), (idx, 4))
    assert w == 32
    return v

def enc_dir_index(addr19, j, code, idx):
    v, w = cat((addr19, 19), (j, 4), (code, 5), (idx, 4))
    assert w == 32
    return v

def enc_imm_index(imm19, j, code):
    v, w = cat((imm19, 19), (j, 4), (0b10000, 5), (code, 4))
    assert w == 32
    return v

def enc_count_branch(addr19, j, v2, refill, bz, idx):
    v, w = cat((addr19, 19), (j, 4), (v2, 2), (0b1001, 4), (refill, 1), (bz, 1), (idx, 1))
    assert w == 32
    return v

def enc_branch_ind(addr19, indnum, clear, branchOn, idx):
    v, w = cat((addr19, 19), (indnum, 6), (0b1000, 4), (clear, 1), (branchOn, 1), (idx, 1))
    assert w == 32
    return v

def enc_branch_or_misc(addr19, code, misc, idx):
    lit = 0b100000 if misc else 0b000000
    v, w = cat((addr19, 19), (code, 3), (lit, 6), (idx, 4))
    assert w == 32
    return v


def enc_transmit(bitaddr24, i1, addr19, j, backward, immCount, swap, i2):
    """TRANSMIT / SWAP, pocket card X22-6533's "TRANSMIT OPERATIONS"
    field diagram (opcodes.TRANSMIT_CODES carries the diagram itself):

      |   ADDRESS   |1000| I |   ADDRESS   | J |FD|BI|10| I |
      0            18  24   28  32          51  55    58 60 63

    A1 is a 24-bit BIT address (bits 0-23) with index I1 at 28-31, the
    literal 1000 at 24-27 shared with SIC and BRANCH ON BIT; A2 is a
    19-bit HALF-WORD address at 32-50 with index I2 at 60-63; J is
    four bits at 51-54, and bits 55-59 are a (backward), b (immediate
    count) and 010 Transmit / 110 Swap.

    Confirmed against a printed instruction before being used:
    jb_ax5b p.45's "TI,1,BIT0%$X1,$IND" prints "24522.00 81
    000013.02 A0", and this function reproduces both half-words."""
    v, w = cat((bitaddr24, 24), (0b1000, 4), (i1, 4),
               (addr19, 19), (j, 4), (backward, 1), (immCount, 1),
               (1 if swap else 0, 1), (0b10, 2), (i2, 4))
    assert w == 64
    return v

def enc_branch_on_bit(bitaddr24, i1, addr19, mod2, cond1, idx1):
    # Branch on Bit, full word (X22-6533 pocket card / RefMan p.41):
    # BIT ADDRESS(24, 0-23) + 1000(24-27) + I(4, 28-31, bit-address
    # index) + BRANCH ADDRESS(19, 32-50) + 111000000(9, 51-59) +
    # mod(2, 60-61) + cond(1, 62) + K(1, 63, X1 flag for branch addr).
    # The identifying literal is the 9-bit 111000000, which is what
    # StretchDecode.bsv keys on (w[12:4]).
    v, w = cat((bitaddr24, 24), (0b1000, 4), (i1, 4), (addr19, 19),
               (0b111000000, 9), (mod2, 2), (cond1, 1), (idx1, 1))
    assert w == 64
    return v


# ---------------------------------------------------------------------
# Expression evaluation.
#
# C22-6531 "Numbers and Symbols" / "Arithmetic Expressions": a term is
# either a symbol, a plain integer, or a bit address "W.B" (word W,
# bit B; W defaults to 0). Terms combine with +/-. A bare "$" is the
# location counter; "$N"/"$XN" (N=0-15) is index register N -- which
# expands differently depending on context (register-field vs
# address-field), per the manual's own worked example ("$5 ... by the
# index field 5 if it appears in an I or J field, or by the address
# 21.0 if it appears in an address field"). `reg_context` selects that.
# ---------------------------------------------------------------------

_TERM_SYS = re.compile(r'[A-Za-z0-9]*')
_TERM_SYM = re.compile(r'[A-Za-z][A-Za-z0-9]*')
_TERM_NUM = re.compile(r'\d+')
# Digits for a radix ABOVE TEN, which only a "(R)" prefix can
# introduce.  Kept separate from _TERM_NUM so a bare identifier is
# never read as hexadecimal: the letters are only reachable after the
# prefix has already been matched.
_TERM_NUM16 = re.compile(r'[0-9A-F]+')
# A BLANK IS NOT A CHARACTER OF THE STATEMENT FIELD, so "(2) 10" is
# "(2)10".  C22-6729 printed p.20 (PDF 20), Chart MAIN Box 5: "GETCHA
# does not give blanks to main flow unless main flow has turned on the
# indicator, Gcaz" -- and the guide turns Gcaz on for an alphabetic DD's
# datum (pp.26, 102, MQDALF) and the ID field (p.27, MPUNID), never for
# an address field.  C22-6578 printed p.21 prints the
# case, Problem 2.9's "KFI(BU, 2), (2) 10,4", and says the same thing
# (Problem 2.8 comment (d)).  tests/check_radix_blank.py.
_TERM_RADIX = re.compile(r'\(\s*(\d+)\s*\)\s*(?=[\dA-F.])')

_WRITTEN_TAIL = re.compile(r'(?<![$A-Za-z0-9])([A-Za-z][A-Za-z0-9 ]*)\$[A-Za-z0-9$]*')


def _is_radix_digit(ch, radix):
    """Is `ch` a digit of `radix`?  Used to decide whether a blank
    inside a radix literal is GROUPING (MCP prints "(2)1111 1110")
    or the end of the term."""
    try:
        return int(ch, radix) >= 0
    except ValueError:
        return False


_ALNUM_RUN = re.compile(r'[A-Za-z0-9]+')


def _symbol_across_blanks(s, i):
    """The symbol starting at s[i], its blanks closed up, and where it
    ends.  >>> A BLANK IS NOT PART OF THE STATEMENT, SO IT CANNOT END A
    NAME. <<<  C22-6729 printed p.20 (PDF 20), Chart MAIN Box 5: "GETCHA
    does not give blanks to main flow unless main flow has turned on the
    indicator, Gcaz" -- and the guide turns Gcaz on for an
    alphabetic DD's datum and the ID field, never for an address
    field.  So "K REPET.32" reaches the
    field scanner as "KREPET.32" (MCP printed p.188 line 30), and
    "S T LR + 0.57" as "STLR+0.57" (printed p.169 line 11).

    The name runs on across blanks while the next non-blank character
    is a letter or a digit.  Before 2026-11-23 only a WHOLE field of
    letters, digits and blanks was closed up (_BLANKED_SYMBOL, the rule
    eval_expr and eval_addr_field still try first), and "K REPET.32"
    was refused with "undefined symbol 'K'"; two blank-separated
    symbols that were both defined were SUMMED, silently.
    tests/check_blanked_name.py."""
    m = _TERM_SYM.match(s, i)
    name, j, n = m.group(0), m.end(), len(s)
    while True:
        k = j
        while k < n and s[k] in ' \t':
            k += 1
        if k == j or k >= n:
            break
        m2 = _ALNUM_RUN.match(s, k)
        if not m2:
            break
        name, j = name + m2.group(0), m2.end()
    return name, j


def _next_nonblank(s, j):
    while j < len(s) and s[j] in ' \t':
        j += 1
    return j


def tokenize_expr(s, lineno=None):
    # A TAIL WRITTEN ON A SYMBOL, "Q GO$A" (MCP printed p.43 line 6,
    # p.261 line 7).  C28-6129 printed p.37 says what it is; TAIL is
    # inert here (see LISTING_CONTROL), so the written tail is too.
    # strap/strap2 does the real mangling, and these rows are why it has to.
    s = _WRITTEN_TAIL.sub(r'\1', s.strip())
    i, n = 0, len(s)
    sign = 1
    tokens = []
    while i < n:
        c = s[i]
        if c in ' \t':
            i += 1; continue
        if c == '+':
            sign = 1; i += 1; continue
        if c == '-':
            sign = -1; i += 1; continue
        if c == '$':
            m = _TERM_SYS.match(s, i + 1)
            tokens.append((sign, 'sys', m.group(0)))
            i = m.end(); sign = 1; continue
        if c == '.' and i + 1 < n and s[i + 1].isalpha():
            # >>> THE BIT PART OF A BIT ADDRESS MAY BE A SYMBOL. <<<
            # C22-6531 printed p.10: a bit address "consists of a pair
            # of integers separated by a period", and on the same page
            # "the term 'integer' is used to denote either an integral
            # number OR A SYMBOL THAT TAKES ON AN INTEGRAL VALUE".  MCP
            # printed p.213 is the witness: "V H SYN,32" prints the
            # integer +00000040, and "V X1 SYN,V X.V H" /
            # "V X2S SYN,V X1.V H" make 0.32 and 1.0 -- thirty-two
            # BITS.  Read as a plain symbol, ".V H" added 32 in the
            # FIELD's units, which in the 19-bit field of p.221's
            # "V+ICR,V T3,.V H" is 32 half words (000020.17 for the
            # printed 000000.57).
            name, j = _symbol_across_blanks(s, i + 1)
            tokens.append((sign, 'bitsym', name))
            i = j; sign = 1; continue
        if c == '.':
            m = _TERM_NUM.match(s, i + 1)
            b = int(m.group(0)) if m else 0
            tokens.append((sign, 'bitaddr', (0, b)))
            i = m.end() if m else i + 1; sign = 1; continue
        radix = 10
        if c == '(':
            # "(R)" radix entry mode on a numeric term -- C22-6531 defines
            # it for DD data entries (pp.27-28, "(8) 77760" / "(2)..."),
            # and the I-Box 4 listing (docs/jb_ax4b_ibox-4.pdf pp.155,
            # 159) shows STRAP II accepting the same prefix in ADDRESS
            # fields: "XW,IBR9+(8).04,4,-1" prints as value 11445.04,
            # "(8)37777" as count 037777, "VF,(8)777777.70" as
            # 777777.70+. Both halves of a bit address take the radix
            # (".04" octal = 4 bits, ".70" octal = 56 bits), matching how
            # the listing prints bit offsets in octal. Only matched when
            # the parenthesis holds digits and is followed by a digit or
            # "." -- so a trailing "(I)" index modifier (split off before
            # this tokenizer ever runs) can't be mistaken for one.
            m = _TERM_RADIX.match(s, i)
            if not m:
                raise AssemblerError(f"cannot parse expression {s!r} at {s[i:]!r}", lineno)
            radix = int(m.group(1))
            # >>> SIXTEEN IS LEGAL HERE, and MCP printed p.22 is the
            # witness.  Lines 20, 23 and 26 are "KFI(BU,8),(16)24" and
            # "KFI(BU,8),(16)60" -- a radix-16 literal in an IMMEDIATE
            # operand, not inside a DD -- and they assemble to
            # 110000.00 80 410000.23 10 and 300000.00 80 410000.23 10,
            # whose address fields are 0x24 and 0x60 left-justified in
            # the 24-bit field.  The cap here was ten, so the page
            # would not assemble at all.
            #
            # The DD path (parse_dd_value) has always accepted any
            # radix, so this also removes an inconsistency inside the
            # assembler: the same literal was legal as data and
            # illegal as an operand.
            if radix < 2 or radix > 16:
                raise AssemblerError(f"unsupported radix ({radix}) in {s!r}", lineno)
            i = m.end(); c = s[i]
            # >>> BLANKS INSIDE A RADIX LITERAL ARE GROUPING, NOT
            # SEPARATORS -- AND THIS PATH DID NOT KNOW IT. <<<
            # parse_dd_value's _DD_RADIX_LITERAL at the bottom of this
            # file carries the rule and the citation (MCP printed p.9
            # writes console codes as "(2)1111 1101"), but it is
            # reached only for DD DATA.  A VFL IMMEDIATE came down
            # here, where tokenize_expr skips blanks BETWEEN terms --
            # so "(2)1111 1110" was read as (2)1111 PLUS 1110, i.e.
            # 15 + 1110 = 1125, truncated to 8 bits = 101.
            #
            # THAT WAS A WRONG ANSWER, NOT A REFUSAL: MCP printed p.135
            # line 53 is "KFI(BU,8),(2)1111 1110" and the listing
            # prints 774000.00, where this compiled 312000.00 and said
            # nothing.  Found because that page left the row FAILING
            # instead of substituting the closed-up literal, which
            # would have hidden it.
            #
            # Scoped to the digits of a radix literal: consume blanks
            # only while the next non-blank is still a digit of THIS
            # radix, so "(8)40 ,2" and "(2)1111 X" still end the term
            # where they did.
            _j, _buf = i, []
            while _j < n:
                _ch = s[_j]
                if _ch in ' \t':
                    _k = _j
                    while _k < n and s[_k] in ' \t':
                        _k += 1
                    if _k < n and _is_radix_digit(s[_k], radix):
                        _j = _k
                        continue
                    break
                if not _is_radix_digit(_ch, radix):
                    break
                _buf.append(_ch); _j += 1
            if len(_buf) > 0 and _j > i and ' ' in s[i:_j]:
                tokens.append((sign, 'int', int(''.join(_buf), radix)))
                i = _j; sign = 1; continue
        numre = _TERM_NUM16 if radix > 10 else _TERM_NUM
        if c == '.' and radix != 10:
            m = numre.match(s, i + 1)
            b = int(m.group(0), radix) if m else 0
            tokens.append((sign, 'bitaddr', (0, b)))
            i = m.end() if m else i + 1; sign = 1; continue
        if c.isdigit() or (radix > 10 and c in 'ABCDEF'):
            m = numre.match(s, i)
            j = m.end()
            if j + 1 < n and s[j] == '.' and s[j + 1].isalpha() and radix == 10:
                # "262143.V H" (p.213): the word part, then a symbolic
                # bit part, which the '.' branch above reads.
                tokens.append((sign, 'bitaddr', (int(m.group(0)), 0)))
                i = j
            elif j < n and s[j] == '.':
                m2 = numre.match(s, j + 1)
                b = int(m2.group(0), radix) if m2 else 0
                tokens.append((sign, 'bitaddr', (int(m.group(0), radix), b)))
                i = m2.end() if m2 else j + 1
            else:
                tokens.append((sign, 'int', int(m.group(0), radix)))
                i = j
            sign = 1; continue
        if c.isalpha():
            name, j = _symbol_across_blanks(s, i)
            # A POINT BEHIND A SYMBOL: "M." / "M.M" / "K FUNLD.32".
            # C22-6578 printed p.64, A4.8.2(c): "A 'point' placed in
            # front of or behind a symbolized INTEGER converts it into a
            # bit address; a 'point' placed in front or behind a
            # symbolized BIT ADDRESS, however, has no effect on the
            # latter."  So the word part of an integer counts words
            # ('wordsym'); a bit address is left as it is.  The point
            # itself is left for the '.' branch, which reads what follows.
            # A blank before the point is not seen either (p.20).
            k = _next_nonblank(s, j)
            kind = 'wordsym' if k < n and s[k] == '.' else 'sym'
            tokens.append((sign, kind, name))
            i = k if kind == 'wordsym' else j; sign = 1; continue
        raise AssemblerError(f"cannot parse expression {s!r} at {s[i:]!r}", lineno)
    if not tokens:
        raise AssemblerError("empty expression", lineno)
    # >>> AN OPERATOR WITH NO TERM AFTER IT IS REFUSED. <<<  It was
    # silently dropped ("A+B-" was A+B), which hid five misreadings
    # (MCP printed pp.201, 203, 243): the "-" printed after a statement
    # is the COMMENT MARK, C28-6129 PDF p.5 -- "The beginning of a
    # comment is signaled by the character ' (an 8-4 double punch)",
    # punched with no blank before it ("TABLE' BEGIN CONVERSION") --
    # which this listing prints as "-".  The statement ends before it.
    if s[-1] in '+-':
        raise AssemblerError(
            f"expression {s!r} ends in an operator: a printed trailing "
            f"'-' is the comment mark (C28-6129 PDF p.5), not a minus", lineno)
    return tokens


class SymTab(dict):
    """The symbol table, plus the one thing a plain dict cannot carry.

    >>> A `SYN` WHOSE OPERAND IS A SYSTEM SYMBOL IS NOT A VALUE. <<<

    C22-6531 printed p.31, on `A | SYN(dds), Y`:

      "the meaning of the newly defined symbol A is that whenever A is
       written in the program, the effect is the same as if Y had been
       written.  THE MEANING OF SYN IS ALWAYS ONE OF EXACT
       SUBSTITUTION."

    `$1` is already context-dependent in this assembler -- register
    number 1 in an I or J field, bit address 000021.00 in an address
    field, which is C22-6531's own worked example.  So a symbol
    SYNned to `$1` has to stay context-dependent too, and storing its
    VALUE loses exactly that: 000021.00 in a four-bit register field
    is 0, not 1.

    MCP printed p.46 lines 22-24 are the case -- "QX INN SYN,$1",
    "QX OUT SYN,$2", "QX CF9 SYN,$3" -- and printed p.45 is where it
    shows: line 19's "LF(V+I)(BU,Q KSIZ), Q KSIZ(QX INN)" prints 81,
    not 80, and the difference is the index field.

    `sys_alias` holds the substitution for those symbols.  Every
    other SYN keeps its value in the dict, where it belongs.

    `sym_dds` holds the other half of the same sentence.  "Data
    properties (dds) associated with Y and its bit address or integer
    classification are TRANSFERRED to A", so a VFL statement that
    writes no dds of its own takes the one its operand symbol
    carries.  MCP printed p.45 lines 20 and 22 are bare --
    "KF,Q CMA" and "KF,Q BLNK" -- and both print 006600, a length
    of 6 and a byte size of 6, which is the table character's dds and
    not any default.  Before this the assembler ACCEPTED a dds on a
    SYN and silently dropped it, which is the wrong-output-no-error
    shape this project keeps finding; now it keeps it.

    `sym_int` holds the third thing the same sentence transfers.
    C22-6531 printed p.31 again: "data properties (dds) associated
    with Y and its bit address or INTEGER CLASSIFICATION are
    transferred to A."  An eighteen-bit field reads an INTEGER as
    a count of words and a BIT ADDRESS as a bit count to be
    divided by 64 (p.12's note), so which of the two a symbol is
    decides its value -- and the assembler used to guess from the
    TEXT, treating any symbol as a bit address.

    MCP printed p.48 is where that guess failed.  Lines 9-14 are
    index words whose counts are SYMBOLS -- "XW,T IOREQ,T IOC,$"
    prints count 000120, eighty -- and T IOC is "SYN,80", an
    integer.  Shifted, eighty became one.  The same page writes
    "32-2" as a literal two rows later and gets it right, which
    is what made the shape visible.

    `sym_ipart` holds what neither of those two classes can: a SYN
    whose value has BOTH a bit part and an integer part, as
    "Q SYN, SAM+N" or "Q SYN, SAM+N*2" has (G3, docs/source_audit.md).
    STRAP II does not classify such a value; it keeps the two parts.
    C22-6729 printed p.13: the vle holds "its value or the coded
    expression of the value of the symbol"; Chart RD (printed p.54)
    looks a symbol up and puts its info, or the VALUE of its
    expression, in the list; the workspace data are "I-value and
    B-value" (printed p.57); and printed p.59 Box 6 combines them only
    when "the result is ... to be made an integer, i.e., Vvint" is on,
    "otherwise" putting "integer and bit values into VALUE's output
    words, Sini and Sinb".  INSERT then adds them "according to the
    function of the address" (printed p.144).  So the symbol's two
    parts reach the using field apart.  (DERIVED: no page tabulates
    the vle's function, Fig. 22 p.191; strap2 keeps ZVALB and ZVALI.)
    The table keeps the TOTAL, bit part plus integer part, as
    eval_expr counts it; `sym_ipart` keeps the integer part of a mixed
    one, and sym_parts() gives the pair."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.sys_alias = {}
        self.sym_dds = {}
        self.sym_int = set()
        self.sym_ipart = {}


def sym_parts(symtab, up):
    """(bit part, integer part) of a defined symbol's value: an integer
    SYN is all integer, a mixed SYN is split as `sym_ipart` records, and
    anything else is all bit address.  See SymTab."""
    v = symtab[up]
    if up in getattr(symtab, 'sym_int', ()):
        return 0, v
    ip = getattr(symtab, 'sym_ipart', {}).get(up)
    if ip is not None:
        return v - ip, ip
    return v, 0


def eval_system_symbol(name, loc_bits, reg_context, lineno=None):
    if name == '':
        # >>> A BARE "$" IS THE LOCATION COUNTER, UNROUNDED, and
        # MCP printed p.12 line 43 is what says so. <<<
        #
        # C22-6531 printed p.18 leaves the counter at BIT 25 after a
        # VF and p.19 at BIT 18 after a CF, so after either of those
        # the counter is not on any boundary, and what "$" reports
        # there is a real question.  It reports the counter:
        # "X MSG 25  SYN,$" follows an eight-bit DD ending at
        # 000513.20 and the listing prints X MSG 25 at 000513.30.
        #
        # THE OTHER PAGE THAT LOOKED LIKE A COUNTER-EXAMPLE IS NOT
        # ONE.  printed p.8 line 31, "X E DD K  SYN,$-X ERR DD",
        # follows a table of VFs and prints 000047.00, a whole word
        # -- which a 25-bit VF would make 000046.71.  LINE 30 IS A
        # "CNOP", and this deck had omitted it: invisible while VF
        # claimed a whole half word, and the first thing to fail
        # when VF was corrected to 25 bits on 2026-10-23.
        return loc_bits
    up = name.upper()
    n = None
    if up.startswith('X') and up[1:].isdigit():
        n = int(up[1:])
    elif up.isdigit():
        n = int(up)
    if n is not None and 0 <= n <= 15:
        return n if reg_context else (16 + n) * 64
    # INDICATOR_SYMBOLS, not INDICATOR_BITS: "$CPU" is word 6, the
    # Other CPU register, and only the bare branch mnemonic CPU is the
    # indicator (opcodes.py, INDICATOR_SYMBOLS, with the pages).
    if up in INDICATOR_SYMBOLS:
        return 11 * 64 + INDICATOR_SYMBOLS[up]  # word 11 (indicators), bit = number
    if up in SYSTEM_SYMBOLS:
        w, b = SYSTEM_SYMBOLS[up]        # C22-6531 Appendix A register fields
        return w * 64 + b
    if up in MCP_PSEUDO_OPS:
        # "$MCP", "$RET", "$W" ...: MCP's pseudo-operations are in the
        # STRAP system symbol table (N28-1081, bound into C28-6129, page
        # 8); the values are MCP's own printed table (opcodes.py).
        w, b = MCP_PSEUDO_OPS[up]
        return w * 64 + b
    if up in MCP_PSEUDO_OPS_1964:
        # A code the March 1963 listing does not print, but C22-6678-1
        # Appendix A (printed p.42, June 1964) lists: e.g. $WEFS, $BSPS
        # and $UNLDS in the manual's own example (printed p.48).
        w, b = MCP_PSEUDO_OPS_1964[up]
        return w * 64 + b
    raise AssemblerError(f"unsupported system symbol ${name!r}", lineno)


# A SYMBOL MAY BE PRINTED WITH BLANKS INSIDE IT, and the listing does
# it constantly: "VF,S ASPUT", "SIC,S T IC", "LVI,$1,S IPT",
# "SYN,S UN A A".  C22-6531 printed p.10 defines a symbol as "any
# sequence of six or fewer ALPHABETIC AND NUMERIC characters", so a
# blank is not part of one -- IBM's assembler simply ignores blanks
# while scanning the statement field, and "S ASPUT" is SASPUT, six
# characters exactly.
#
# tokenize_expr ALSO skips blanks, but it skips them BETWEEN terms, so
# "S ASPUT" came out as two summed symbols and failed with "undefined
# symbol 'S'".  Roughly ninety decks work around this by writing the
# closed-up spelling, which assembles identically and loses the
# printed form.
#
# The rule below is deliberately the narrowest thing that fixes it:
# the WHOLE field must be letters, digits and blanks -- no operator,
# no dot, no dollar, no parenthesis -- AND the closed-up spelling must
# already be a defined symbol.  So it cannot change the meaning of any
# expression that works today; it can only resolve one that is
# currently an error, or that would otherwise silently SUM two symbols
# which is a bug either way.  Entry-mode data never reaches here:
# parse_statement_text keeps an entry datum unsplit and unstripped,
# because there a blank IS a character (eight bits of it).
_BLANKED_SYMBOL = re.compile(r'^[A-Za-z][A-Za-z0-9 ]*$')


def _bit_part(name, symtab, lineno):
    """The value of a symbolic bit part ('.V H'), counted in BITS (see
    tokenize_expr).  An integer (p.213's "V H SYN,32") counts bits --
    C22-6578 printed p.64's ".M" = 0.5 -- and a bit address (p.231's
    "V RDY SYN(BU,1),.26", used as "V SURT.V RDY" on pp.229-232) is
    unchanged by the point, which is the same number."""
    up = name.upper()
    if up not in symtab:
        raise AssemblerError(f"undefined symbol {name!r}", lineno)
    return symtab[up]


def _word_part(name, symtab, loc_bits, lineno):
    """A symbol written in front of a point: an INTEGER counts words
    (C22-6578 printed p.64, "M." = 5.0), a bit address is unchanged."""
    up = name.upper()
    if up not in symtab:
        raise AssemblerError(f"undefined symbol {name!r}", lineno)
    alias = getattr(symtab, 'sys_alias', {}).get(up)
    if alias is not None:
        return eval_system_symbol(alias, loc_bits, False, lineno)
    b, i = sym_parts(symtab, up)
    return b + i * 64     # value.py's .L: the integer part counts words


# >>> FIELD ARITHMETIC: *, / AND PARENTHESES, AS STRAP II DOES THEM. <<<
# (G3.1, docs/source_audit.md.)  STRAP I refused them: C22-6578 printed
# p.42's comment (a) on "V-ICR,$3,N*N-1.0" is "STRAP I does not perform
# multiplication of addresses, but STRAP II will do it properly".  STRAP
# II's operators are Appendix C's eight 3-bit codes, C22-6729 printed
# p.198: ".+ .L .R U- * / + -" -- the point forms, unary minus, and four
# arithmetic operators, parentheses highest (p.199 note 4).  There is no
# "**" among them, so a coded field cannot carry it.  "**" (powering) is
# MQDNUM's, a NUMERIC DD's third-order operation (printed p.107), evaluated
# to a floating word at once and never coded.  ONE PAGE READS THE OTHER
# WAY: the glossary, printed p.204, "Priority of Operations -- When
# arithmetic operations are specified in an instruction field ... 1st order
# operation + and -.  2nd order operation * and /.  3rd order operation
# **."  Its three "orders" are p.107's words, so this reads it as MQDNUM's
# (a numeric DD's operands are its "'address' field", p.207); a field
# with "**" is refused here, the only thing Appendix C leaves possible.
# "Implied multiplication is not allowed in field arithmetic" (p.207).
#
# The arithmetic itself is strap/strap2/value.py's, which carries a bit
# part B and an integer part I apart because INSERT adds them "according
# to the function of the address" (p.144).  Its rules for * and / are
# CHOSEN there (no page gives them); this path copies them so the two
# assemblers cannot disagree (tests/check_field_arithmetic.py):
#   a + c, a - c   part by part
#   a * c          an integer times anything scales both parts; two bit
#                  addresses multiply as totals into a bit part
#   a / c          by an integer: part by part, truncated toward zero; by
#                  a bit address: the totals, into an integer
#   - a            both parts
# Only a field with *, / or a parenthesis that is not a radix prefix comes
# here, so every field that assembled before reads exactly as it did.
_ARITH_FIELD = re.compile(r'[*/]|\((?!\s*\d+\s*\))')
_RADIX_PREFIX = re.compile(r'\(\s*\d+\s*\)')


def _is_arith_field(expr):
    return bool(expr) and _ARITH_FIELD.search(expr) is not None


def _arith_tokens(expr, lineno):
    """Operators, parentheses and operand texts.  A radix prefix "(8)"
    stays inside its operand, as tokenize_expr reads it."""
    out, i, n = [], 0, len(expr)
    while i < n:
        c = expr[i]
        if c in ' \t':
            i += 1
            continue
        if c in '+-*/)':
            out.append(c)
            i += 1
            continue
        if c == '(' and not _RADIX_PREFIX.match(expr, i):
            out.append(c)
            i += 1
            continue
        j = i
        if c == '(':
            j = _RADIX_PREFIX.match(expr, i).end()
        while j < n and expr[j] not in '+-*/()':
            j += 1
        text = expr[i:j].strip()
        if not text:
            raise AssemblerError(f"cannot parse expression {expr!r} at {expr[i:]!r}", lineno)
        out.append(('opnd', text))
        i = j
    return out


def _operand_bi(text, symtab, loc_bits, lineno):
    """One operand as (bit part, integer part), value.py's B and I."""
    b = i = 0
    for sign, kind, val in tokenize_expr(text, lineno):
        if kind == 'int':
            i += sign * val
        elif kind == 'bitaddr':
            b += sign * (val[0] * 64 + val[1])
        elif kind == 'bitsym':
            b += sign * _bit_part(val, symtab, lineno)
        elif kind == 'wordsym':
            b += sign * _word_part(val, symtab, loc_bits, lineno)
        elif kind == 'sym':
            up = val.upper()
            if up not in symtab:
                raise AssemblerError(f"undefined symbol {val!r}", lineno)
            alias = getattr(symtab, 'sys_alias', {}).get(up)
            if alias is not None:
                b += sign * eval_system_symbol(alias, loc_bits, False, lineno)
            else:
                sb, si = sym_parts(symtab, up)
                b += sign * sb
                i += sign * si
        elif kind == 'sys':
            b += sign * eval_system_symbol(val, loc_bits, False, lineno)
        else:
            raise AssemblerError(f"internal: bad token kind {kind}", lineno)
    return b, i


def _trunc_div(a, d):
    q = abs(a) // abs(d)
    return q if (a < 0) == (d < 0) else -q


def _arith_bi(expr, symtab, loc_bits, lineno):
    """The field as (bit part, integer part): + - below * /, unary minus,
    parentheses highest -- strap2/getfld.py's priorities, value.py's
    arithmetic."""
    toks = _arith_tokens(expr, lineno)
    pos = [0]

    def peek():
        return toks[pos[0]] if pos[0] < len(toks) else None

    def take():
        t = peek()
        pos[0] += 1
        return t

    def primary():
        t = take()
        if t == '(':
            v = total()
            if take() != ')':
                raise AssemblerError(f"parenthesis not closed in {expr!r}", lineno)
            return v
        if isinstance(t, tuple):
            return _operand_bi(t[1], symtab, loc_bits, lineno)
        raise AssemblerError(f"cannot parse expression {expr!r}", lineno)

    def unary():
        if peek() == '-':
            take()
            b, i = primary()
            return -b, -i
        return primary()

    def term():
        a = unary()
        while peek() in ('*', '/'):
            op = take()
            c = unary()
            if op == '*':
                if c[0] == 0:
                    a = (a[0] * c[1], a[1] * c[1])
                elif a[0] == 0:
                    a = (c[0] * a[1], c[1] * a[1])
                else:
                    a = ((a[0] + a[1]) * (c[0] + c[1]), 0)
            else:
                # A zero divisor is ignored, as the message says
                # (C22-6729 printed p.177: "78 DIVISION BY ZERO, DIVISOR
                # IGNORED"); strap2 gives the message, strap_asm has no
                # channel for one and gives the same word.
                d = (c[0] + c[1]) or 1
                a =((0, _trunc_div(a[0] + a[1], d)) if c[0]
                     else (_trunc_div(a[0], d), _trunc_div(a[1], d)))
        return a

    def total():
        if peek() == '+':
            take()
        a = term()
        while peek() in ('+', '-'):
            op = take()
            c = term()
            a = (a[0] + c[0], a[1] + c[1]) if op == '+' else (a[0] - c[0], a[1] - c[1])
        return a

    v = total()
    if peek() is not None:
        raise AssemblerError(f"cannot parse expression {expr!r} at {peek()!r}", lineno)
    return v


def eval_expr(expr, symtab, loc_bits, reg_context=False, lineno=None):
    # A NULL FIELD IS ALWAYS COMPILED AS A ZERO (C22-6531 printed p.7);
    # "missing fields are compiled by STRAP-II as if they contained
    # zeros" (C28-6129 PDF pp.8-9).  "BZBZ,V CSAW," (MCP printed p.215
    # line 44) prints 000000.34 04: the null branch address is zero.
    if expr is None or not expr.strip():
        return 0
    if expr and ' ' in expr.strip():
        _t = expr.strip()
        if _BLANKED_SYMBOL.match(_t):
            _closed = _t.replace(' ', '')
            if _closed in symtab:
                return symtab[_closed]
    if not reg_context and _is_arith_field(expr):
        b, i = _arith_bi(expr, symtab, loc_bits, lineno)
        return b + i          # a bit count: an integer counts bits here
    total = 0
    for sign, kind, val in tokenize_expr(expr, lineno):
        if kind == 'int':
            term = val
        elif kind == 'bitaddr':
            w, b = val
            term = w * 64 + b
        elif kind == 'bitsym':
            term = _bit_part(val, symtab, lineno)
        elif kind == 'wordsym':
            term = _word_part(val, symtab, loc_bits, lineno)
        elif kind == 'sym':
            up = val.upper()
            if up not in symtab:
                raise AssemblerError(f"undefined symbol {val!r}", lineno)
            alias = getattr(symtab, 'sys_alias', {}).get(up)
            term = (eval_system_symbol(alias, loc_bits, reg_context, lineno)
                    if alias is not None else symtab[up])
        elif kind == 'sys':
            term = eval_system_symbol(val, loc_bits, reg_context, lineno)
        else:
            raise AssemblerError(f"internal: bad token kind {kind}", lineno)
        total += sign * term
    return total


# >>> THE FUNCTION OF AN ADDRESS, C22-6729 printed p.144 (INSERT). <<<
# "Algebraic addition of bit and integer addresses is performed according
# to the type of field into which the sum is to be inserted.  For example,
# if the address SAM + 10 is to be inserted into an 18-bit address, the
# routine adds 10 full words to the address of SAM; if a 19-bit address,
# it adds 10 half words; if a 24-bit address, it adds 10 bits.  Note that
# the addition is determined by the function of the address, not the size
# of the field.  To fill the addresses in the instruction TI, 7, SAM + 10,
# PAT + 10, the routine adds 10 full words to both addresses.  Although
# SAM + 10 is a 24-bit field and PAT + 10 is a 19-bit field, both function
# as 18-bit addresses."  C28-6129 printed p.4 writes the transmit format
# "OP, J, A18(I), A'18(I')".
#
# So an address field has two units, and they are not always the same:
# the FIELD's (a bit-address term is converted to it) and the FUNCTION's
# (an integer counts it).  Each entry is (field shift, function shift),
# 2**shift bits a unit, keyed by p.144's own INSERT routine names, the
# names strap/strap2/pass2.py's inserters carry.  S18X, SIM19 and SIMC
# are not on p.144's list; they are strap2's names for functions the list
# leaves unnamed (strap2/optable.py).  This table replaced a per-call-site
# unit_shift/int_shift pair (G3.2, docs/source_audit.md).
#
# WHERE THE FUNCTION DIFFERS FROM THE FIELD: transmit's two addresses
# (p.144's own example) and LX/SX's (Reference Manual p.24, "bits 0-17
# of the effective address").  NOT HERE: SSIC24, S24CW and S1918A, whose
# p.144 lines say only "error-flagged if more than 19 [18] bits are
# specified".  That reads like a function too, but the page does not say
# so, and strap_asm compiles SIC through eval_expr (open, G3.2).  SIMAD
# (immediate VFL) is p.144's NOTE: "the immediate address is filled into
# the word according to the given field length", so its shift is per
# statement: pass ("SIMAD", length).
ADDRESS_FUNCTION = {
    "S18A": (6, 6),     # 18-bit address and I field (floating point)
    "S18CF": (6, 6),    # 18-bit count field (XW, CF)
    "S18RF": (6, 6),    # 18-bit refill field (XW, RF)
    "SIMC": (6, 6),     # an immediate count or refill (LCI ..., bits 0-17)
    "S19IA": (5, 5),    # 19-bit address and I field
    "S19KF": (5, 5),    # 19-bit address, K field (CB, indicator branch)
    "S19BBK": (5, 5),   # 19-bit branch address and K field (branch on bit)
    "SIM19": (5, 5),    # an immediate value (LVI, V+I ...)
    "S18X": (5, 6),     # LX, SX: a 19-bit field that functions as 18
    "STT19A": (5, 6),   # transmit's second address: 19-bit, functions as 18
    "STTI": (0, 6),     # transmit's first address: 24-bit, functions as 18
    "S24A": (0, 0),     # 24-bit address and I field
}


def address_function(function):
    """(field shift, function shift) for a p.144 routine name, or for
    ("SIMAD", field length): an immediate VFL address of that length
    (at most 24), whose field and function are both its length."""
    if isinstance(function, tuple):
        name, length = function
        if name != "SIMAD" or not 0 < length <= 24:
            raise ValueError(f"internal: bad address function {function!r}")
        return 24 - length, 24 - length
    return ADDRESS_FUNCTION[function]


def eval_addr_field(expr, symtab, loc_bits, function, lineno=None):
    # A BLANKED SYMBOL REACHES AN ADDRESS FIELD TOO.  eval_expr grew
    # this rule when printed p.121 printed "VF,S ASPUT"; every branch,
    # B, LV, LVI, SIC and SVA address comes down HERE instead, so
    # "B, P ERR EX" and "SIC, S COM IC" still failed with "undefined
    # symbol 'P'".  printed p.135 measured which forms land on which
    # path.  Same narrow rule as there: the whole field must be
    # letters, digits and blanks, and the closed-up spelling must
    # already be defined, so it can only resolve what is an error now.
    if expr and ' ' in expr.strip():
        _t = expr.strip()
        if _BLANKED_SYMBOL.match(_t) and _t.replace(' ', '') in symtab:
            expr = _t.replace(' ', '')
    """Evaluate an expression destined for an ADDRESS field by the
    FUNCTION of the address (ADDRESS_FUNCTION above, C22-6729 printed
    p.144), term by term: bit-address terms (W.B, symbols, system
    symbols) are converted to the FIELD's units, and an integer counts
    the FUNCTION's units.  Where the two agree this is C22-6531 p.11's
    rule, integers "add into all fields as integers; that is, the units
    digit adds into the low-order position of the field".  Where they
    differ (LX/SX: I-Box 4 p.58 prints "SX,$X0,8" as word 8 and
    "SV,$X0,2" as half-word 2 = 1.0; transmit: p.144's TI example) the
    integer lands (function - field) bits up.  eval_expr(), by contrast,
    returns a pure bit count."""
    unit_shift, fn_shift = address_function(function)
    int_shift = fn_shift - unit_shift
    if expr is None or not expr.strip():
        return 0              # a null field: see eval_expr
    if _is_arith_field(expr):
        # The parts are summed first and then converted, as strap2's
        # inserters do ((v.B >> 5) + v.I for a 19-bit address).
        b, i = _arith_bi(expr, symtab, loc_bits, lineno)
        return (b >> unit_shift) + (i << int_shift)
    total = 0
    for sign, kind, val in tokenize_expr(expr, lineno):
        if kind == 'int':
            term = val << int_shift
        elif kind == 'bitsym':
            term = _bit_part(val, symtab, lineno) >> unit_shift
        elif kind == 'wordsym':
            term = _word_part(val, symtab, loc_bits, lineno) >> unit_shift
        elif kind == 'bitaddr':
            w, b = val
            term = (w * 64 + b) >> unit_shift
        elif kind == 'sym':
            up = val.upper()
            if up not in symtab:
                raise AssemblerError(f"undefined symbol {val!r}", lineno)
            alias = getattr(symtab, 'sys_alias', {}).get(up)
            raw = (eval_system_symbol(alias, loc_bits, False, lineno)
                   if alias is not None else symtab[up])
            # >>> AN INTEGER-CLASSIFIED SYMBOL COUNTS WHAT THE FIELD
            # COUNTS AND IS NOT SCALED, which is the same rule
            # C22-6531 printed p.11 gives for a literal integer --
            # "integers add into all fields as integers" -- carried
            # through a SYN by p.31's "its bit address or INTEGER
            # CLASSIFICATION are transferred".  See SymTab.sym_int.
            # It counts the FUNCTION's units, as a literal does (p.144).
            # A MIXED SYN's two parts go in apart, as a mixed field's
            # do (SymTab.sym_ipart; printed p.59 Box 6, p.144).
            if alias is None and up in getattr(symtab, 'sym_ipart', {}):
                sb, si = sym_parts(symtab, up)
                term = (sb >> unit_shift) + (si << int_shift)
            else:
                term = (raw << int_shift if up in getattr(symtab, 'sym_int', ())
                        else raw >> unit_shift)
        elif kind == 'sys':
            term = eval_system_symbol(val, loc_bits, False, lineno) >> unit_shift
        else:
            raise AssemblerError(f"internal: bad token kind {kind}", lineno)
        total += sign * term
    return total


def _written_as_bit_address(expr, lineno=None):
    """True when this operand is spelled as a STRAP BIT ADDRESS.

    "(8)176." tokenizes as a bitaddr of word 126; "(8)176" and "126"
    are both the integer 126.  The distinction is the operand's
    SPELLING, not its value, which is exactly what separates a control
    code a programmer wrote as a number from one written as an address.
    """
    if not expr or not expr.strip():
        return False
    try:
        toks = tokenize_expr(expr, lineno)
    except Exception:
        return False
    return bool(toks) and all(kind in ('bitaddr', 'bitsym') for _s, kind, _v in toks)


def _names_an_address(expr, symtab, lineno=None):
    """True when this register expression is written as an ADDRESS.

    A register field holds a WORD NUMBER, but this assembler carries
    addresses in BITS, so an operand written as an address has to be
    divided by 64 before it can be masked.  An operand written as a
    plain integer is already the number and must not be touched.

    The distinction is the one SYN already draws (see SymTab's
    `sym_int`): "a dot, a `$` or an unclassified symbol makes it an
    address".  System symbols are excluded because
    eval_system_symbol's `reg_context` has ALREADY returned the
    register number for them -- see its `return n if reg_context`.
    """
    if not hasattr(symtab, 'sym_int'):
        return False
    try:
        toks = tokenize_expr(expr, lineno)
    except Exception:
        return False
    if any(kind == 'sys' for _s, kind, _v in toks):
        return False          # $N: already a register number
    if any(kind in ('addr', 'bitaddr', 'bitsym') for _s, kind, _v in toks):
        return True           # a dotted literal, e.g. "11.0"
    names = [v.upper() for _s, kind, v in toks if kind in ('sym', 'wordsym')]
    if not names:
        return False
    # A name the `sys_alias` chain already resolved to a REGISTER
    # NUMBER (a SYN leading back to a "$N" spelling) has had the
    # conversion done for it -- dividing again would give 0.  Measured:
    # without this, "EA SYN,$12" went from 3C to 30.
    alias = getattr(symtab, 'sys_alias', None) or {}
    if any(n in alias for n in names):
        return False
    return any(n not in symtab.sym_int for n in names)


def eval_reg(expr, symtab, lineno=None):
    """4-bit (or 1-bit, for K fields) register-number field.

    >>> A REGISTER FIELD HOLDS A WORD NUMBER, NOT A BIT ADDRESS. <<<
    Index register N lives at word 16+N (eval_system_symbol:
    `(16 + n) * 64`), so a symbol naming one carries 64 times the
    number this field wants.  Masking the raw bit value silently
    loaded the WRONG REGISTER and emitted no diagnostic:

      MCP printed p.153, measured, varying nothing else --
        EA SYN,12    ->  000002.41 3C   (the printed word)
        EA SYN,12.0  ->  000002.41 30   index silently 0, NO ERROR
        EA SYN,$12   ->  000002.41 3C

      MCP printed p.154 writes exactly the second form -- its index
      registers are SYNned by WORD ADDRESS ("E U SYN, 11.0", whose
      own printed LOCATION is 000013.00+, word 0o13 = 11) -- and four
      of its rows came out with index 0.

    This is the general case of the `TIXF` fix recorded in assemble():
    there `LX, TIXF, ...` assembled "j = 1664 & 0xF = 0" and loaded $0
    instead of $10, and it was papered over with a `sys_alias` chain
    that only covers a SYN leading back to a `$N` spelling.  1664 bits
    is word 26, and 26 & 0xF is 10 -- the conversion below.
    """
    # A NULL FIELD IS ALWAYS COMPILED AS A ZERO (C22-6531 printed p.7),
    # and a field is null when "nothing but the comma denoting the field
    # termination is written" (C28-6129 PDF p.9).  The OUTPUT program
    # prints "LVE,,AMR" on pp.204-208 and compiles 224032.01 B0: J = 0.
    if expr is None or not expr.strip():
        return 0
    # >>> A FIELD WITH ARITHMETIC, OR A MIXED SYN, GOES IN BY ITS TWO
    # PARTS (G3, 2026-11-17): (bit part >> 6) + integer part, as strap2's
    # register-field inserters (SJFLD, STJFLD, the index) do; a "$N"
    # counts word 16+N there, and 16 is 0 in four bits.  "LV, N/4, SAM"
    # was refused, and "LV, QS, SAM" with QS SYN, 1.0+2 gave 1 where
    # strap2 gives 3.  See SymTab.sym_ipart.
    if _is_arith_field(expr) or (
            getattr(symtab, 'sym_ipart', None)
            and referenced_symbols(expr, lineno) & set(symtab.sym_ipart)):
        b, i = _arith_bi(expr, symtab, 0, lineno)
        return ((b >> 6) + i) & 0xF
    v = eval_expr(expr, symtab, 0, reg_context=True, lineno=lineno)
    if _names_an_address(expr, symtab, lineno):
        v //= 64
    return v & 0xF


def _has_bit_address_term(expr, symtab, lineno=None):
    """Does this parenthetical carry at least one STRAP bit-address term?

    C28-6129 printed p.32 (PDF 36), restriction 3: 'The "I" or "K"
    fields ... must contain at least one STRAP bit address term.'
    Printed p.11 (PDF 15), "Address Field": "STRAP bit addresses, system
    symbols and programmer symbols that are defined as bit addresses are
    all legal entries in an index field ... If an integer is written in
    the index field, the meaning is entirely different.  The integer
    tells STRAP that the symbol in the address field proper has been
    defined as an array and the integer is addressing an element in that
    array."  C22-6729 printed p.203 (Appendix E): "Dimension or
    Subscript -- This is an integer specified within parentheses after a
    symbol to refer to an item within an array."  So a term is a bit
    address if it is written with a point (W.B, .B, M.), is a system
    symbol ($N, $X1, $R ...), or is a programmer symbol not classified
    as an integer (SymTab.sym_int); a bare integer or an integer-
    classified symbol is not.  An integer term BESIDE a bit-address term,
    "($1+1)", is p.34 item 8's case and stays an index."""
    texts = ([t[1] for t in _arith_tokens(expr, lineno) if isinstance(t, tuple)]
             if _is_arith_field(expr) else [expr])
    ints = getattr(symtab, 'sym_int', ())
    alias = getattr(symtab, 'sys_alias', {})
    for text in texts:
        for _s, kind, val in tokenize_expr(text, lineno):
            if kind in ('bitaddr', 'bitsym', 'wordsym', 'sys'):
                return True
            if kind == 'sym' and (val.upper() not in ints or val.upper() in alias):
                return True
    return False


def eval_index(expr, symtab, lineno=None):
    """An index (S/X) field.  As eval_reg, except that a field with
    arithmetic or a mixed SYN takes strap2's index rule (value.py, its
    S/X entries): the bit part's word if there is a bit part, else the
    integer part -- not their sum.  That rule is strap2's CHOSEN one; no
    page gives the S/X of a mixed value.  "B, SAM($1+1)" is index 1 in
    strap2, and strap_asm gave 2."""
    if expr is not None and expr.strip() and not _has_bit_address_term(expr, symtab, lineno):
        raise AssemblerError(
            f"({expr.strip()}) after a datum has no bit-address term, so it is "
            f"a SUBSCRIPT, not an index (C28-6129 printed p.11: 'If an integer "
            f"is written in the index field, the meaning is entirely "
            f"different ... addressing an element in that array'; printed p.32 "
            f"restriction 3; C22-6729 printed p.203, 'Dimension or Subscript').  "
            f"Subscripts are not implemented, and what STRAP II assembles after "
            f"messages 72/74 (C22-6729 p.177) is not printed; and C28-6129 "
            f"printed p.26 reads the (7) of 'INFO(7)(.30)1265' as a RADIX, a "
            f"third reading, also not built.  Write an index as a bit "
            f"address, e.g. ($3)", lineno)
    if expr is not None and expr.strip() and (
            _is_arith_field(expr) or (
                getattr(symtab, 'sym_ipart', None)
                and referenced_symbols(expr, lineno) & set(symtab.sym_ipart))):
        b, i = _arith_bi(expr, symtab, 0, lineno)
        return ((b >> 6) if b else i) & 0xF
    return eval_reg(expr, symtab, lineno)


def referenced_symbols(expr, lineno=None):
    """Programmer symbol names (uppercased) an expression's 'sym' tokens
    reference -- a pure syntax scan, unlike eval_expr, so it can be
    called before those symbols are known to exist. Used by SYN's
    fixpoint resolution (see assemble()) to test "would this expression
    evaluate cleanly right now" without triggering eval_expr's
    undefined-symbol error itself."""
    if _is_arith_field(expr):
        # A field with *, / or arithmetic parentheses (G3.1): the names in
        # each operand, which tokenize_expr reads as it does any field.
        return {name for t in _arith_tokens(expr, lineno) if isinstance(t, tuple)
                for name in referenced_symbols(t[1], lineno)}
    return {val.upper() for sign, kind, val in tokenize_expr(expr, lineno)
            if kind in ('sym', 'bitsym', 'wordsym')}


# ---------------------------------------------------------------------
# Statement-level parsing: name field, operation + parenthesized
# modifiers, comma-separated fields (each optionally carrying its own
# trailing parenthesized index modifier).
# ---------------------------------------------------------------------

def split_top_level(s, sepchar=','):
    parts, depth, cur = [], 0, ''
    for c in s:
        if c == '(':
            depth += 1; cur += c
        elif c == ')':
            depth -= 1; cur += c
        elif c == sepchar and depth == 0:
            parts.append(cur); cur = ''
        else:
            cur += c
    parts.append(cur)
    return parts


def split_field_trailing_paren(field):
    field = field.strip()
    if field.endswith(')'):
        depth = 0
        for k in range(len(field) - 1, -1, -1):
            c = field[k]
            if c == ')':
                depth += 1
            elif c == '(':
                depth -= 1
                if depth == 0:
                    base = field[:k].strip()
                    # A PARENTHESIS AFTER AN OPERATOR IS ARITHMETIC, NOT
                    # AN INDEX (G3.1): "SAM-(N+1)".  STRAP II classifies
                    # a parenthesis by what came before it, and one at
                    # the start of a datum, after an operator, is
                    # arithmetic (strap2/getfld.py _paren; C22-6729
                    # p.85 Boxes 43-49); an index "must be the last
                    # entry in the field" and follows a datum (p.207).
                    if base and base[-1] in '+-*/':
                        return field, None
                    # >>> SO IS A WHOLE FIELD IN PARENTHESES WITH AN
                    # OPERATOR INSIDE, "(N+1)". <<<  C22-6729 printed
                    # p.85, Boxes 43, 44, 49: "If there was no operator
                    # to make the parentheses arithmetic, the coded
                    # expression is set to indicate a sub-expression";
                    # Boxes 76-78: "If the parenthesis could not be
                    # arithmetic, Gfsfxb (processing-subscript
                    # indicator) is turned on".  So an operator inside
                    # is what makes them arithmetic, and without one
                    # the parenthesis is S/X on a zero datum -- MCP
                    # printed p.126's "KV,2,($1)", 000000.04 91, below.
                    # CHOSEN, as strap2's getfld.py _paren chooses it:
                    # Box 76 draws no test, and "an operator" is any of
                    # Appendix C's (printed p.198): + - * /, a unary
                    # minus, and the point (".+ .L .R"), so "(N.)" and
                    # "(17.0)" are arithmetic too.  A g.p. "(.n)" is
                    # not this (Boxes 64-66).  Measured against strap2
                    # (tests/check_field_arithmetic.py).
                    inner = field[k + 1:-1]
                    if (not base and re.search(r'[-+*/.]', inner)
                            and ',' not in inner
                            and not re.fullmatch(r'\s*\.\s*\d+\s*', inner)):
                        return field, None
                    # >>> AN OMITTED ADDRESS IN FRONT OF AN INDEX IS A
                    # ZERO. <<<  MCP printed p.126 line 11 is
                    # "KV,2,($1)" and the listing compiles it to
                    # 000000.04 91 -- address zero, indexed by $1.
                    # C22-6531 printed p.7 is the rule, and this file
                    # already quotes it for DR and VF: "the instruction
                    # is compiled as if the missing fields contained
                    # zeros ... A NULL FIELD IS ALWAYS COMPILED AS A
                    # ZERO."  Without this the row died at PARSE time
                    # with "empty expression", which costs the whole
                    # page rather than one row.
                    #
                    # Scoped to a field that HAS an index parenthetical:
                    # a wholly empty field still reaches the callers as
                    # empty, so the places that legitimately refuse one
                    # (an address field with nothing at all) keep
                    # refusing it.
                    return (base if base else '0'), field[k + 1:-1].strip()
        raise AssemblerError(f"unbalanced parens in field {field!r}")
    return field, None


def parse_statement_text(text, lineno=None):
    """Returns (op, mods, fields, entry).

    `entry` is the ENTRY MODE PREFIX, the parenthesised group STRAP
    allows IN FRONT of a DD -- "(IQS*)DD(BU,64,8), MESSAGE*".  It is
    returned raw, terminator and all, because the terminator is the
    programmer's choice and not part of the mode name (C28-6129
    printed p.16; see charsets.py).  Nothing else in this assembler's
    grammar starts a statement with "(", so the test is unambiguous.

    WITH AN ENTRY MODE, THE DATUM IS NOT SPLIT ON COMMAS.  A converted
    message is one datum of raw text, and MCP writes commas inside one
    -- printed p.2 line 4's "(CC*)DD(BU,,12),B  HED,REP,11E11BSP,LOAD,,
    *" is a single card-code string.  Blanks are not stripped either:
    they are characters, they occupy eight bits each, and the location
    counter in the listing is what checks that they were counted.
    """
    text = text.strip()
    entry = None
    # AN ALPHABETIC MODE'S TERMINATOR IS ANY ONE CHARACTER, a paren
    # included.  C28-6129 printed p.29 (PDF p.33): "(Az)DD(BU, FL,
    # BS), alphabetic information to "z"", and likewise (IQSz), (Pz),
    # (CCz).  MCP printed p.360 lines 38-47 choose "(" because their
    # data hold "*" -- "(A()DD(BU),..." -- and the parenthesis count
    # below never closes on that.  So the alphabetic modes are matched
    # first as mode letters, exactly one character, and ")" before the
    # operation.
    m = re.match(r"\((A|IQS|P|CC)(.)\)(?=[A-Za-z])", text)
    if m:
        entry, text = text[1:m.end() - 1], text[m.end():]
    elif text.startswith('('):
        depth, j = 0, 0
        for j, c in enumerate(text):
            if c == '(':
                depth += 1
            elif c == ')':
                depth -= 1
                if depth == 0:
                    break
        after = text[j + 1:]
        if after[:1].isalpha():
            entry, text = text[1:j], after
    # A NUMERIC ENTRY MODE IS A RADIX, NOT A CHARACTER SET, so it
    # takes the ORDINARY comma-separated field parse below rather
    # than the converted-datum one here.  `entry` is still carried on
    # the statement; entry_radix reads it and the DD emitter applies
    # it to each field.  MCP printed p.64's eight
    # "(8)DD(BU,8),n,m,0" rows are the instance, and its line 27
    # ("...,10,0,0" printing 010 for TAPE's equipment code EIGHT) is
    # what says the radix is octal.
    if entry is not None and not entry.strip().isdigit():
        # op(mods),<raw datum up to and excluding the terminator>
        k, depth = 0, 0
        while k < len(text):
            c = text[k]
            if depth == 0 and c == ',':
                break
            if c == '(':
                depth += 1
            elif c == ')':
                depth -= 1
            k += 1
        head, datum = text[:k], text[k + 1:] if k < len(text) else ''
        op, mods, _, _ = parse_statement_text(head, lineno)
        term = entry[-1:]
        if not term:
            raise AssemblerError(
                f"entry mode {entry!r} has no end-of-statement character "
                f"(C28-6129 printed p.16)", lineno)
        cut = datum.rfind(term)
        if cut < 0:
            raise AssemblerError(
                f"entry-mode datum is not terminated by {term!r}: {datum!r}",
                lineno)
        return op, mods, [datum[:cut]], entry
    i, depth = 0, 0
    while i < len(text):
        c = text[i]
        if depth == 0 and c in '(,':
            break
        if c == '(':
            depth += 1
        elif c == ')':
            depth -= 1
        i += 1
    op = text[:i].strip()
    rest = text[i:]
    mods = []
    while rest.lstrip().startswith('('):
        rest = rest.lstrip()
        depth, j = 0, 0
        for j, c in enumerate(rest):
            if c == '(':
                depth += 1
            elif c == ')':
                depth -= 1
                if depth == 0:
                    break
        mods.append(rest[1:j])
        rest = rest[j + 1:]
    rest = rest.lstrip()
    fields = []
    if rest.startswith(','):
        fields = [f.strip() for f in split_top_level(rest[1:], ',')]
    elif rest.strip():
        raise AssemblerError(f"unexpected trailing text {rest!r}", lineno)
    # >>> THE OPERATION FIELD IS SIX COLUMNS AND ITS BLANKS ARE
    # PADDING. <<<  MCP printed p.132 lines 20-26 print "BCBJ Z",
    # "BOP  Z", "BAD  Z", "BEXE Z", "BUSAZ ", "BDS Z ", "BIF Z " --
    # one branch-on-indicator-and-clear each, the mnemonic laid out
    # across the field.  This is the same rule that already applies
    # inside a SYMBOL (see _BLANKED_SYMBOL): C22-6531 printed p.10
    # makes a name alphameric, so a blank is never part of one, and
    # STRAP ignores blanks while scanning a field.
    #
    # Safe unconditionally here, unlike in an operand: an operation is
    # a mnemonic or it is empty.  A statement with a BLANK operation
    # field -- the parameter half words of a SIC/B calling sequence,
    # printed p.133 lines 44-45 -- has no blanks to strip, because
    # parse_statement_text has already reduced it to "".
    if op:
        op = op.replace(' ', '').replace('\t', '')
    # >>> "$OP" IS OP WITH ITS ERROR MARKS SUPPRESSED. <<<  C28-6129
    # printed p.10 (PDF p.14): "Another special use of the $ character
    # is to prefix any operation code in this manner: $OP.  This
    # directs the compiler to suppress any error indications that arise
    # in connection with the compilation of this statement."  C22-6531
    # says the same.  So the binary is OP's, and printed p.279 line 25
    # "$TI,1,-1.0(LIODX),1.0(LXPP)" prints exactly TI's -- with no
    # error asterisk after its location, where its neighbours on lines
    # 5, 22 and 38 carry one (N28-1081 Revised Appendix D, C28-6129 PDF
    # p.71).  This assembler prints no error marks, so the prefix has
    # nothing else to do.  A lone "$" is not an operation and is left
    # alone.  "Any operation code" includes the arithmetic mnemonics
    # that start with a sign: MCP printed p.413 line 9 prints
    # "$-(BU,18),TCHSXW,-60", the VFL subtract.
    if op and op.startswith('$') and len(op) > 1 and (op[1].isalpha()
                                                      or op[1] in '+-*/'):
        op = op[1:]
    if op:
        op, mods = ibm_spelling(op, mods)
    # `entry` rather than None: it is None for an ordinary statement
    # anyway, and a NUMERIC entry mode reaches here (see the note
    # above) and must keep its radix for entry_radix to find.
    return op, mods, fields, entry


class Statement:
    def __init__(self, lineno, name, op, mods, fields, raw, entry=None,
                 pents=()):
        self.lineno, self.name, self.op, self.mods, self.fields, self.raw = \
            lineno, name, op, mods, fields, raw
        self.entry = entry   # entry-mode prefix, raw; see parse_statement_text
        self.pents = list(pents)  # parenthetical integer entries, (n, expr)
        self.addr = None  # filled in by pass 1: bit-count location


# A trailing PARENTHETICAL INTEGER ENTRY: "(.n)A", with an optional
# radix inside the parentheses on either side of the bit address
# ("(.32, 8)" and "(8, .32)" both mean octal, rightmost bit 32).  The
# expression tail carries no parentheses of its own, which is what
# keeps this apart from an index modifier "($12)" and from a radix
# prefix "(8)7.0".
_PENT = re.compile(r'\(\s*(?:(\d+)\s*,\s*)?\.(\d+)\s*(?:,\s*(\d+)\s*)?\)([^()]*)$')


def split_parenthetical_entries(field, lineno=None):
    """field -> (field without its trailing "(.n)A" groups, [(n, expr)]).

    C28-6129 Section II, printed p.25, "Field Entry Mode":

      "A final STRAP entry mode that is used as a field entry mode is
       the parenthetical integer entry mode.  This mode permits any
       integer or pattern of bits to be stored in any bit position of
       an instruction or pseudo operation that produces binary output.
       The general format for this entry mode is:  (.n)A(n+1)
       The symbol .n represents the BIT ADDRESS OF THE RIGHTMOST BIT
       of the field into which the integer or bit pattern is to be
       entered.  The integer A(n+1) is formed as an unsigned field,
       n+1 bits in length..., and inserted into the leftmost n+1 bits
       of the addressed instruction or data entry field by means of a
       LOGICAL OR type operation."

    printed p.26 adds the rule this function depends on: "the
    parenthetical entry must follow all other information in the field
    in which it does appear", so the groups are always a SUFFIX and
    are peeled off the right.  Several in a row are legal and OR
    together -- that is why the manual specifies OR and not store.

    The returned expressions are in source form; a radix written
    inside the parentheses is moved onto the expression as the radix
    prefix the evaluator already understands.
    """
    entries = []
    while True:
        m = _PENT.search(field)
        if not m:
            break
        radix = m.group(1) or m.group(3)
        n, expr = int(m.group(2)), m.group(4).strip()
        if not expr:
            raise AssemblerError(
                f"parenthetical integer entry (.{n}) has no value after it "
                f"(C28-6129 printed p.25)", lineno)
        if radix:
            expr = f"({radix}){expr}"
        entries.append((n, expr))
        field = field[:m.start()]
    entries.reverse()
    return field, entries


# Pseudo-operations that "give instructions to the compiler but result
# in no binary output" -- C28-6129 printed p.26 names SCL, DDI and END
# and says the entry mode "cannot be used" in them.  SCL is this
# assembler's SLC.
_PENT_FORBIDDEN = {'SLC', 'DDI', 'END', 'SYN'}


def iter_statements(source):
    for lineno, raw in enumerate(source.splitlines(), 1):
        code = raw.split('!', 1)[0]
        if not code.strip():
            continue
        if code[0] not in ' \t':
            m = re.match(r'^(\S+)\s+(.*)$', code)
            name, statement = (m.group(1), m.group(2)) if m else (code.strip(), '')
        else:
            name, statement = None, code.strip()
        first = True
        for sub in statement.split(';'):
            sub = sub.strip()
            if not sub:
                continue
            op, mods, fields, entry = parse_statement_text(sub, lineno)
            pents = []
            if entry is None:
                # With an entry-mode prefix the datum is raw text (a
                # message), not an expression, so nothing is peeled
                # off it -- see parse_statement_text.
                clean = []
                for f in fields:
                    f2, es = split_parenthetical_entries(f, lineno)
                    if es and f.strip() and not f2.strip():
                        # C28-6129 printed p.26: the parenthetical
                        # entry is "a modification of the addressed
                        # field ... OR IN PLACE OF such a field", and
                        # the manual's own instruction example,
                        # "E+I, (.8)41", writes nothing else in the
                        # field.  printed p.4: "missing fields are
                        # compiled by STRAP-II as if they contained
                        # zeros", so that is what is left behind --
                        # and only when the entry consumed something
                        # that was there, never for a field the
                        # programmer wrote empty.
                        #
                        # THIS IS THE GENERAL RULE APPLIED WIDER THAN
                        # THE MANUAL ILLUSTRATES IT: p.26 shows an
                        # entry in place of an ADDRESS field only.
                        # Written in place of a field where zero is
                        # not neutral -- a TRANSMIT's J, where zero
                        # means sixteen (Ref. Man. printed p.30) --
                        # the statement compiles J = 0 and means
                        # sixteen, which is what writing the field
                        # null means anyway.  No row in the corpus
                        # does it; this note is here so the next one
                        # is read rather than assumed.
                        f2 = '0'
                    clean.append(f2)
                    pents.extend(es)
                fields = clean
            if pents and op.upper() in _PENT_FORBIDDEN:
                raise AssemblerError(
                    f"{op.upper()} produces no binary output, so a "
                    f"parenthetical integer entry cannot appear in it "
                    f"(C28-6129 printed p.26)", lineno)
            yield Statement(lineno, name if first else None, op, mods, fields,
                            sub, entry, pents)
            first = False


# ---------------------------------------------------------------------
# VFL/FP mnemonic + data-description resolution (C22-6531 "Data
# Description": how the compiler disambiguates a mnemonic that could be
# either a VFL or a floating point op).
# ---------------------------------------------------------------------

def parse_dds(mod_text, lineno=None):
    """Returns (mode:str, length_expr:str|None, bs_expr:str|None)."""
    parts = [p.strip() for p in split_top_level(mod_text, ',')]
    mode = parts[0].strip().upper()
    length = parts[1].strip() if len(parts) > 1 and parts[1].strip() else None
    bs = parts[2].strip() if len(parts) > 2 and parts[2].strip() else None
    return mode, length, bs


def dr_count(stmt, symtab=None):
    """DR's dimension, written in parentheses: "DR(BU,64),(3)".
    C28-6129 Appendix B calls DR a Data Reservation and MCP writes it
    with the count parenthesised; a bare count is accepted too.

    >>> THE DIMENSION MAY BE A SYMBOL, AND MCP'S ASSIGN PROGRAM
    WRITES IT THAT WAY THROUGHOUT. <<<  This used to evaluate against
    an EMPTY symbol table, so only a literal could ever resolve --
    which was enough while every DR this project had read was
    "DR(BU,64),(3)" or "DRZ(BU),100".  Printed p.62 is six rows of
    "DRZ(BU,64),(T PPC)", "(T IOC)", "(T FRC)", "T UIOC-1" and
    "T UFRC", whose counts are the six SYN cards on printed p.60 --
    declared there with NULL in the binary column because a SYN
    compiles nothing, and spent here.  "T UIOC-1" is an EXPRESSION in
    a symbol, which is why this takes the whole symbol table and not
    a lookup.

    `symtab` is optional only so the two call sites can be read in
    either order; both pass it.

    >>> AN ARRAY: SEVERAL DIMENSIONS, AND THE COUNT IS THEIR PRODUCT.
    <<<  C22-6531 printed p.34: "A DR(dds),(L,L',L",...)" "reserves
    space for an L x L' x L" x ... array of data fields", the counter
    skipped by the field length "multiplied by the product of the
    dimensions of the array".  MCP printed p.240 lines 17-18 are
    "DRZ(BU,64),(34,15)": 510 words, which is what the page's next
    LOCATION and its V BF2 / R UNLD labels require."""
    if len(stmt.fields) != 1:
        raise AssemblerError("DR takes one dimension field", stmt.lineno)
    f = stmt.fields[0].strip()
    if f.startswith('(') and f.endswith(')'):
        f = f[1:-1]
    n = 1
    for dim in f.split(','):
        d = eval_expr(dim, symtab if symtab is not None else {}, 0,
                      lineno=stmt.lineno)
        if d < 1:
            raise AssemblerError(f"DR dimension {d} is not positive", stmt.lineno)
        n *= d
    return n


def entry_radix(stmt):
    """The RADIX of a numeric entry mode, or None.

    C22-6531 defines "(R)" as an entry mode and strap_asm has always
    honoured it on a VALUE -- eval_expr's _TERM_RADIX accepts
    "(8)7.0" anywhere an expression is allowed.  MCP's ASSIGN program
    writes it on the OPERATION instead: printed p.64 lines 6, 9, 12,
    15, 18, 21, 24 and 27 are each "(8)DD(BU,8),n,m,0", one statement
    compiling three eight-bit bytes whose values are OCTAL.

    SEVEN OF THE EIGHT ROWS CANNOT TELL THE RADIX, because their type
    codes are 1 through 7.  THE EIGHTH CAN: line 27 is
    "(8)DD(BU,8),10,0,0", commented "-SAME AS ABOVE - TAPE", and the
    listing's BINARY OUTPUT column prints 010.  Tape's equipment code
    is EIGHT; ten OCTAL is eight, ten DECIMAL would print 012.  The
    row is the oracle and it says octal.

    Without this a numeric entry mode was read as a CHARACTER mode
    whose last character is the end-of-statement character (C28-6129
    printed p.16's rule for "(IQS*)"), so "(8)" meant "mode '',
    terminated by 8" and the row failed with "entry-mode datum is not
    terminated by '8'"."""
    if stmt.entry is None:
        return None
    body = stmt.entry.strip()
    if body.startswith('(') and body.endswith(')'):
        body = body[1:-1]
    body = body.strip()
    return int(body) if body.isdigit() else None


def entry_mode_name(stmt):
    """The mode letters of an entry-mode prefix, terminator removed.
    C28-6129 printed p.16: the last character of the field is the
    END-OF-STATEMENT CHARACTER and is the programmer's choice, so
    "(IQS*)" and "(IQSX)" are the SAME mode with different
    terminators."""
    return stmt.entry[:-1].strip().upper()


def entry_byte_size(stmt, symtab=None):
    """The per-character width of a converted DD, from the dds's third
    element.  C28-6129 printed p.16: "in a DD statement, the byte size
    of converted characters may range from one through 12 ... However,
    the byte size in a 7030 statement may range from 1 through 8
    because the byte size field is restricted to 3 bits" -- which is
    what makes MCP's "(CC*)DD(BU,,12)" legal.

    >>> AND A MISSING OR ZERO BYTE SIZE IS EIGHT, which is the rest of
    that same sentence: "Therefore, byte size is treated MODULO 8 by
    STRAP."  A three-bit field cannot hold 8, so 8 is written as 0 --
    and C22-6531 printed p.7 makes a null field compile as a zero, so
    an omitted byte size reaches the same place.  This is the 7030's
    standing idiom, not a special case for DD: Reference Manual
    printed p.30 reads a zero immediate TRANSMIT count as sixteen and
    a zero control-word count as 2**18 by the identical argument.

    FOUND ON PRINTED p.37, whose lines 42 and 43 are
    "(AX)DD(BU),03/15/63X" and "(AX)DD(BU),  /  /63X" with no byte
    size at all.  The listing puts the second at 002165.00, exactly
    one word after the first, and S END CM one word after that -- so
    eight characters occupy sixty-four bits and the per-character
    width is eight.  Six would have put them 48 bits apart.
    """
    if not stmt.mods or not stmt.mods[0].strip():
        raise AssemblerError("a converted DD needs a data description "
                             "with a byte size", stmt.lineno)
    _, _, bs_expr = parse_dds(stmt.mods[0], stmt.lineno)
    bs = 0 if bs_expr is None else eval_expr(bs_expr, symtab or {}, 0,
                                             lineno=stmt.lineno)
    if bs == 0:
        bs = 8                      # modulo 8, C28-6129 printed p.16
    if not 1 <= bs <= 12:
        raise AssemblerError(f"byte size {bs} is outside C28-6129 printed "
                             f"p.16's range of one through twelve", stmt.lineno)
    return bs


class _CardCodeTable:
    """Entry mode CC as a lookup: each character is its card column's
    punches as a 12-bit byte (C28-6129 printed p.16, PDF 20: "converted
    to 12-bit bytes, where each byte reflects the multiple punch actually
    read in the appropriate card column").  The punches are C22-6678-1
    App. F p.56's (strap/cards.py).  The bit order, row 12 high, then
    11, 0, 1-9, is the column as read: MCP's loader table ATBL (printed
    p.331 lines 24-38) compares column 1 with 4200 for B, 2010 for O
    (tests/check_strap2_punch.py G9).  STRAP II's pass2._cc_b agrees."""

    def __contains__(self, ch):
        import cards as hollerith
        try:
            hollerith.column_bits(ch)
        except ValueError:
            return False
        return True

    def __getitem__(self, ch):
        import cards as hollerith
        return hollerith.column_bits(ch)


def entry_table(stmt):
    name = entry_mode_name(stmt)
    if name == 'CC':
        return _CardCodeTable()
    if name not in ENTRY_MODES:
        raise AssemblerError(
            f"entry mode {name!r} is not implemented.  Reference Manual "
            f"printed p.166 gives A (the 48 Character Set) and IQS (the "
            f"89 Character Set), CC is the card's punches (C28-6129 "
            f"printed p.16), and P (ECS 120) is untranscribed -- "
            f"see strap/charsets.py", stmt.lineno)
    return ENTRY_MODES[name]


# >>> THE LISTING PRINTS THE IMMEDIATE "I" INSIDE A TWO-CHARACTER
# OPERATION, and that is a SPELLING, not a different instruction.
#
# MCP printed p.95 line 55 and printed p.96 both print "*I+", which
# this assembler reads as an unknown mnemonic.  The operation is "*+"
# carrying Appendix A footnote 3's immediate suffix ("This operation
# code may be suffixed by the letter 'I' to invoke immediate
# addressing"), written by IBM with the I in the middle.
#
# THE BITS SAY SO, which is what keeps this out of Rule 4's way --
# the meaning comes from the opcode table, not from listing usage.
# p.95 line 55 prints 070000.00 80 406027.23 90.  Written "*I" it
# assembles to ...406027.21 90: the 18-bit immediate, the length, the
# offset and the opcode byte all match and the entire delta is 0o02
# in the printed .21/.23 field, which is IBM bit 54 -- the MSB of
# code6, the single bit separating "*" (0b011001) from "*+"
# (0b111001).  Printed p.96 confirms it independently: written "*+I"
# the row assembles to the printed word bit for bit in both halves.
#
# Compare E+I / E+AI / E-I / E-AI in strip_fp_sign, the family whose
# modifier letters already sit inside the mnemonic.  Only spellings a
# PAGE actually prints belong here; "*I+" has two witnesses.
# IBM'S PRINTED SPELLINGS OF OPERATIONS THIS ASSEMBLER WRITES ANOTHER WAY.
#
# C28-6129 (the STRAP-II Reference Manual) prints its whole operation set:
# Appendix A pp.44-45, Appendix C pp.47-53 (every modified form written
# out), and the April 1963 newsletter N28-1081 bound into it; the guide
# C22-6729 prints its own Appendix B on pp.195-196.  This assembler's
# grammar puts the sign modifiers after the operation ("*+A", "+MGN");
# IBM puts them where Appendix C prints them ("*A+", "+NMG").  Each row
# below is a printed spelling and the spelling here that assembles to
# the same bits; tests/check_ibm_spellings.py assembles both.
#   *A+ *N+ *NA+   C28-6129 p.48 (FP), p.44 "V *N+"; *NI+ p.49 note 1
#   +NMG D+NMG M+NMG   N28-1081 p.12
#   CBZR and its + - H   p.51 "CBRZ or CBZR", p.44
#   SU    p.53 "LOC = SU", p.44 "Select Unit (same as Locate)"
#   NOPRINT, PUNSYN   the guide's App. B p.195 ("PUNSYN(or PUNSYM)");
#         PRNNOR   N28-1081 p.9.  The guide's text writes NOPRNT and
#         PRNOR, which is what this assembler has.
# And an I-O operation with SEOP written into its name, "SPFLSEOP": the
# guide's App. B p.196 and N28-1081 pp.10-11 print these as operations of
# their own (eight characters at most, App. B footnote 2), where MCP writes
# SPFL(SEOP).  Both mean the operation with the SEOP secondary.
# The 7030 STRAP II's table holds each printed spelling as its own entry
# (MBSPEC, p.93, swaps only keypunch-confusable characters).
IBM_SPELLING = {
    "*A+": "*+A", "*N+": "*+N", "*NA+": "*+NA", "*NI+": "*+NI",
    "+NMG": "+MGN", "D+NMG": "D+MGN", "M+NMG": "M+MGN",
    "CBZR": "CBRZ", "CBZR+": "CBRZ+", "CBZR-": "CBRZ-", "CBZRH": "CBRZH",
    "SU": "LOC",
    "NOPRINT": "NOPRNT", "PUNSYN": "PUNSYM", "PRNNOR": "PRNOR",
}


def ibm_spelling(op, mods):
    """(op, mods) with a printed IBM spelling rewritten to this file's."""
    u = op.upper()
    if u.endswith("SEOP") and len(u) > 4:
        base = IBM_SPELLING.get(u[:-4], u[:-4])
        if (base in IO_FUNCTION_OPS or base in ("LOC", "REW")) \
                and "SEOP" not in [m.strip().upper() for m in mods]:
            return base, list(mods) + ["SEOP"]
    return IBM_SPELLING.get(u, op), mods


VFL_INFIX_IMMEDIATE = {
    "*I+": "*+I",
}


def classify_connective(op):
    """C/CM/CT + exactly 4 binary digits (X22-6533 pocket card
    "CONNECTIVES" table: xxxx00111 = C "Connect" (result -> accumulator),
    xxxx01111 = CM "Connect to Memory" (result -> storage), xxxx10111 =
    CT "Connect for Test" (result discarded, indicators only); xxxx is
    the connective function 0-15, Reference Manual Figure 20). Returns
    (suffix_name, conn:int) or None. Tries CM/CT before C so "CM0101"
    doesn't match the shorter "C" prefix first.
    """
    if op in CONNECTIVE_ALIASES:
        return CONNECTIVE_ALIASES[op]
    for name in ('CM', 'CT', 'C'):
        if op.startswith(name) and len(op) == len(name) + 4:
            digits = op[len(name):]
            if all(ch in '01' for ch in digits):
                return name, int(digits, 2)
    return None


# A CONNECTIVE WITH A NAME OF ITS OWN.
#
# X22-6533 page 4 lists "LF  Load Field" under VARIABLE FIELD LENGTH,
# and page 2's INTEGER ARITHMETIC opcode table does not have it -- so
# it looks like a missing instruction.  It is not: it is the
# connective C0011, which this assembler has always encoded.
#
# HOW THAT WAS ESTABLISHED, and the method matters more than the
# answer.  MCP printed p.5 line 12 prints
#
#     000136.00   000551.00 80   025300.46 70   LF(BU,21,3),X ERR AD,1
#
# Split by the integer-arithmetic format the word gives LENGTH 21 and
# BS 3, matching the written (BU,21,3), and OFFSET 1 matching the
# written ,1 -- and then modifier bits 0, 0, 1 with operation 100111.
# Both of those are wrong: BU sets the first modifier bit to 1 and the
# third to 0, and 100111 is no integer operation on the card.  THE
# FIELD BOUNDARIES WERE RIGHT AND THE FIELD MEANINGS WERE WRONG.
# Reference Manual printed p.168's "Complete Operation and Modifier
# List" puts connectives in a box of their own, ccccxx111iiii, with no
# Classes and no Modifiers footer, because bits 51-54 are the
# connective function.  Bits 51-59 of MCP's word are 001100111, which
# is the pocket card's C ("Connect", xxxx00111) with xxxx = 0011, and
# assembling C0011 with the same operands reproduces the word exactly.
#
# The semantics agree too: the pocket card's CONNECTIVES table gives
# function 3 the result bits 0 0 1 1 for operand combinations m a =
# 00, 01, 10, 11, printed symbolically as "m" -- the memory operand
# replaces the accumulator field.  That is Load Field, and C sends the
# result to the accumulator.
#
# SF ("Store Field") IS DELIBERATELY ABSENT FROM THIS ASSEMBLER --
# but NOT from the manual, which corrects what this comment used to
# say.  C22-6531 Appendix A's "ALPHABETIC LIST OF OPERATIONS",
# printed p.57, lists "V  SF  Store Field" directly under "V  LF  Load
# Field", both with a blank footnote column.  What the table does not
# give is either one's connective number, so SF's would still be a
# guess, and that is why it is still not here.  LF's number was
# recovered from an assembled word (MCP printed p.5 line 12, above);
# no assembled SF has been found in this corpus.
# >>> TWO MNEMONICS THAT ARE CONNECTIVES WEARING ANOTHER NAME. <<<
#
# "LF" looked like a missing instruction and is C0011 -- established
# 2026-10-20 from MCP printed p.5 line 12, and the tell was that the
# decoded modifier bits contradicted the written "(BU)", because for
# a connective bits 51-54 are the FUNCTION and not abc.
#
# "SF" IS ITS MIRROR, found the same way on 2026-10-23 from MCP
# printed p.39 line 52, "SF(BU,18,3),$12", which prints
#
#     002254.00  000034.00 80  022300.12 F0
#
# The trailing F0 is CM, Connect to Memory (C is 70, CT is 77), and
# the ".12" is bits 18-23 of the right half word -- bits 19-22 of
# which are the connective function: 0101, FIVE.  CM0011 renders
# ".06" and does not match; CM0101 renders ".12" and does.
#
# AND THE PAIR MAKES SENSE AS A PAIR, which is what makes it more
# than a fitted constant.  A connective's four bits are a TRUTH
# TABLE over (accumulator bit, memory bit), so 0011 and 0101 are the
# two operand-selecting functions -- one takes the memory operand,
# the other the accumulator operand.  LOAD FIELD moves memory into
# the accumulator with C (result to accumulator); STORE FIELD moves
# the accumulator into memory with CM (result to storage).  Same
# datapath, the other projection, and the other half of the table.
#
# BOTH ARE PRINTED, found 2026-11-15: C28-6129 Appendix C printed p.50,
# "Pseudo-Connectives ... LF = C0011  SF = CM0101" -- a second witness
# for each recovered value, and they agree.
CONNECTIVE_ALIASES = {
    'LF': ('C',  0b0011),
    'SF': ('CM', 0b0101),
}


def strip_fp_sign(op):
    """An FP op mnemonic may carry a sign-modifier suffix (pocket card
    X22-6533 "L(N,A,NA)" etc.; the FP diagnostic jb_af1c writes them as
    LN/LA/LNA): N = negative sign (invert), A = absolute sign (force
    positive), NA = both. Returns (base, absSign, invSign) if `op` is a
    known FP op with such a suffix, else None. Verified bit-for-bit
    against jb_af1c's printed machine code (verify_fp_signmods.py):
    LA(U)->22007.60 sets absSign, LN(U)->.50 sets invSign, LNA(U)->.70
    both. Tried longest suffix first (NA before N/A) and only when the
    remainder is a real FP op, so LWF/LFT/SLO/SRT etc. are untouched.
    """
    for suf, a, i in (("NA", 1, 1), ("N", 0, 1), ("A", 1, 0)):
        if op.endswith(suf) and op[:-len(suf)] in FP_CODES:
            return (op[:-len(suf)], a, i)
    # The written-minus forms jb_af1c uses for ADD TO MEMORY (F204B,
    # p.55-58): M- is M+ with the negative sign modifier (printed code
    # 22355.50 A0 vs M+'s .40), M-A is M+ with both (.70; M+A is .60).
    # Same pocket-card rule as "-" being "+" with the N modifier.
    # STORE ROOT's negative form puts its N INSIDE the mnemonic: SRT is
    # the plain store, SRTA takes the absolute modifier (and is reached
    # by the suffix loop above, SRT being a real FP op), but the
    # negative one is spelled "Store Negative RooT".  jb_af1c F218B
    # prints SRT .46, SRTA .66, SNRT .56 and SNRTA .76, so SNRT is SRT
    # with the invert-sign modifier and SNRTA with both.  Third family
    # in this file whose modifier letters are not a trailing suffix,
    # after the written-minus forms below and E+AI/E-I/E-AI.
    if op == "SNRT":
        return ("SRT", 0, 1)
    if op == "SNRTA":
        return ("SRT", 1, 1)
    # "-A", C28-6129 Appendix C p.47 "-A  a-|m| -> a", is the same
    # shape with the bare operation: "+" with both modifiers, as M-A,
    # D-A, E-A and F-A are their "+" forms with both.  No listing
    # prints it yet; the rule is the family's, measured six times above.
    if op == "-A":
        return ("+", 1, 1)
    if op == "M-":
        return ("M+", 0, 1)
    if op == "M-A":
        return ("M+", 1, 1)
    # Likewise ADD TO MAGNITUDE's written-minus forms (F205, pp.66-72):
    # -MG is +MG with N (.52 20 beside +MG's .42), -MGA with both (.72;
    # +MGA is .62).
    if op == "-MG":
        return ("+MG", 0, 1)
    if op == "-MGA":
        return ("+MG", 1, 1)
    # And ADD MAGNITUDE TO MEMORY's (F206B, pp.78-84): M-MG is M+MG with
    # N (.52 A0 beside M+MG's .42), M-MGA with both (.72). M+MGA needs no
    # rule -- the generic "A" suffix above strips to M+MG, which is a real
    # FP op; M-MG/M-MGA cannot, since M-MG is not.
    if op == "M-MG":
        return ("M+MG", 0, 1)
    if op == "M-MGA":
        return ("M+MG", 1, 1)
    # And ADD DOUBLE's (F208B, pp.96-97): D- is D+ with N (022054.54 20
    # beside D+'s .44), D-A with both (.74; D+A is .64). D+A needs no
    # rule -- the generic "A" suffix above strips to D+, which is a real
    # FP op. D-/D-A cannot, since "D-" is not.
    if op == "D-":
        return ("D+", 0, 1)
    if op == "D-A":
        return ("D+", 1, 1)
    # And ADD DOUBLE TO MAGNITUDE's (F209B, pp.102-103), the same shape
    # again: D-MG is D+MG with N, D-MGA with both. D+MGA needs no rule,
    # since the generic "A" suffix strips to D+MG, which is a real op.
    if op == "D-MG":
        return ("D+MG", 0, 1)
    if op == "D-MGA":
        return ("D+MG", 1, 1)
    # And ADD TO FRACTION's (F212-XB, jb_af1c p.123), the same shape a
    # sixth time: F- is F+ with N, F-A with both.  The listing prints
    # F+A%U as "22055.65 20" and F-A%U as "22055.75 20" -- the same
    # address and the same code, differing only in the invSign bit.
    # F+A needs no rule, since the generic "A" suffix above strips to
    # F+, which is a real FP op; "F-" is not, so these do.
    if op == "F-":
        return ("F+", 0, 1)
    if op == "F-A":
        return ("F+", 1, 1)
    # And ADD TO EXPONENT's (F213B, jb_af1c pp.128-129), the seventh
    # and last of the family: E- is E+ with N, E-A with both.  The
    # listing prints E-%U as "22020.55 60" beside E+%U's ".45 60" and
    # E-A%U as ".75 60" beside E+A%U's ".65 60" -- the same address and
    # code, differing in the invSign bit alone.  E+A needs no rule,
    # since the generic "A" suffix strips to E+, a real FP op.
    if op == "E-":
        return ("E+", 0, 1)
    if op == "E-A":
        return ("E+", 1, 1)
    # ADD IMMEDIATE TO EXPONENT (F213-XB, jb_af1c pp.135-136) is the
    # one family whose modifier letters sit INSIDE the mnemonic rather
    # than at the end, because the "I" belongs to the operation:
    # E+I, E+AI, E-I, E-AI.  The trailing-suffix loop above cannot
    # reach them -- "E+AI" ends in I -- so all three need their own
    # rule, unlike E+A/F+A/D+A which the generic "A" strips.  The
    # listing prints them ".47", ".67", ".57" and ".77", the same two
    # modifier bits in the same place as every other FP op.
    if op == "E+AI":
        return ("E+I", 1, 0)
    if op == "E-I":
        return ("E+I", 0, 1)
    if op == "E-AI":
        return ("E+I", 1, 1)
    # SHIFT FRACTION's direction mnemonics (F212, jb_af1c pp.115-121).
    # SHF's direction is bit 11 of the effective address, and Reference
    # Manual p.102 adds "the sign of the shift -- bit 11 of the
    # effective address, or shift amount -- is subject to modification
    # by the sign modifiers". So STRAP spells the direction with the
    # sign modifiers and leaves the ADDRESS carrying the amount alone:
    # SHFL is A (absolute -> sign 0 -> left), SHFR is A+N (absolute
    # then inverted -> right). The listing prints SHFL(U),1 as
    # "200.67 20" and SHFR(U),1 as "200.77 20" -- the SAME address 200
    # (= amount 1 << 7, direction bit CLEAR in both), differing only in
    # bits 19-20. Emitting n*128+64 for SHFR would be wrong twice over:
    # the address would not match the listing, and N would invert a
    # set bit back to a LEFT shift.
    # SHFA/SHFN/SHFNA (F212B's modifier-combination tests) need no rule
    # here -- the generic suffix loop above strips them, since the
    # remainder "SHF" is itself a real FP op.
    if op == "SHFL":
        return ("SHF", 1, 0)
    if op == "SHFR":
        return ("SHF", 1, 1)
    return None


# The signed forms printed as both a VFL and a floating-point spelling
# (case 1 above), in the host's spelling, and "+NMG" (case 2).
NO_DDS_AMBIGUOUS = frozenset({
    "*N", "*+N", "-MG", "/N", "KN", "KRN", "LFTN", "LN", "LWFN", "M-",
    "M-MG", "SRDN", "STN"})
NO_DDS_VFL_ONLY = frozenset({"+MGN"})
NO_DDS_VFL_FORMS = NO_DDS_AMBIGUOUS | NO_DDS_VFL_ONLY


def classify_vfl_or_fp(stmt):
    """_classify_vfl_or_fp, with the combinations no instruction
    word can hold refused by name.  Each assembled, without an error, to
    a word that dropped half of what was written.

    Reference Manual printed p.21, read in the ink 2026-11-15: "In
    variable-field-length instructions, the field P, bits 32-34, is
    available to specify the choice between address modification and
    progressive indexing.  The codes 0 and 4 in the field P indicate
    standard address modification.  The codes 1-3 and 5-7 indicate
    progressive indexing", and code 4 is the immediate mode.  So:
      - a floating-point (half-word) instruction has no field P, and
        "+(V+I)(N)" assembled to exactly the word of "+(N)" (refused by
        secondary_error, below, with every other misplaced secondary);
      - immediate addressing and a progressive secondary share the one
        field, and "LI(V+IC)(BU,8),5" packed 5 as an immediate operand
        under P = 2;
      - a connective under an explicit N or U dds was refused only at
        emit time ("unknown VFL mode"), so the STRAP II host's op table
        accepted it.  (An N or U INHERITED from the operand symbol is a
        different case, witnessed on MCP printed p.267; it is untouched.)
    """
    r = _classify_vfl_or_fp(stmt)
    kind, base_op, invert, immediate, p_progressive, dds_mods, conn = r
    if kind == 'FP' and immediate:
        # "+I(N),100" compiled to exactly the word of "+(N),100": the I
        # suffix is VFL immediate addressing (App. A footnotes 3-4; field
        # P code 4, Reference Manual printed p.21), which a floating-point
        # instruction cannot hold.  E+I is a floating-point op of its own
        # and never reaches here with immediate set.
        raise AssemblerError(
            f"{stmt.op}: immediate addressing on a floating-point "
            f"operation (the I suffix is VFL only)", stmt.lineno)
    if p_progressive is not None and immediate:
        raise AssemblerError(
            f"{stmt.op}: immediate addressing and a progressive-indexing "
            f"secondary op (Reference Manual printed p.21: both are codes "
            f"of the one field P)", stmt.lineno)
    if (kind == 'CONN' and dds_mods and dds_mods[0].strip()
            and dds_mods[0].split(',')[0].strip().upper() in ('N', 'U')):
        raise AssemblerError(
            f"{stmt.op}: a connective with a floating-point data "
            f"description", stmt.lineno)
    return r


def _classify_vfl_or_fp(stmt):
    """Returns ('VFL'|'FP'|'CONN'|None, base_op, invert, immediate,
    p_progressive, dds_mods, conn).

    p_progressive is None for standard address modification, else the
    VflAddr.p value 1-7 (C22-6531 "Progressive Indexing": a VFL/
    Connective op may carry a *second* parenthesized operation --
    V+I/V+IC/V+ICR or V-I/V-IC/V-ICR -- alongside its data description,
    format 8 "OP(OP2)(dds), A24(J), OF7(J')"). dds_mods is stmt.mods
    with that secondary-op group removed, if present, so callers
    always find the real (M,L,BS) dds at dds_mods[0].

    The secondary op's parenthesized group can come BEFORE the dds
    (Reference Manual Figure 7's own worked example: "L(V+I)(BU,7,8)")
    or AFTER it (C22-6578 Problem 2.2 Method 2's "K(BU,7)(V+I)") --
    both are real, both from primary sources, so this scans every mod
    for the secondary-op keyword rather than assuming mods[0]. A
    fixed-position check would have silently mis-encoded the
    dds-first ordering as non-progressive (P=0, no error), exactly the
    wrong-output-no-error failure mode this project has caught and
    fixed elsewhere (see README.md "Gotchas" item 7).

    `conn` is `(suffix_name, conn_value)` from classify_connective when
    kind is 'CONN' (Reference Manual p.75: "The connective operations
    use basically the same full-word instruction format as the
    integer arithmetic operations... Immediate addressing is also
    handled the same way" -- so Connectives share this function's
    progressive-op/dds handling rather than getting a separate one),
    else None.
    """
    op = stmt.op
    invert = 0
    immediate = False
    base_op = VFL_INFIX_IMMEDIATE.get(op.upper(), op)
    # A CONNECTIVE WRITES THE IMMEDIATE "I" INFIX TOO: "CI0001" is
    # C0001 with immediate addressing, not a mnemonic of its own.  The
    # suffix form is what Appendix A footnote 3 words (reached for
    # connectives through footnote 10, quoted below) and what this
    # assembler already handles, so rewrite to it.
    #
    # THREE WITNESSES, TWO DOCUMENTS, AND ONE OF THEM IS NOT A LISTING:
    #   7030 Performance Characteristics Vol.2 (Mar 61), IBM's own
    #   worked example:          "CI0011(BU, 8), (16)A, -8"
    #   the same manual set:     "CTI0010"
    #   MCP printed p.125 line 28: "CI0001(BU,6),(.5,2)110001", which
    #   compiles to 610000.00 80 406000.02 70 -- the printed word.
    # CT as well as C, so this is the connective family and not one
    # spelling; CM is not witnessed and needs none of its own.
    _ci = re.match(r'^(C[MT]?)I([01]{4})$', base_op.upper())
    if _ci:
        base_op = _ci.group(1) + _ci.group(2) + 'I'
    if op == '-':
        base_op, invert = VFL_INT_MINUS_BASE, 1

    dds_mods = []
    p_progressive = None
    for m in stmt.mods:
        key = m.strip().upper()
        if key in PROGRESSIVE_SECONDARY_OP:
            if p_progressive is not None:
                raise AssemblerError(
                    f"{op} has more than one progressive-indexing secondary op", stmt.lineno)
            p_progressive = PROGRESSIVE_SECONDARY_OP[key]
        else:
            dds_mods.append(m)

    # A PROGRESSIVE SECONDARY WITH NO DDS MAKES THE OP VFL.  C22-6729
    # printed p.23, read in the ink 2026-11-15: "If the op is an
    # ambiguous-type op, the presence of a secondary op establishes the
    # op as a variable field type op; the variable field length skeleton
    # bit pattern is set up in the unit now".  Before, "+N(V+I)",
    # "M+N(V+I)" and "M+NMG(V+I)" took the no-dds floating reading and
    # were refused.
    if p_progressive is not None and not dds_mods:
        _sec = [m for m in stmt.mods if m.strip().upper() in PROGRESSIVE_SECONDARY_OP]
        try:
            _v = _classify_vfl_or_fp(type('S', (), {
                'op': stmt.op, 'mods': ['BU'] + _sec, 'lineno': stmt.lineno})())
        except AssemblerError:
            _v = (None,)
        if _v[0] == 'VFL':
            return ('VFL', _v[1], _v[2], _v[3], p_progressive, dds_mods, None)

    conn = classify_connective(base_op)
    if conn is not None:
        return 'CONN', base_op, invert, immediate, p_progressive, dds_mods, conn

    # A CONNECTIVE TAKES THE IMMEDIATE SUFFIX TOO, and the manual says
    # so in as many words.  C22-6531 Appendix A, printed p.58,
    # footnote 10 -- the footnote C, CM and CT carry -- ends "This
    # operation code is also subject to Footnote 3", and footnote 3 is
    # "This operation code may be suffixed by the letter 'I' to invoke
    # immediate addressing."  The suffix strip below only ever tried
    # VFL_INT_CODES, so a suffixed connective raised a KeyError at
    # emit time.
    #
    # WITNESSED by MCP printed p.18 line 34, "LFI(BU,18),8.0".  LF is
    # the connective C0011 (CONNECTIVE_ALIASES, established from MCP
    # printed p.5 line 12).
    #
    # ONE HONEST GAP: the footnote COLUMN beside LF in that appendix's
    # own table (printed p.57, "ALPHABETIC LIST OF OPERATIONS") is
    # BLANK, where C, CM and CT all carry footnote 10.  Read strictly,
    # the table does not say LF takes the suffix.  But the table is
    # incomplete about LF in a second way -- it lists it as a plain
    # type-V operation with no hint that it is a connective at all --
    # so the blank is weak evidence against.
    if base_op.endswith('I'):
        conn = classify_connective(base_op[:-1])
        if conn is not None:
            return ('CONN', base_op[:-1], invert, True,
                    p_progressive, dds_mods, conn)

    # The "I"-immediate suffix (Appendix A footnote 4: a VFL op may be
    # suffixed I/N/NI for Immediate/Negative/Negative-Immediate
    # addressing) is tried whether or not an explicit dds is present --
    # C22-6578 Problem 2.2 Method 2's "LI(BU,7), 127" has both. Applied
    # here, before the has_dds branch below, so both orderings share
    # one check instead of the dds-present path silently skipping it
    # (which previously made "LI(BU,7), 127" fail as an unknown op
    # instead of being recognized as L with immediate addressing).
    # >>> "-I" FALLS BETWEEN TWO RULES. <<<  The written-minus rewrite
    # above fires only on a BARE "-", and the I-immediate strip below
    # needs base_op[:-1] to be in VFL_INT_CODES -- which "-" is not,
    # because it is VFL_INT_MINUS_BASE, "+" with the invert bit (see
    # opcodes.py).  So "+I" worked and "-I" raised KeyError.
    #
    # MCP printed p.130 line 29 is "-I(BU,18),64.0,-24" and compiles to
    # 000100.00 80 422064.30 10.  The same word comes from "+NI", whose
    # N/I suffixes C22-6531 Appendix A footnote 4 licenses and which
    # this file already handles -- that equality is what says "-I" is a
    # SPELLING of it and not a different operation.
    # NOT "VFL_INT_MINUS_BASE + 'I'" -- that base IS "+", so the test
    # would fire on the legitimate "+I" and silently invert its sign.
    # printed p.130 line 27 is "+I(BU,18),1.0,-24" and caught it
    # immediately: .30 against the printed .20, one bit, the invert.
    if base_op == '-I':
        base_op, invert, immediate = VFL_INT_MINUS_BASE, 1, True
    if base_op not in VFL_INT_CODES and base_op.endswith('I') and base_op[:-1] in VFL_INT_CODES:
        base_op, immediate = base_op[:-1], True
    # -MGI and M-MGI: C28-6129 Appendix A prints V -MG and V M-MG with
    # footnote 3, "may be suffixed by the letter 'I' to invoke immediate
    # addressing".  The I comes off here; the written-minus rewrite in
    # the VFL branch below then makes them +MG and M+MG with the invert
    # bit.  Only the two MG forms: M-1 and M- carry no footnote 3.
    if base_op in ('-MGI', 'M-MGI'):
        base_op, immediate = base_op[:-1], True

    has_dds = bool(dds_mods) and dds_mods[0].strip() != ''
    if has_dds:
        mode = dds_mods[0].split(',')[0].strip().upper()
        # >>> AN OPERATION AND A DATA DESCRIPTION THAT DISAGREE: REFUSED,
        # NOT GUESSED. <<<  C28-6129 printed p.7: "Cases can arise from
        # programmer errors in which a data description and an operation
        # are not mutually consistent (when the operation mnemonic
        # specifies a floating point operation and the use mode in the
        # data description is binary unsigned, for example).  In this
        # case the operation overrules."  So SRT(BU) is a floating-point
        # SRT -- but the page does not say what goes in its
        # normalized/unnormalized bit, and two readings are live:
        #   (a) the op's no-dds default (normalized; unnormalized for E,
        #       E+I -- C22-6729 p.140 Box 5), as if no dds were written;
        #   (b) the dds's own d bit (C22-6729 Fig. 25 p.193: d = 0 for
        #       "unnormalized or unsigned", 1 for "normalized or
        #       signed"), which makes BU and DU unnormalized.
        # They differ exactly on BU and DU.  DECODE's message 91, "MODE
        # INCONSISTENT WITH OP" (p.178), is the likely flag, but the
        # guide never says where it is raised.  No printed row is a
        # witness: the two "DL(BU," rows in the listing reading (MCP
        # printed p.188 line 8, p.368 line 32) are "K IO IND L(BU,2)"
        # and "Z CONV C L(BU,64)" in the ink -- a name ending in D.
        # Before this check both directions raised a bare KeyError.
        _fp_only = (base_op not in VFL_INT_CODES and
                    (base_op in FP_CODES or
                     (strip_fp_sign(base_op) is not None and
                      strip_fp_sign(base_op)[0] not in VFL_INT_CODES)))
        _vfl_only = (base_op in VFL_INT_CODES and base_op not in FP_CODES
                     and strip_fp_sign(base_op) is None)
        if mode in MODE_BITS and _fp_only:
            raise AssemblerError(
                f"{op}({mode}...): a floating-point operation with a VFL "
                f"data description; C28-6129 p.7 says the operation "
                f"overrules but not what is compiled -- write (N) or (U)",
                stmt.lineno)
        if mode in ('N', 'U') and _vfl_only:
            raise AssemblerError(
                f"{op}({mode}): a VFL operation with a floating-point "
                f"data description; C28-6129 p.7 says the operation "
                f"overrules but not what is compiled -- write a VFL dds",
                stmt.lineno)
        if mode in ('N', 'U'):
            # An op that is neither falls through to the caller's
            # "unknown mnemonic" (it raised KeyError here before).
            if base_op not in FP_CODES and strip_fp_sign(base_op) is None:
                return None, base_op, invert, immediate, p_progressive, dds_mods, None
            return 'FP', base_op, invert, immediate, p_progressive, dds_mods, None
        if mode in MODE_BITS:
            # THE N AND NI SUFFIXES, C22-6531 Appendix A footnote 4,
            # transcribed in docs/c22_6531_appendix_a.md: "This VFL
            # operation code may have the following suffixes:
            # **I** Immediate, **N** Negative, **NI** Negative
            # Immediate."
            #
            # WITNESSED IN USE by Reference Manual printed p.64,
            # Figure 14 "Sign Modifier Example", which writes
            # "STN (B, 24, 8), 1775.24, 0" and "STN (BU, 16, 8),
            # 1775.48, 0" -- a VFL data description on a VFL
            # operation, so the suffix is settled for VFL and not
            # merely described in the appendix.
            #
            # **AND THIS IS WHY IT LIVES IN THE VFL BRANCH.**
            # docs/NEXT.md recorded the N suffix as unimplementable
            # because "a blanket 'strip a trailing N' rule would
            # capture LN, a real FP operation".  True of a rule at
            # the top of this function -- and the -MG rewrite below
            # was written there first and did exactly that, costing
            # four sections of jb_af1c.  By this point the mode is
            # B/BU/D/DU and the floating-point modes N and U have
            # already returned, so "LN(U,...)" never reaches here and
            # "LN(BU,...)" is a real VFL LOAD with the negative sign
            # modifier, which is what footnote 4 says it is.
            #
            # The `not in VFL_INT_CODES` guard keeps a real mnemonic
            # that happens to end in N from being stripped; none of
            # the twenty-three VFL integer codes does today, and the
            # guard is what keeps that from mattering if one ever
            # does.
            if base_op not in VFL_INT_CODES:
                if base_op.endswith('NI') and base_op[:-2] in VFL_INT_CODES:
                    base_op, invert, immediate = base_op[:-2], 1, True
                elif base_op.endswith('N') and base_op[:-1] in VFL_INT_CODES:
                    base_op, invert = base_op[:-1], 1
            # THE WRITTEN-MINUS VFL FORMS, APPLIED HERE AND NOWHERE
            # ELSE -- after the data description has already said
            # this is a VFL operation.
            #
            # An earlier version of this did the rewrite at the top of
            # the function, beside the bare "-", and that captured the
            # FLOATING-POINT family too: "-MG(U,...)" is a real FP
            # operation whose own handling lives in strip_fp_sign,
            # and rewriting it here reached it first.  The suite said
            # so immediately and precisely -- four sections, all of
            # jb_af1c routine F205, two of them ENCODING checks,
            # which is the assembler telling on itself.  Doing it
            # inside the VFL branch is the whole fix: by this point
            # the mode is B/BU/D/DU and the FP modes N and U have
            # already returned.
            #
            # Reference Manual printed p.61, Figure 12 is the source
            # for the spelling: "-MG(BU, 64, 8), Y, 0", a VFL data
            # description on a VFL operation.  See opcodes.py's
            # VFL_INT_WRITTEN_MINUS.
            if base_op in VFL_INT_WRITTEN_MINUS:
                base_op, invert = VFL_INT_WRITTEN_MINUS[base_op], 1
            if base_op not in VFL_INT_CODES:     # unknown: the caller says so
                return None, base_op, invert, immediate, p_progressive, dds_mods, None
            return 'VFL', base_op, invert, immediate, p_progressive, dds_mods, None
        raise AssemblerError(f"unknown data-description mode {mode!r}", stmt.lineno)

    # >>> A WRITTEN-MINUS VFL FORM NEED NOT CARRY A DATA DESCRIPTION.
    # <<<  The rewrite above lives inside the dds branch on purpose --
    # see its note: by that point the FP modes have returned, so "M-"
    # cannot be mistaken for the floating-point operation that
    # strip_fp_sign owns.  With NO dds there is no mode to separate
    # them, which is why it was not done here.
    #
    # MCP printed p.127 line 22 is bare "M-1,S FILE K($12)", exactly as
    # its line 20 is bare "M+1,S FILE K($12)" -- the row inherits the
    # SYMBOL's own SYN(BU,12), and it compiles to 000007.46 8C
    # 014000.32 B0, the printed word.  So the gap is real and it is
    # narrower than "M-1 is supported".
    #
    # THE AMBIGUITY IS AVOIDED RATHER THAN IGNORED: rewrite only when
    # the base is a VFL operation and NOT also a floating-point one.
    # "M+1" is in VFL_INT_CODES alone, so "M-1" is safe here; "+MG" is
    # in BOTH tables, so "-MG" is left to strip_fp_sign exactly as
    # before and this path does not touch it.
    if base_op in VFL_INT_WRITTEN_MINUS:
        _wm = VFL_INT_WRITTEN_MINUS[base_op]
        if _wm in VFL_INT_CODES and _wm not in FP_CODES:
            base_op, invert = _wm, 1

    # >>> NO DDS ON A SIGNED FORM PRINTED BOTH WAYS: VFL, AS FOR "+". <<<
    # C28-6129 printed p.7 (and the guide, C22-6729 p.140 Box 5, read in
    # the ink 2026-11-15) gives three cases where no dds can be found:
    # "1. The operation symbol can stand for either VFL or floating point
    # operations (+, -, *, /).  The operation is compiled as a VFL
    # operation with the data description (BU, 64, 8).  2. ... VFL
    # operation only ... (BU, 64, 8) ... 3. ... only a floating point
    # operation (-A, or *NA) ... normalized".  The names below are each
    # printed BOTH as a VFL spelling (App. A footnotes 3-5, App. C's VFL
    # section) and as a floating-point one (footnote 7, App. C's FP
    # section) -- tests/check_strap2_mnemonics.py's printed set says so
    # -- so they are case 1; and "+NMG" (host "+MGN") is printed VFL only
    # (N28-1081), case 2.  The host compiled all fourteen as floating
    # point.  No deck writes one bare, so nothing printed is moved.
    if base_op in NO_DDS_VFL_FORMS:
        _sec = [m for m in stmt.mods if m.strip().upper() in PROGRESSIVE_SECONDARY_OP]
        _v = _classify_vfl_or_fp(type('S', (), {
            'op': stmt.op, 'mods': ['BU'] + _sec, 'lineno': stmt.lineno})())
        if _v[0] == 'VFL':
            return ('VFL', _v[1], _v[2], _v[3], p_progressive, dds_mods, None)

    in_vfl, in_fp = base_op in VFL_INT_CODES, base_op in FP_CODES
    if not in_vfl and not in_fp and strip_fp_sign(base_op) is not None:
        return 'FP', base_op, invert, immediate, p_progressive, dds_mods, None
    if in_vfl and not in_fp:
        return 'VFL', base_op, invert, immediate, p_progressive, dds_mods, None
    if in_fp and not in_vfl:
        return 'FP', base_op, invert, immediate, p_progressive, dds_mods, None
    if in_vfl and in_fp:
        # C22-6531 p.9, case 1: ambiguous op with no dds assembles as
        # VFL with data description (BU, 64, 8).
        return 'VFL', base_op, invert, immediate, p_progressive, dds_mods, None
    # Case 2 for the VFL N and NI suffixes (App. A footnotes 4-5): with no
    # dds, CVN, KFN, LNI, *NI and twenty more printed VFL-only spellings
    # had no reading at all, because the suffix strip lives in the dds
    # branch above.  They have no floating-point reading, so the VFL one
    # is the only one: (BU, 64, 8), or (BU, 24, 8) when immediate.
    if not has_dds:
        _sec = [m for m in stmt.mods if m.strip().upper() in PROGRESSIVE_SECONDARY_OP]
        try:
            _v = _classify_vfl_or_fp(type('S', (), {
                'op': stmt.op, 'mods': ['BU'] + _sec, 'lineno': stmt.lineno})())
        except AssemblerError:
            _v = (None,)
        if _v[0] == 'VFL':
            return ('VFL', _v[1], _v[2], _v[3], p_progressive, dds_mods, None)
    return None, base_op, invert, immediate, p_progressive, dds_mods, None


def classify_branch_indicator(op):
    """Try op as B[Z]<indicator>[Z]. Returns (indnum, clear, branchOn) or None."""
    for prefix, branchOn in (('BZ', 0), ('B', 1)):
        if not op.startswith(prefix):
            continue
        rest = op[len(prefix):]
        if not rest:
            continue
        if rest.upper() in INDICATOR_BITS:
            return INDICATOR_BITS[rest.upper()], 0, branchOn
        if rest.endswith('Z') and rest[:-1].upper() in INDICATOR_BITS:
            return INDICATOR_BITS[rest[:-1].upper()], 1, branchOn
    return None


# ---------------------------------------------------------------------
# Pass 1: sizes only (never needs the symbol table -- see module
# docstring's UNITS note for why DD's size doesn't depend on resolving
# any address expression).
# ---------------------------------------------------------------------

HALF, FULL = 32, 64

def dds_length_bits(mods, lineno=None, symtab=None):
    """The dds's field length in bits.

    `symtab` IS NOT OPTIONAL IN PRACTICE ANY MORE, and MCP printed
    p.46 is why: lines 30 and 32 write "(A*)DD(BU,Q KSIZ,Q KSIZ)" --
    the length and the byte size are a SYMBOL -- and line 33 defines
    it, three rows BELOW its first use, as "Q KSIZ  SYN, 6".  Passing
    an empty table here raised "undefined symbol".  See assemble()'s
    constant-SYN pre-pass."""
    if not mods or not mods[0].strip():
        return 64
    mode, length_expr, _ = parse_dds(mods[0], lineno)
    if length_expr is None:
        return 64
    n = eval_expr(length_expr, symtab or {}, 0, lineno=lineno) % 64
    return 64 if n == 0 else n


# Pseudo-operations: a name on one of these is not an instruction's.
_INDEX_WORD_DDS = {'XW': 'BU', 'VF': 'B,25', 'CF': 'BU,18', 'RF': 'BU,18'}
_NOT_INSTRUCTIONS = ('DD', 'DR', 'DRZ', 'VF', 'XW', 'CW', 'CF', 'RF', 'END',
                     'SYN', 'SLC', 'CNOP', 'EXT', 'DDI', 'INDMK')


_FLOAT_DDS = re.compile(r"^\s*\(?\s*[NU]\s*(,|\)|$)")


def inherited_dds(stmt, symtab):
    """The dds a bare VFL statement takes from its operand symbol.

    C22-6531 printed p.31, on SYN: "data properties (dds) associated
    with Y and its bit address or integer classification are
    transferred to A."  A statement that writes no dds of its own
    therefore takes the symbol's.  Returns the dds text, or None when
    the address field is not a single symbol carrying one -- in which
    case the caller keeps the old default and nothing changes.

    MCP printed p.45 lines 20 and 22, "KF,Q CMA" and "KF,Q BLNK",
    print 006600: length 6, byte size 6."""
    if not stmt.fields or not stmt.fields[0].strip():
        return None
    base, _ = split_field_trailing_paren(stmt.fields[0])
    # >>> A NAME MAY CARRY BLANKS, AND THAT USED TO LOSE THE dds
    # SILENTLY. <<<  STRAP ignores blanks inside a symbol (see
    # _BLANKED_SYMBOL and C22-6531 printed p.10), and the rest of this
    # file honours that -- but referenced_symbols() is a pure syntax
    # scan, so "S CTL" came back as the TWO names {'S', 'CTL'}, the
    # len(names) != 1 test fired, and a statement writing no dds of its
    # own quietly compiled with LENGTH 0 instead of the symbol's.
    #
    # MCP printed p.164 prints "CM1111,S CTL(EU)" with no dds.
    # Measured against "SCTL SYN(BU,1),0.60", nothing else varying:
    #
    #   CM1111,SCTL(EU)         ->  001000.36 F0   (the printed word)
    #   CM1111,S CTL(EU)        ->  000000.36 F0   WRONG, and silent
    #   CM1111(BU,1),S CTL(EU)  ->  001000.36 F0
    #
    # The address resolved correctly the whole time -- only the length
    # was lost -- so nothing but a !CHECK on that row could see it.
    stripped = base.strip()
    if system_symbol_dds(stripped):
        return system_symbol_dds(stripped)
    if _BLANKED_SYMBOL.match(stripped):
        closed = stripped.replace(' ', '').upper()
        dds = getattr(symtab, 'sym_dds', {}).get(closed)
        if dds is not None:
            return dds
    # >>> AN EXPRESSION TAKES ITS FINAL SYMBOL'S dds. <<<  C22-6531
    # printed p.11, on "SAM- JOE+ FRED- 72.386+5": "The data description
    # of the final symbol, FRED, applies to the whole combination."
    # MCP printed p.229 prints "CM0000,V SURT.V RDY(V T5)" -- no dds,
    # V RDY SYN(BU,1) -- with length 1 (001000.00 F0), and p.230's
    # "CM0000,V TSB+V OP" the same.
    try:
        toks = tokenize_expr(base, stmt.lineno)
    except AssemblerError:
        return None
    names = [v.upper() for _s, k, v in toks if k in ('sym', 'bitsym', 'wordsym')]
    if not names:
        return None
    return getattr(symtab, 'sym_dds', {}).get(names[-1])


def system_symbol_dds(text):
    """The dds STRAP attaches to an indicator-bit system symbol, or None.

    C28-6129 printed pp.10-11 (PDF pp.14-15): "STRAP assigns a dds to
    every system symbol", and "All the system symbols in classes 1, 2,
    and 3 are bit addresses and are assigned standard data
    descriptions with mode BU, byte size 8 and a field length equal to
    the length of the particular register or bit."  Class 3 is the
    indicator bits, so each is (BU,1,8).  MCP printed p.373 lines 12
    and 26 print "CM1111,Z ASU IN" and "CM1111,Z OP TST" -- p.376's
    "SYN,$PG5" and "SYN,$PG6", no dds written -- with length 1,
    001000.36 F0, as line 23's explicit CM1111(BU,1) prints.

    Only class 3 is implemented: classes 1 (index registers, 64 bits)
    and 2 (the special registers) are the same sentence, but no listing
    row yet depends on them and attaching them could move rows that
    pass today."""
    t = text.strip().upper()
    if t.startswith('$') and t[1:] in INDICATOR_SYMBOLS:   # not $CPU
        return 'BU,1,8'
    return None


def is_half_word_branch(op):
    op = op.upper()
    return (op in UNCOND_BRANCH_CODES or op in CB_CODES
            or classify_branch_indicator(op) is not None)


def enc_sic(addr24, idx):
    """SIC's own half-word (Reference Manual p.41 format): bits 0-23
    storage address (bit address), 24-27 literal 1000, 28-31 index."""
    return ((addr24 & 0xFFFFFF) << 8) | (0b1000 << 4) | (idx & 0xF)


# STRAP-II LISTING AND PUNCH CONTROL -- parsed and discarded.
#
# These control the PRINTOUT and the punched-card output, not the
# object program: they emit no storage, define no symbol and move no
# location counter, so ignoring them cannot change a single assembled
# bit.  MCP's listing opens with six of them before its first
# instruction (printed p.2 lines 3-9: PUNFUL, PUNORG, PUNID, RESEQ,
# PRNS) and its pages would not parse at all without them.
#
# >>> `TAIL` IS IN THIS SET, AND THE PARAGRAPH THAT SAID IT COULD
# NOT BE WAS RESTING ON A SUMMARY. <<<
#
# It used to read: "WHAT IS DELIBERATELY NOT IN THIS SET: `TAIL`.
# MCP uses `TAIL,(2)G` and that one is NOT inert --
# docs/mcp_tape_manufacture.md 4 records it as 'multi-level scoping,
# this needs real symbol-table scoping'.  Discarding it would
# silently change which definition a symbol resolves to."
#
# C28-6129 printed p.37 (PDF 41) says otherwise, and
# docs/NEXT.md 5x read it on 2026-10-17:
#
#   "The pseudo operation TAIL appends the symbol that appears in
#    its address field AS A TAIL TO EVERY SYMBOL in the statements
#    that follow the tail statement until another tail statement, or
#    an untail statement, is given."
#
# IT IS NAME MANGLING FOR CROSS-PROGRAM LINK SAFETY, NOT SCOPING.
# Definitions and references are mangled alike, so for an assembly
# of ONE program the object code is bit-identical with or without
# it.  The manual says so in the same breath -- the feature exists
# because "two programs, written by different people at different
# locations, are assembled together".
#
# THE CONDITION UNDER WHICH DISCARDING IT WOULD BE WRONG, stated so
# the next person does not have to re-derive it: a reference inside
# a tailed block to a symbol defined OUTSIDE it, or the reverse.
# Either would be mangled on one side only.  THAT CASE OCCURS AND
# MCP HANDLES IT BY HAND: printed p.43 line 6 is "$B,Q GO$A", a
# reference from before the "TAIL,A" on line 9 to Q GO defined after
# it, written with the tail spelled out -- p.37: "the last two
# characters of the basic symbol are used for a special character
# that indicates tailing is being used and a character to represent
# the tail symbol."  With no mangling at all the two sides match for
# the same reason they would have matched mangled, and printed
# p.43's forty-three rows check it.
#
# WHEN THIS STOPS BEING TRUE: the moment this assembler assembles
# two programs together, TAIL has to become real suffix mangling --
# append the active tails to the name field and to every symbol
# token in operand expressions.  It is not a prerequisite for
# transcribing MCP, which is assembled alone.
#
# TWO INSTANCES SO FAR: printed p.2 line 10's "TAIL,(2)G", which
# covers the whole bootstrap, and printed p.43 line 9's "TAIL,A".
#
# `UNTAIL` IS HERE FOR THE SAME REASON, and it is what makes those
# two instances NEST rather than replace each other.  C28-6129
# printed p.37 gives the level syntax -- "TAIL, (n)DOG ... where n
# refers to the level of tailing to which the given tail symbol is
# to be assigned.  If the level is not specified, the first level is
# assumed" -- and printed p.38:
#
#   "An untail statement will untail all levels up to and including
#    the level specified in the address field."
#
# So MCP's "TAIL,(2)G" is a LEVEL-2 tail over the whole program and
# "TAIL,A" is a level-1 tail over printed pp.43-44, closed by
# printed p.44 line 35's "UNTAIL,(1)" -- which leaves G standing.
# Discarding the pair is bit-identical for the same reason
# discarding either one is: every symbol in the block carries the
# same set of tails, definitions and references alike.
# C28-6129 printed p.14's table of CW's eight secondary pseudo
# operations, transcribed verbatim.  Columns are Chain Bit, Multiple
# Bit, Skip Flag -- the order the same page gives for control-word
# bits 25-27.
CW_SECONDARY = {
    'CR':    (0, 0, 0),   # "Count Within Record"
    'CCR':   (1, 0, 0),   # "Chain Counts Within Record"
    'CD':    (0, 1, 0),   # "Count Disregarding Record"
    'CDSC':  (1, 1, 0),   # "Count Disregarding Record, Skip and Chain"
    'SCR':   (0, 0, 1),   # "Skip, Count Within Record"
    'SCCR':  (1, 0, 1),   # "Skip, Chain Counts Within Record"
    'SCD':   (0, 1, 1),   # "Skip, Count, Disregarding Record"
    'SCDSC': (1, 1, 1),   # "Skip, Count, Disregarding Record, Skip and Chain"
}

LISTING_CONTROL = frozenset([
    'PUNFUL',   # punch the full deck
    'PUNORG',   # punch origin
    'PUNID',    # punch identification in the card ID columns
    # C28-6129 printed p.36 (PDF p.40), "Output Listing Pseudo
    # Operations": PRNS "Print Single Spaced", PRND "Print Double
    # Spaced" (printed pp.275 and 285 line 2), NOPRNT, SPNUS "Suppress
    # Printing of Unused Symbols"; printed p.39 (PDF p.43) SEM and REM,
    # "Suppress" and "Resume Error Messages".  None produces storage.
    'PRNS',     # print single spaced
    'PRND',     # print double spaced
    'NOPRNT',   # stop printing the listing
    'SPNUS',    # suppress printing of unused symbols
    'PRNID',    # print identification
    'RESEQ',    # resequence the card numbers (no citation found yet)
    'SEM',      # suppress error messages
    'REM',      # resume error messages
    # NOT listing controls -- see the long note above for why they
    # are nevertheless discarded, and for the one condition that
    # would make that wrong.
    'TAIL',
    'UNTAIL',
])


# ---------------------------------------------------------------------
# EXT -- "Extract"
# ---------------------------------------------------------------------
# C22-6531 printed p.35 and C28-6129 printed p.19 ("2. ext--Extract"),
# which agree:
#
#   "First, Statement is compiled as is any legal machine instruction.
#    Then the field beginning at I and ending at J is extracted and
#    compiled in the position in the code where the EXT occurs."
#
# So the FOLLOWING statement deposits nothing of its own; the EXT
# deposits J-I+1 bits taken out of it.  Bit 0 is the first bit of that
# statement, "according to 7030 custom".
#
# C28-6129 lists four permissible parameter spellings -- any two of the
# three suffice and the third is derived:
#
#   (I, J, COUNT)   (I, J)   (I, , COUNT)   (, J, COUNT)
#
# "If EXT is used to specify the extraction of anything beyond the
# range of the single statement that follows it up to 64 zeros will be
# added", which is why the target is compiled into a zeroed 64-bit
# scratch word and simply read back.
#
# IBM's own worked example is the test: "EXT(18, 47) +(B, 18, 7),
# 73.16 ... The dds (BU, 30, 8) is formed.  The location counter is
# advanced 30 bits."  MCP printed p.149 lines 7-8 are the corpus use,
# "EXT(0,18)" over "B,AEDUMP", which extracts the 19-bit half-word
# address of AEDUMP (217463.40 -> 0o437147, the printed field).
#
# NOT IMPLEMENTED: the dds "(BU, J-I+1, 8)" that IBM attaches to a name
# written on the EXT.  This assembler's symbols carry a VALUE and no
# data description at all (see SymTab), so there is nowhere to put it;
# the location and the bits are both right without it.
def _ext_params(stmt, symtab=None):
    """(i, j, count) for an EXT, from either printed spelling."""
    if stmt.mods:
        raw = ','.join(stmt.mods)
    elif stmt.fields:
        raw = ','.join(stmt.fields).strip()
        if raw.startswith('(') and raw.endswith(')'):
            raw = raw[1:-1]
    else:
        raise AssemblerError("EXT has no (I,J) parameters", stmt.lineno)
    raw = raw.strip()
    if raw.startswith('(') and raw.endswith(')'):
        raw = raw[1:-1]
    parts = [t.strip() for t in raw.split(',')]
    if len(parts) == 2:
        parts.append('')
    if len(parts) != 3:
        raise AssemblerError(
            f"EXT takes two or three parameters, got {raw!r} "
            f"(C28-6129 printed p.19)", stmt.lineno)
    def val(t):
        if t == '':
            return None
        return eval_expr(t, symtab, stmt.addr, lineno=stmt.lineno)
    i, j, count = (val(t) for t in parts)
    given = sum(v is not None for v in (i, j, count))
    if given < 2:
        raise AssemblerError(
            "EXT needs any TWO of I, J and COUNT "
            "(C28-6129 printed p.19)", stmt.lineno)
    if count is None:
        count = j - i + 1
    elif i is None:
        i = j - count + 1
    elif j is None:
        j = i + count - 1
    if count <= 0 or i < 0:
        raise AssemblerError(
            f"EXT extracts {count} bits starting at bit {i}", stmt.lineno)
    return i, j, count


def statement_size(stmt, symtab=None):
    """Returns (alignment_bits, size_bits). alignment 0 = no rounding."""
    if getattr(stmt, 'ext_suppressed', False):
        # The statement AFTER an EXT is compiled only to be extracted
        # FROM; the EXT deposits the subfield where the EXT stands, so
        # this statement contributes nothing to the location counter.
        # Checked first because C28-6129 lets the target be a pseudo
        # operation, whose sizing is dispatched further down.
        return 0, 0
    op = stmt.op.upper()
    _se = secondary_error(op, stmt.mods)
    if _se is not None:
        raise AssemblerError(f"{stmt.op}: {_se}", stmt.lineno)
    if op == '':
    # >>> A NULL OPERATION FIELD.  C22-6531 printed p.7, under the
    # twelve symbolic instruction formats:
    #
    #   "The comma is the major separator for the symbolic instruction
    #    types. ... the instruction is compiled as if the missing
    #    fields contained zeros ... Such fields ... are called NULL
    #    FIELDS.  A null field is always compiled as a zero ... A
    #    MAJOR FIELD MAY BE NULL, even though other non-null fields
    #    follow it.  Such is the case if nothing but the comma
    #    denoting the field termination is written."
    #
    # So ",A(I)" is a legal statement whose OPERATION is null, and MCP
    # printed p.25 lines 42-43 write two of them as parameter words
    # for the UNCODE routine:
    #
    #   001436.40  000000.00 87   ,0.0($7)   -GET CARD AT
    #   001437.00  000002.00 87   ,2.0($7)   -PUT TABLE AT
    #
    # WHAT IT EMITS IS THE ADDRESS-AND-INDEX HALF WORD THAT EVERY
    # FULL-WORD FORMAT BEGINS WITH, and that is printed rather than
    # inferred: Reference Manual printed p.163, "Instruction Formats",
    # draws INTEGER, CONNECTIVE, INPUT-OUTPUT, TRANSMIT, SIC BRANCH
    # and BRANCH ON BIT with an identical first half --
    #
    #        ADDRESS (0-23) | 1000 (24-27) | I (28-31)
    #
    # -- six diagrams, one shared shape.  The "1000" is a literal of
    # the full-word forms, NOT a VFL marker and not the operation's
    # own bits; none of the half-word formats on that page has it,
    # because they pack their operation into bits 18/19-31 instead.
    #
    # So a null operation lays down exactly the half the programmer
    # wrote -- an address with an index -- and leaves everything after
    # bit 31 unwritten.  Both printed rows reproduce exactly.
    #
    # AND IT ALIGNS TO A HALF WORD, like every other instruction.  It
    # returned alignment 0 until 2026-10-23, which was invisible while
    # VF claimed a whole half word: MCP printed p.25 lines 41-42 are a
    # "VF,4.0" and a ",0.0($7)" on consecutive rows, and with VF
    # corrected to twenty-five bits the half word would have started
    # at bit 25 and overlapped the VF.  The assembler caught it --
    # "two statements deposited overlapping bits" -- rather than
    # quietly producing a wrong word.
        return HALF, HALF
    if op == 'DD':
        if stmt.entry is not None and entry_radix(stmt) is None:
            # A CONVERTED DD.  Its size is the character count times
            # the BYTE SIZE, and the declared field length plays no
            # part -- MCP's printed p.9 writes DD(BU,64,8) for an
            # eight-character datum (64 bits) and for a twenty-one
            # character one (168 bits) in consecutive rows, so 64
            # cannot be bounding either.  The end-of-statement
            # character is already stripped by parse_statement_text
            # and "is not compiled" (C28-6129 printed p.16).
            return 0, len(stmt.fields[0]) * entry_byte_size(stmt, symtab)
        # >>> A FLOATING DD ALIGNS TO A FULL WORD. <<<  C28-6129
        # printed p.28 (PDF p.32): "STRAP does the necessary
        # bookkeeping to insure that floating point data entries are
        # always compiled at addressable full words; the location
        # counter is rounded up to the nearest full word, if
        # necessary, in order to accomplish this."  MCP printed p.359
        # line 33 (AFL10 DD(N), at 236202.00 after a NOP at .40) does
        # not need it, but a floating word anywhere else would.  (This
        # is also the sentence the DRZ(N) rule below was fitted
        # without; DR is not changed here.)
        _fmode = parse_dds(stmt.mods[0], stmt.lineno)[0] \
            if stmt.mods and stmt.mods[0].strip() else None
        return (64 if _fmode in ('N', 'U') else 0), \
            dds_length_bits(stmt.mods, stmt.lineno, symtab) * max(1, len(stmt.fields))
    if op in ('DR', 'DRZ'):
        # DATA RESERVATION.  "DR(dds),(n)" sets aside n items of the
        # dds's field length and initialises none of them -- C28-6129
        # Appendix B's roster, and MCP printed p.8 line 36's
        # "X LR  DR(BU,64),(3)", whose three 64-bit words put X ERR CW
        # at 000253.00 exactly three words after X LR's 000250.00.
        # The listing prints 000003.00 in the BINARY OUTPUT column for
        # that row, which is the reservation's SIZE and not its
        # contents; there are no contents.
        #
        # DRZ IS THE SAME RESERVATION, ZEROED.  C22-6531 and C28-6129
        # both carry the pair; docs/mcp_tape_manufacture.md records
        # them as "Data Reservation, with and without zeroing".  MCP
        # printed p.24 line 52 is "X VSTOR DRZ(BU),100 - TEMPORARY
        # STORAGE", whose BINARY OUTPUT column prints 000144.00 --
        # 0o144 is a hundred, so the reservation is a hundred WORDS
        # and the printed value is its SIZE, exactly as DR's is.  Note
        # the count is written BARE there and parenthesised on p.21;
        # dr_count has always taken either.
        # >>> A RESERVATION WHOSE MODE IS "N" ALIGNS TO A WORD. <<<
        #
        # printed p.87 line 11 is "T CAT DRZ(N),2" and the page puts it
        # at 004771.00.  The four VFs above it (lines 6-9) are 25 bits
        # each, so the counter arrives at 004770.71; with alignment 0
        # the reservation lands there and every symbol after it is a
        # bit low.  parse_dds("N") is ('N', None, None) and
        # dds_length_bits gives 64, so an N datum IS a word.
        #
        # THIS RULE IS FITTED TO THAT PAGE, NOT READ FROM C22-6531, and
        # two broader versions were REFUTED before it:
        #
        #   "DR/DRZ always rounds to a half word" breaks LBLZOR --
        #   printed p.54 SYNs it at bit 90227 and printed p.48 places
        #   it at 90280.
        #
        #   "any mode-only dds aligns" moves X VSTOR, which printed
        #   p.24 line 52 ("DRZ(BU),100") puts at 001243.50 -- bit 40,
        #   neither word nor half-word aligned.
        #
        # Restricted to mode N, NO existing symbol moves (checked by
        # diffing the whole merged image's symbol table) and printed
        # p.87 verifies 6 of 6.  What would settle it properly is
        # C22-6531's own sentence, the way the VF rounding rule below
        # was settled, or a second page using DRZ(N).
        #
        # >>> SETTLED 2026-11-06 BY C28-6129 printed pp.17-18 (PDF
        # pp.21-22), the DR entry: "When either one of the floating
        # point use modes is given in the data description, the
        # floating point data block being reserved is forced to begin
        # at a full word address", and "If no dds is given, the symbol
        # appearing in the name field is assigned the normalized
        # floating point use mode by STRAP."  So N and U align, and a
        # DR/DRZ with no dds IS a DR(N): MCP printed p.363 line 33
        # "J FLD B DRZ,(12)" prints a twelve-word reservation at
        # 234560.00, rounded up from 234557.40.  (Without a dds this
        # used to crash on stmt.mods[0].)
        if not stmt.mods or not stmt.mods[0].strip():
            stmt.mods = ['N'] + list(stmt.mods[1:])
        _mode, _len, _ = parse_dds(stmt.mods[0], stmt.lineno)
        return (64 if _mode in ('N', 'U') else 0), \
            dds_length_bits(stmt.mods, stmt.lineno, symtab) * dr_count(stmt, symtab)
    if op == 'VF':
        # >>> VF IS TWENTY-FIVE BITS, NOT A WHOLE HALF WORD, and the
        # size only ever showed as a half because everything that can
        # follow one rounds up anyway.  C22-6531 printed p.18:
        #
        #   3. VF  "VALUE FIELD"   VF, VALUE
        #   "The location counter is rounded to the next half word.
        #    The contents of VALUE are compiled as a 24-bit plus sign
        #    quantity in positions 0-24 of the next half word.  THE
        #    LOCATION COUNTER STANDS AT BIT 25 at the end of the
        #    operation."
        #
        # and printed p.19's table gives VF the data description
        # (B,25) -- signed, twenty-five bits.
        #
        # >>> BUT THE SIZE HERE IS A HALF WORD, AND THE LISTING IS WHY.
        # printed p.8 line 31 is "X E DD K  SYN,$-X ERR DD", measuring
        # a table built entirely of VFs, and it prints 000047.00 --
        # THIRTY-NINE WORDS EXACTLY, on a half-word boundary.  Were
        # the counter left at bit 25 after the last VF, "$" would be
        # 000046.71 and the XW on line 32 that uses "X E DD K+1.0" as
        # its COUNT would print 000047 where the listing prints
        # 000050.  Returning 25 here breaks that page.
        #
        # So "the location counter stands at bit 25" describes where
        # the counter sits FOR A FOLLOWING FIELD, and is not what "$"
        # reports: a SYN sees the rounded location.
        #
        # >>> THAT GUESS WAS RIGHT AND MCP PRINTED p.46 IS THE PAGE
        # THAT PROVED IT, 2026-10-23.  The note above used to end
        # "Nothing in the corpus distinguishes the two any other way"
        # and "Returning 25 here breaks that page", and the size was
        # HALF.  p.46 line 29 is "Q SKIP  VF,.16" at 002556.00 and
        # line 30, the very next row, is "Q CMA (A*)DD(...)" at
        # 002556.31 -- BIT 25.  A following field starts at 25, not
        # at the next half word, and the size is 25.
        #
        # printed p.8 still gets its answer, because the OTHER half of
        # the guess is now implemented too: `$` is the location
        # counter ROUNDED UP TO THE NEXT HALF WORD (see
        # eval_system_symbol).  One rule, both pages.
        #
        # THE ALIGNMENT STAYS HALF AND THAT IS THE WHOLE TRICK: p.18
        # says the counter "is rounded to the next half word" BEFORE
        # the value is compiled, so a VF after a VF still lands a
        # half word on, and a run of them still measures in half
        # words.  It is only a following pseudo-operation that does
        # NOT round -- a DD -- that sees bit 25.  Returning (0, 25)
        # instead broke seventeen verifiers; returning (HALF, HALF)
        # broke printed p.46.  (HALF, 25) is both pages at once.
        return HALF, 25
    if op in ('CF', 'RF'):
        # C22-6531 printed p.19:
        #
        #   4. CF  "COUNT FIELD"   CF, COUNT
        #   "The location counter is rounded to the next HALF word.
        #    The contents of the count field are compiled as an
        #    18-BIT INTEGER IN POSITIONS 0-17.  The location counter
        #    stands at BIT 18 at the end of the operation."
        #   5. RF  "REFILL FIELD"  RF, REFILL
        #   "This pseudo-operation is the same as CF, except Refill is
        #    substituted for Count."
        #
        # and the same page's table gives CF and RF the data
        # description (BU,18) -- unsigned, eighteen bits.
        #
        # MCP printed p.26 is what needed them: lines 16 and 30 are
        # "CF,1.0" and "CF,1", both printing 000001 -- six octal
        # digits, eighteen bits, no sign and no hex byte, which is
        # exactly how the listing prints an 18-bit field.
        #
        # THE SIZE IS A HALF WORD FOR THE SAME REASON VF's IS -- see
        # the note there.  p.26 cannot tell the two apart (its CF sits
        # on a half-word boundary either way), and the only page that
        # can, printed p.8, says the counter a SYN reads is rounded.
        # The DEPOSIT is still eighteen bits.
        return HALF, HALF
    if op == 'XW':
        return FULL, FULL
    if op == 'INDMK':
        # C28-6129 printed p.19, "INDMK - Create one word of binary
        # output", read first-hand: "This pseudo-operation provides a
        # convenient way of producing ONE FULL WORD of binary output
        # BEGINNING AT A FULL WORD ADDRESS, with a bit pattern as
        # specified in the address field, bits 0-63."  So: align to a
        # word, occupy a word.  C22-6729 printed p.14 groups it with
        # XW, CF, RF, VF, CW and CNOP as "any code that produces a
        # single piece of binary output of predetermined length".
        return FULL, FULL
    if op == 'CW':
        return FULL, FULL  # C28-6129 printed p.14: "The location
                            # counter is first rounded up to a full
                            # word address unless it is already at a
                            # full word address.
    if op == 'END':
        return 0, 0
    if op == 'SYN':
        return 0, 0  # defines a symbol by value, occupies no storage (C22-6531 p.31)
    if op == 'SLC':
        return 0, 0  # moves the location counter, occupies no storage (C22-6531 p.32)
    if op in LISTING_CONTROL:
        return 0, 0  # see LISTING_CONTROL -- no storage, no alignment
    if op == 'CNOP':
        return FULL, 0  # align to a full word; the gap filler emits the NOP
    if op == 'EXT':
        # The extracted subfield is compiled WHERE THE EXT OCCURS, so
        # the EXT itself is what advances the counter -- by COUNT bits,
        # with no alignment (C22-6531 printed p.35's worked example
        # advances it 30 bits, which is not a half word).
        return 0, _ext_params(stmt, symtab)[2]
    # DDI ALONE.  This tuple used to read ('CF', 'RF', 'DDI', 'CW'),
    # which was misleading: all three of those are implemented and are
    # dispatched ABOVE, so they never reached here and a reader of this
    # line would have concluded they were unsupported.  Measured before
    # narrowing it -- CF,X / RF,X / CW,0 all assemble; only DDI refuses.
    if op == 'DDI':
        raise AssemblerError(
            f"pseudo-operation {op} not implemented by this assembler yet "
            f"(see strap_asm.py module docstring / C22-6531)", stmt.lineno)
    # Instruction.
    if op == 'NOP' and not stmt.fields:
        return HALF, HALF  # bare "NOP", see emit_statement
    if op == 'SIC':
        return HALF, HALF  # its embedded branch is the following statement
    if op in UNCOND_BRANCH_CODES or op in MISC_CODES:
        return HALF, HALF
    if op in DIR_INDEX_CODES:
        return HALF, HALF
    if op in IMM_INDEX_CODES:
        return HALF, HALF
    if op in CB_CODES:
        return HALF, HALF
    if classify_branch_indicator(op) is not None:
        return HALF, HALF
    # Full-word INSTRUCTIONS (Branch on Bit, I/O, VFL, Connective) are
    # 64 bits wide but only HALF-word aligned: the instruction counter
    # is half-word granular, and "the full word taken from storage will
    # start at bit 32 of the addressed location and continue to bit 31
    # of the next higher location" (Reference Manual p.39). Real STRAP
    # output confirms it -- the floating-point diagnostic jb_af1c packs
    # a full-word Connective (CT0110...) at octal 011652.40, half-word 1,
    # directly after a half-word FP compare with no gap. So alignment is
    # HALF (they sit wherever the location counter is), size is FULL,
    # and emit_statement deposits them with the bit-precise 64-bit
    # deposit (crossing the word boundary when at an odd half-word),
    # NOT deposit_full, which is reserved for word-aligned DATA (XW).
    if op in BB_CODES:
        return HALF, FULL  # Branch on Bit, full-word instruction (p.41)
    if op in TRANSMIT_CODES:
        # TRANSMIT/SWAP, full-word instruction that may sit at an ODD
        # half-word -- jb_ax5b p.45 places two of them at 021377.40 and
        # 021400.40, each straddling a word boundary (Ref. Manual p.39).
        return HALF, FULL
    if op in IO_BASE_OPS or op in IO_OP or op in IO_FUNCTION_OPS:
        return HALF, FULL
    kind, *_ = classify_vfl_or_fp(stmt)
    if kind == 'VFL' or kind == 'CONN':  # both are full-word (p.75 "Format")
        return HALF, FULL
    if kind == 'FP':
        return HALF, HALF
    raise AssemblerError(
        f"unknown mnemonic {stmt.op!r} (not a supported instruction or "
        f"pseudo-op -- see strap_asm.py module docstring)", stmt.lineno)


# ---------------------------------------------------------------------
# Image: a sparse map word_addr -> 64-bit value, with a bit-precise
# deposit primitive for DD (VFL fields are bit-addressable in the
# 7030's own architecture; this Python-side image builder isn't bound
# by the Bluespec model's one-write-per-rule limitation, so DD may
# freely cross a word boundary -- see stretch/strap/README.md).
# ---------------------------------------------------------------------

class Image:
    def __init__(self):
        self.reservations = []      # (bit location, bit width) from DR
        # STRAP's non-fatal diagnostics, (source line, number, message)
        # with the numbers and wording of N28-1081 (bound in C28-6129,
        # PDF pp.71-73).  Only those MCP's own error list, printed
        # p.444, witnesses are produced; see _strip_index.
        self.diagnostics = []
        # >>> AND WHAT A FORWARD SLC JUMPED OVER. <<<  Recorded in the
        # same shape and for the same reason as a DR's range: it is the
        # SECOND legitimate hole in an image.  A DR says "reserve this
        # storage"; a forward SLC says "the counter moves on, and what
        # lies between is not this deck's".  Both leave the words as
        # the loader found them, and a caller walking an image word by
        # word cannot otherwise tell either one from a transcription
        # that LOST a word.
        #
        # MCP printed p.112 is the case that needed it: five printed
        # SLC cards (SIPT+4.0, +9.0, +18.0, +20.0, +22.0, the line-11
        # comment naming them "PARALLEL IO INTERRUPT SLOTS") skip
        # exactly thirteen words -- 215104-6, 215110-13, 215121-4,
        # 215126, 215130 -- and no deck in the corpus emits at any of
        # them.  Without this they are indistinguishable from thirteen
        # lost words.
        self.skips = []             # (bit location, bit width) from SLC
        self.words = {}
        self._written = {}  # word_addr -> bitmask of bits already deposited,
                             # to catch a size-computation/alignment bug
                             # silently corrupting a word via OR instead of
                             # raising -- the same protection fieldCrosses
                             # gives on the hardware side (see StretchVFL.bsv).
        self._fill = {}     # word_addr -> bitmask of bits that are a DRZ's
                             # ZERO FILL rather than written content.  A
                             # later deposit may overwrite these; see
                             # reserve_zero().

    def deposit(self, loc_bits, width_bits, value):
        value &= (1 << width_bits) - 1
        remaining, pos = width_bits, loc_bits
        while remaining > 0:
            word_addr, bit_in_word = divmod(pos, 64)
            take = min(64 - bit_in_word, remaining)
            chunk = (value >> (remaining - take)) & ((1 << take) - 1)
            shift = 64 - bit_in_word - take
            field_mask = ((1 << take) - 1) << shift
            prior = self._written.get(word_addr, 0)
            # Bits that are only a DRZ's zero FILL are not content:
            # writing over them is what printed p.116 line 28 does.
            fill = self._fill.get(word_addr, 0) & field_mask
            if fill:
                self._fill[word_addr] &= ~fill
                self.words[word_addr] = self.words.get(word_addr, 0) & ~fill
            if prior & field_mask:
                raise AssemblerError(
                    f"internal: two statements deposited overlapping bits "
                    f"in word {word_addr} (bit {pos}, {take} bits) -- likely "
                    f"a size-computation or alignment bug", None)
            self._written[word_addr] = prior | field_mask
            self.words[word_addr] = self.words.get(word_addr, 0) | (chunk << shift)
            remaining -= take
            pos += take

    def reserve_zero(self, loc_bits, width_bits):
        """A DRZ's zero fill: present in the image, but NOT content.

        >>> WHY THIS IS NOT JUST deposit(0). <<<  MCP printed p.116
        reserves 29 words with "S LR MCP DRZ(BU,64),29" on line 26,
        then line 27 is "SLC,SLRMCP+9.0" -- back INSIDE that region --
        and line 28 punches an indicator mask there.  IBM's assembler
        accepted it; the page prints the result.  deposit() refused it
        as an overlap, which is right for two statements fighting over
        a word and wrong for a statement landing in a reservation.

        C22-6531 printed p.35 draws the distinction: DRZ "is exactly
        the same fashion as DR with one exception: the fields reserved
        are all set to zero", and printed p.44 adds that "DRZ yields
        THE SAME SIZE OF BINARY DECK AS DR".  A DR punches no data for
        its reservation, so neither does a DRZ -- the zeros are a
        default, not content, and content written over them wins.

        The protection is kept in the direction that matters: a DRZ
        over ALREADY-WRITTEN bits is still an error, because that is a
        reservation swallowing real data.
        """
        remaining, pos = width_bits, loc_bits
        while remaining > 0:
            word_addr, bit_in_word = divmod(pos, 64)
            take = min(64 - bit_in_word, remaining)
            shift = 64 - bit_in_word - take
            field_mask = ((1 << take) - 1) << shift
            if self._written.get(word_addr, 0) & field_mask:
                raise AssemblerError(
                    f"a DRZ reservation covers bits already written in word "
                    f"{word_addr} (bit {pos}, {take} bits) -- the reservation "
                    f"would zero real data", None)
            self._fill[word_addr] = self._fill.get(word_addr, 0) | field_mask
            self.words.setdefault(word_addr, 0)
            remaining -= take
            pos += take

    def or_into(self, loc_bits, width_bits, value):
        """OR a field into bits that have already been deposited.

        This is the one place that is allowed past deposit()'s overlap
        check, and the manual is explicit about why: C28-6129 printed
        p.25 says a parenthetical integer entry is "inserted into the
        leftmost n+1 bits of the addressed instruction or data entry
        field by means of a LOGICAL OR type operation.  Logical OR is
        used so that the parenthetical entry may be combined with the
        existing contents of the particular field addressed or with
        other parenthetical entries."  Overlapping an already-written
        field is the POINT here, not the bug deposit() refuses.
        """
        value &= (1 << width_bits) - 1
        remaining, pos = width_bits, loc_bits
        while remaining > 0:
            word_addr, bit_in_word = divmod(pos, 64)
            take = min(64 - bit_in_word, remaining)
            chunk = (value >> (remaining - take)) & ((1 << take) - 1)
            shift = 64 - bit_in_word - take
            self._written[word_addr] = (self._written.get(word_addr, 0)
                                        | (((1 << take) - 1) << shift))
            self.words[word_addr] = self.words.get(word_addr, 0) | (chunk << shift)
            remaining -= take
            pos += take

    def reserve(self, loc_bits, width_bits):
        """Record a DR's range.  Nothing is written; see
        AssembledProgram.reservations."""
        if width_bits:
            self.reservations.append((loc_bits, width_bits))

    def deposit_half(self, hword_addr, value):
        self.deposit(hword_addr * 32, 32, value)

    def deposit_full(self, loc_bits, value):
        assert loc_bits % 64 == 0
        self.deposit(loc_bits, 64, value)

    def deposit_word_instr(self, loc_bits, value):
        # A full-word INSTRUCTION (Branch on Bit, I/O, VFL, Connective):
        # 64 bits that are only HALF-word aligned and so may straddle a
        # word boundary -- bits 32-63 of word N, then bits 0-31 of word
        # N+1 (Reference Manual p.39). Unlike deposit_full (word-aligned
        # DATA), the location need only be half-word aligned; the
        # bit-precise deposit() handles the crossing and the overlap
        # check.
        assert loc_bits % 32 == 0
        self.deposit(loc_bits, 64, value)


# ---------------------------------------------------------------------
# Top-level assembler.
# ---------------------------------------------------------------------

# Word addresses 0-31 are the Special Storage Assignment range (word 0
# = permanently-protected Zero, always reads 0 and discards writes;
# 1-15 = CPU registers including the accumulator at 8/9; 16-31 = index
# registers X0-X15 -- see StretchTypes.bsv / StretchStorage.bsv). A
# STRAP program's code and data must not be assembled into that range
# unless it specifically means to address one of those registers by
# its special meaning: placing ordinary code/data at word 0, for
# example, silently reads back as 0 no matter what was "stored" there
# (this is exactly how a real 7030 installation would leave word 0
# alone too). Ordinary storage starts at word 32.
DEFAULT_ORIGIN_BITS = 32 * 64


# AN INDEX ON AN INDEX WORD'S VALUE OR A CONTROL WORD'S ADDRESS IS
# IGNORED, AND SAID SO.  N28-1081 (C28-6129 PDF p.73) diagnostic 115,
# "INDEX NOT ALLOWED".  MCP's error list, printed p.444, prints it for
# exactly two cards, printed p.156 line 28 "E LAB CW XW,S SCR PM($12),
# 1,$" and printed p.195 line 44 "CW,SSCRPM($12),1.0", and both print
# their word as the card without the index ("000006.00+ 000 000001
# 217765" and "... 000000"): neither word has an index field (C22-6531;
# C28-6129 printed p.14).  This used to be refused, and the two decks
# dropped the "($12)" from the printed card to assemble.
_INDEX_SUFFIX = re.compile(r'\(\s*\$X?\d+\s*\)\s*$')


def _strip_index(text, image, lineno):
    m = _INDEX_SUFFIX.search(text)
    if not m:
        return text
    image.diagnostics.append((lineno, 115, "INDEX NOT ALLOWED"))
    return text[:m.start()]


class AssembledProgram:
    def __init__(self, words, symtab, end_pc, reservations=(), skips=()):
        self.words = words          # dict word_addr(int) -> value(int)
        self.symtab = symtab        # dict SYMBOL(str) -> bit-count(int)
        self.end_pc = end_pc        # half-word PC (int) from an END statement, or None
        # DR's reserved ranges, as (bit location, bit width) in source
        # order.  A RESERVATION IS THE ONE LEGITIMATE HOLE IN AN
        # IMAGE: "nothing is emitted, and that is the point" (see DR's
        # emit) -- the location counter moves and the storage is left
        # as the loader found it.  A caller that walks an image word by
        # word cannot otherwise tell a reservation from a transcription
        # that lost a word, and the two must not be confused: a missing
        # word reads as zero and a zero half word is BRANCH ENABLED to
        # location zero.  DRZ is NOT here, because it emits.
        self.reservations = list(reservations)
        self.skips = list(skips)

    def reserved_words(self):
        """The set of whole word addresses this program reserved."""
        out = set()
        for loc, width in self.reservations:
            for b in range(loc, loc + width, 64):
                out.add(b // 64)
        return out

    def skipped_words(self):
        """Whole word addresses a forward SLC jumped over.

        Only words wholly inside the jump count: an SLC landing
        mid-word leaves the rest of that word to whatever emits next,
        so it is not a hole.
        """
        out = set()
        for loc, width in self.skips:
            first = (loc + 63) // 64
            last = (loc + width) // 64
            out.update(range(first, last))
        return out


def resolve_syns(syn_stmts, symtab, final):
    """Resolve SYN symbols by fixpoint (see assemble() for the rule
    this implements). Returns the list of (NAME, stmt) pairs still
    unresolved. final=True: anything left is an error, classified
    precisely as undefined vs. circular; final=False (an SLC asking
    for whatever is resolvable so far): just return the leftovers."""
    pending = list(syn_stmts)
    while pending:
        progressed = False
        still_pending = []
        for up, stmt in pending:
            if not stmt.fields or not stmt.fields[0].strip():
                raise AssemblerError("SYN needs a value operand", stmt.lineno)
            # >>> A BARE BLANKED NAME RESOLVES HERE TOO. <<<  The
            # instruction path has stripped blanks inside a symbol
            # since printed p.121 ("VF,S ASPUT"), but this one never
            # did, so "B,K IO IND" assembled while
            # "E IO IND SYN,K IO IND" -- the SAME NAME, on the same
            # page -- was refused with "SYN symbol(s) never resolve".
            # printed p.189 prints both and found the asymmetry.
            #
            # Same narrow rule as _BLANKED_SYMBOL's other two uses:
            # the WHOLE field must be letters, digits and blanks, and
            # the closed-up spelling must ALREADY be defined.  So it
            # can only resolve something that is an error today.
            _f = stmt.fields[0].strip()
            if (_BLANKED_SYMBOL.match(_f) and ' ' in _f
                    and _f.replace(' ', '').upper() in symtab):
                missing = []
            else:
                missing = [s for s in referenced_symbols(stmt.fields[0], stmt.lineno)
                           if s not in symtab]
            if missing:
                still_pending.append((up, stmt))
                continue
            # EXACT SUBSTITUTION, C22-6531 printed p.31 -- see SymTab.
            # An operand that is nothing but a system symbol is
            # remembered AS the system symbol, so the alias keeps $N's
            # register-field/address-field duality.  Its value still
            # goes in the table, so anything that reads the table
            # directly (the merge's stand-in cross-check, listings)
            # sees the address the listing prints.
            # A BARE "$" IS NOT ALIASED.  It is the location counter,
            # and C22-6531 p.32's own ordering rule has SYN capture it
            # where the SYN stands; substituting it textually would
            # re-read it at every use, which is a different symbol.
            body = stmt.fields[0].strip()
            if (len(body) > 1 and re.fullmatch(r"\$[A-Za-z0-9]+", body)
                    and hasattr(symtab, 'sys_alias')):
                symtab.sys_alias[up] = body[1:]
            # >>> AND THE SUBSTITUTION IS TRANSITIVE, BECAUSE "EXACT
            # SUBSTITUTION" IS. <<<  C22-6531 printed p.31 says the
            # properties of Y are TRANSFERRED to A, which is why
            # `sym_dds` and `sym_int` below are inherited through a
            # bare-symbol SYN; the system-symbol alias is the same kind
            # of property and was not.
            #
            # MCP's own source is the witness, printed p.61 lines 32
            # and 39 (and again on printed p.287):
            #
            #     T X1    SYN, $10    -TEMPORARY INDEX
            #     T IXF   SYN, TX1    --MACH CONF CHANGE-- CHAN. SCAN IX
            #
            # so T IXF names index register 10 through TWO levels.
            # Without this, `LX, TIXF, TCHSXW` (printed p.72 line 4)
            # assembled with j = 1664 & 0xF = 0 -- it loaded $0 instead
            # of $10 -- and the merged MCP image differed from the
            # standalone deck in that one field.  The standalone deck
            # defines TIXF SYN, $10 directly, which is why the page's
            # own tests never saw it.
            elif (body and hasattr(symtab, 'sys_alias')
                    and re.fullmatch(r"[A-Za-z][A-Za-z0-9 ]*", body)
                    and body.upper() in symtab.sys_alias):
                symtab.sys_alias[up] = symtab.sys_alias[body.upper()]
            if (stmt.mods and stmt.mods[0].strip()
                    and hasattr(symtab, 'sym_dds')):
                symtab.sym_dds[up] = stmt.mods[0]
            # >>> A SYN TO A BARE SYMBOL INHERITS ITS DATA DESCRIPTION.
            # <<<  C22-6531 printed p.31, already quoted in SymTab:
            # "THE MEANING OF SYN IS ALWAYS ONE OF EXACT SUBSTITUTION."
            # If A is SYNned to B then A means exactly B, dds included;
            # writing no dds of its own is not writing NO dds.
            #
            # MCP printed p.99 is the case.  Line 19 is
            # "S UN AA SYN(BU,25),0.0" and line 20 is
            # "S UN A  SYN,S UN AA" -- so S UN A is (BU,25) through the
            # alias.  Without this, the merged MCP-body image refused:
            # "SUNA is declared with more than one data description:
            # (no dds) on printed pp.99,125,128,136; (BU,25) on printed
            # pp.122,126,135,138,160" -- the pages that RECONSTRUCTED
            # the dds disagreeing with the page that DEFINES it, when
            # in fact they agree and the inheritance was simply not
            # being carried.
            elif (body and hasattr(symtab, 'sym_dds')
                    and re.fullmatch(r"[A-Za-z][A-Za-z0-9 ]*", body)
                    and body.upper() in symtab.sym_dds):
                symtab.sym_dds[up] = symtab.sym_dds[body.upper()]
            # ... and a SYN to an indicator-bit system symbol takes the
            # (BU,1,8) STRAP attaches to it (system_symbol_dds).
            elif (body and hasattr(symtab, 'sym_dds')
                    and system_symbol_dds(body)):
                symtab.sym_dds[up] = system_symbol_dds(body)
            # >>> AND A SYN TO AN EXPRESSION INHERITS ITS FINAL SYMBOL'S.
            # <<<  The same exact substitution, applied to C22-6531
            # printed p.11's rule that an expression takes the data
            # description of its final symbol.  MCP printed p.291 is
            # "A FPCI SYN,ALL.9" with ALL a DRZ(N), and printed p.327
            # line 6 prints "CM0000,AFPCI" as 232543.11 80 000400.00 F0:
            # length 64, byte size 4, the (N)-connective form of p.267
            # line 1 -- ALL's dds, carried through the SYN.  Without
            # this, AFPCI had none and the row assembled 000000.00 F0.
            elif (body and hasattr(symtab, 'sym_dds')
                    and not re.fullmatch(r"[A-Za-z][A-Za-z0-9 ]*", body)):
                try:
                    _names = [v.upper() for _s, k, v in tokenize_expr(body, stmt.lineno)
                              if k in ('sym', 'bitsym', 'wordsym')]
                except AssemblerError:
                    _names = []
                if _names and _names[-1] in symtab.sym_dds:
                    symtab.sym_dds[up] = symtab.sym_dds[_names[-1]]
            # INTEGER OR BIT ADDRESS -- see SymTab.  A SYN is an
            # INTEGER when every term of its operand is one: a plain
            # number, or another symbol already classified as one.  A
            # dot, a "$" or an unclassified symbol makes it an
            # address, which is the assembler's prior behaviour and
            # stays the default.
            #
            # A FIELD WITH ARITHMETIC (*, /, parentheses; G3.1) is
            # classified by its two computed parts, which is what STRAP
            # II keeps (SymTab.sym_ipart): no bit part, an integer;
            # no integer part, a bit address; both, a MIXED symbol
            # whose parts stay apart.  "N*2" is an integer and
            # "SAM/1.0" too (value.py: a quotient of two bit addresses
            # is one).  So is a field without arithmetic whose terms
            # mix the two, "SAM+N": strap2 gives B, Q 808 half words
            # where the total, 400.8 bits, gave 800.
            if hasattr(symtab, 'sym_int'):
                arith = _is_arith_field(body)
                if not arith:
                    kinds = [k for _, k, _ in tokenize_expr(body, stmt.lineno)]
                    names = referenced_symbols(body, stmt.lineno)
                    if (all(k == 'int' or k == 'sym' for k in kinds)
                            and all(n in symtab.sym_int for n in names)):
                        symtab.sym_int.add(up)
                if up in symtab.sym_int:
                    pass
                elif _BLANKED_SYMBOL.match(body) and (
                        ' ' not in body or body.replace(' ', '').upper() in symtab):
                    # A SYN to a bare symbol: exact substitution (p.31)
                    # carries a mixed symbol's split too.
                    _same = body.replace(' ', '').upper()
                    if _same in symtab.sym_ipart:
                        symtab.sym_ipart[up] = symtab.sym_ipart[_same]
                else:
                    try:
                        pb, pi = _arith_bi(body, symtab, stmt.addr, stmt.lineno)
                    except AssemblerError:
                        if arith:
                            raise
                        pb = pi = 0     # a form the parts path does not read
                    if arith and pb == 0 and pi != 0:
                        symtab.sym_int.add(up)
                    elif pb != 0 and pi != 0:
                        symtab.sym_ipart[up] = pi
            symtab[up] = eval_expr(stmt.fields[0], symtab, stmt.addr, lineno=stmt.lineno)
            progressed = True
        if not progressed:
            if not final:
                return still_pending
            # Classify each stuck symbol precisely rather than lumping
            # every failure under one vague "undefined or circular"
            # message (caught by advisor review -- the original message
            # pointed a plain undefined-symbol typo at a nonexistent
            # cycle). A symbol is "undefined" if ANY path through its
            # still-missing dependencies eventually names something
            # that isn't even a candidate (stuck) SYN -- i.e. a
            # dependency that will never resolve, transitively, not
            # just directly (A -> B -> undefined must blame the
            # undefined leaf, not call A circular just because its
            # *direct* dependency B happens to still be stuck too).
            # What's left after removing every such chain is genuinely
            # circular: every dependency path loops back among stuck
            # symbols forever with no escape.
            still_names = {up for up, stmt in still_pending}
            direct_missing = {
                up: [s for s in referenced_symbols(stmt.fields[0], stmt.lineno) if s not in symtab]
                for up, stmt in still_pending}

            def reaches_undefined(name, seen=frozenset()):
                if name in seen:
                    return False
                for dep in direct_missing.get(name, []):
                    if dep not in still_names or reaches_undefined(dep, seen | {name}):
                        return True
                return False

            by_name = {up: stmt for up, stmt in still_pending}
            undefined = [up for up in still_names if reaches_undefined(up)]
            circular = [up for up in still_names if up not in undefined]
            parts = []
            if undefined:
                parts.append('undefined: ' + ', '.join(
                    f"{up} (needs {by_name[up].fields[0]!r})" for up in undefined))
            if circular:
                parts.append('circular: ' + ', '.join(
                    f"{up} (needs {by_name[up].fields[0]!r})" for up in circular))
            raise AssemblerError(
                f"SYN symbol(s) never resolve -- {'; '.join(parts)}",
                still_pending[0][1].lineno)
        pending = still_pending

    return []


def assemble(source, origin_bits=DEFAULT_ORIGIN_BITS):
    statements = list(iter_statements(source))

    # >>> AN EXT OWNS THE STATEMENT THAT FOLLOWS IT. <<<
    # C22-6531 printed p.35: the following statement is compiled, a
    # subfield is taken out of it, and THAT is what lands in the code.
    # Pairing them here keeps both passes below ignorant of the fact:
    # the EXT sizes and emits the subfield, the target sizes to zero
    # and emits nothing.
    for _n, _st in enumerate(statements):
        if _st.op.upper() != 'EXT':
            continue
        if _n + 1 >= len(statements):
            raise AssemblerError(
                "EXT is the last statement -- it has nothing to extract "
                "from (C22-6531 printed p.35)", _st.lineno)
        _st.ext_target = statements[_n + 1]
        statements[_n + 1].ext_suppressed = True

    # Pass 1: sizes + symbol table. Rounding a full-word instruction's
    # location up past a half-word instruction that didn't fill a whole
    # word leaves a gap that straight-line execution would otherwise
    # fall through into (fetching whatever happens to be there, which
    # decodes as a real -- and wrong -- instruction: an all-zero
    # half-word is BE, Branch Enabled, to address 0). C22-6531's CNOP
    # pseudo-op describes exactly this padding ("the machine instruction
    # NOP is compiled" to bridge a half-word-to-full-word rounding gap);
    # this assembler applies that same fill automatically wherever
    # alignment forces a gap, rather than requiring an explicit CNOP
    # before every full-word instruction.
    symtab = SymTab()
    gaps = []
    slc_skips = []   # (bit loc, bit width) a forward SLC jumped over
    syn_stmts = []  # SYN statements: named but NOT assigned the location
                     # counter (unlike every other pseudo-op/instruction)
                     # -- their value comes from evaluating their own
                     # operand expression instead, which may reference a
                     # symbol not yet defined at this point in the source
                     # (C22-6531 p.31: "this may possibly mean as late as
                     # pass 3 of Strap-1"). Resolved in a separate
                     # fixpoint pass below, once every location-counter
                     # symbol above is already known. This is exactly the
                     # bug this module's docstring describes fixing:
                     # SYN's name must NEVER just take the current `loc`.
    # >>> A CONSTANT SYN IS RESOLVED BEFORE THE LOCATION WALK, because
    # a dds can name one that is defined further down the page. <<<
    #
    # C22-6531 printed p.31 allows it in as many words -- a SYN's
    # operand need only be "fully defined (although this may possibly
    # mean as late as pass 3 of Strap-1)" -- and MCP printed p.46 is
    # the first page here that uses it: lines 30 and 32 write
    # "(A*)DD(BU,Q KSIZ,Q KSIZ)" and line 33, THREE ROWS BELOW them,
    # is "Q KSIZ  SYN, 6".  The location counter needs those two
    # lengths to walk past them, so a SYN whose operand is already a
    # constant has to be known first.
    #
    # ONLY THE ONES THAT CANNOT MOVE: no symbol in the operand, and no
    # "$" either, since the location counter is exactly what this
    # pre-pass does not have yet.  Everything else stays for the
    # fixpoint below, where it belongs.
    const_syns = []
    for stmt in statements:
        if (stmt.op.upper() == 'SYN' and stmt.name and stmt.fields
                and stmt.fields[0].strip() and '$' not in stmt.fields[0]
                and not referenced_symbols(stmt.fields[0], stmt.lineno)):
            stmt.addr = origin_bits
            stmt.const_syn = True
            const_syns.append((stmt.name.upper(), stmt))
    resolve_syns(const_syns, symtab, final=False)

    loc = origin_bits
    for n, stmt in enumerate(statements):
        if stmt.op.upper() == 'SIC':
            nxt = statements[n + 1] if n + 1 < len(statements) else None
            # >>> STRAP DID NOT REQUIRE THE BRANCH; this guard did. <<<
            # The hardware executes SIC and the next half word as one
            # instruction (Reference Manual p.41), but MCP prints SIC
            # followed by other things and IBM's STRAP assembled them:
            # printed p.224 lines 3-4 "V REQ6 SIC,0" / "V REQ9 VF,0" (a
            # named slot filled at run time) and printed p.228 lines
            # 44-45 "V IN2 SIC,V SQ1" / "V WTTS LV,V T2,V FCNT(V U)".  So
            # only a SIC with NOTHING after it is refused; a non-branch
            # follower is the program's business, not the assembler's.
            if nxt is None:
                raise AssemblerError(
                    f"SIC must be immediately followed by a half-word branch "
                    f"(B/BR/BE/BD/BEW/NOP, CB..., B<ind>...) -- it is one 64-bit "
                    f"instruction with it (Reference Manual p.41); found "
                    f"{nxt.op if nxt else 'end of program'!r}", stmt.lineno)
        if stmt.op.upper() == 'SLC':
            # C22-6531 p.32: Y must already be evaluable here. Any SYN
            # seen so far whose chain is resolvable now is resolved
            # first (the manual's own ordering rule: SYNs an SLC depends
            # on "should occur before any SLC with an address involving
            # the name of the SYN card"); whatever is still pending
            # after that is a genuine forward reference for THIS SLC.
            syn_stmts[:] = resolve_syns(syn_stmts, symtab, final=False)
            if not stmt.fields or not stmt.fields[0].strip():
                raise AssemblerError("SLC needs a location operand", stmt.lineno)
            missing = [sym for sym in referenced_symbols(stmt.fields[0], stmt.lineno)
                       if sym not in symtab]
            if missing:
                raise AssemblerError(
                    f"SLC operand {stmt.fields[0]!r} references {', '.join(missing)}, "
                    f"not yet defined at this point -- SLC cannot forward-reference "
                    f"(C22-6531 p.32)", stmt.lineno)
            new_loc = eval_expr(stmt.fields[0], symtab, loc, lineno=stmt.lineno)
            if new_loc < 0:
                raise AssemblerError(
                    f"SLC operand {stmt.fields[0]!r} evaluates to {new_loc} bits, "
                    f"negative (C22-6531 p.32: must be positive)", stmt.lineno)
            # p.32: "Any symbol A appearing in the name field is
            # ignored." Ignored here too -- stmt.name is deliberately
            # NOT entered into symtab, so a later reference to it
            # fails loud as undefined rather than silently meaning
            # the new location.
            if new_loc > loc:
                slc_skips.append((loc, new_loc - loc))
            loc = new_loc
            stmt.addr = loc
            continue
        align, size = statement_size(stmt, symtab)
        old_loc = loc
        if align:
            loc = ((loc + align - 1) // align) * align
        # Only a gap immediately before an INSTRUCTION is reachable by
        # straight-line execution and needs NOP-filling; a gap before a
        # data pseudo-op (e.g. VF's "LC stands at bit 25" rounding
        # after a bit-precise DD, C22-6531 p.18) is dead space no
        # program counter ever visits, and is left as-is.
        is_instruction = (stmt.op.upper() not in ('DD', 'VF', 'XW', 'CW', 'END', 'SYN', 'SLC')
                          and stmt.op.upper() not in LISTING_CONTROL)
        if loc != old_loc and is_instruction:
            gaps.append((old_loc, loc - old_loc))
        stmt.addr = loc
        if stmt.name:
            up = stmt.name.upper()
            # A SYN THE PRE-PASS ABOVE ALREADY RESOLVED is not a
            # redefinition -- it is the SAME statement, seen a second
            # time.  Skipping it here keeps "multiply defined" meaning
            # what it says.
            if getattr(stmt, 'const_syn', False):
                pass
            elif up in symtab:
                raise AssemblerError(f"symbol {stmt.name!r} multiply defined", stmt.lineno)
            elif stmt.op.upper() == 'SYN':
                syn_stmts.append((up, stmt))
            else:
                symtab[up] = loc
                # A DATA SYMBOL CARRIES ITS dds -- the same C22-6531
                # printed p.31 sentence SymTab quotes, read from the
                # other end: "data properties (dds) associated with Y
                # ... are transferred".  MCP printed p.46 line 30
                # defines "Q CMA  (A*)DD(BU,Q KSIZ,Q KSIZ)" and
                # printed p.45 line 20 writes "KF,Q CMA" with no dds
                # of its own, which prints 006600 -- length 6, byte
                # size 6.
                #
                # ONLY THE DATA PSEUDO-OPS, deliberately.  The rule is
                # about data properties, and an instruction's
                # parenthesised modifiers are not that.
                if (stmt.op.upper() in ('DD', 'DR', 'DRZ')
                        and stmt.mods and stmt.mods[0].strip()
                        and hasattr(symtab, 'sym_dds')):
                    symtab.sym_dds[up] = stmt.mods[0]
                # >>> SO DOES AN INDEX WORD'S NAME. <<<  C22-6531
                # printed p.19: the index word pseudo-operations "are
                # given data descriptions by the compiler, as though
                # they had been defined by DD statements ... and
                # cannot be overruled": XW (BU), VF (B, 25), CF or RF
                # (BU, 18).  MCP printed p.220 line 5 "V TSQ VF,0" and
                # printed p.221 line 20 "M+1,V TSQ" print 031100.02.
                elif (stmt.op.upper() in _INDEX_WORD_DDS
                        and hasattr(symtab, 'sym_dds')):
                    symtab.sym_dds[up] = _INDEX_WORD_DDS[stmt.op.upper()]
                # >>> AN INSTRUCTION'S NAME CARRIES A dds TOO. <<<
                # C22-6531 printed p.10: "instruction-naming symbols
                # are given field lengths equal to the lengths of the
                # particular instructions named (either 32 or 64), and
                # are defined as unsigned binary with byte size 8."
                # MCP printed p.233 lines 13-19, "L,V INBY" and
                # "ST,V SC5" with no dds, name LVNI and B half words
                # and print 040000.20: length 32.
                elif (stmt.op.upper() not in _NOT_INSTRUCTIONS
                        and stmt.op.upper() not in LISTING_CONTROL
                        and size in (32, 64) and hasattr(symtab, 'sym_dds')):
                    symtab.sym_dds[up] = 'BU,%d,8' % size
        loc += size

    # Resolve SYN symbols by fixpoint: each SYN's value is its own
    # operand expression (C22-6531 p.31, "A | SYN(dds), Y" -- "the
    # newly defined symbol A is that whenever A is written in the
    # program, the effect is the same as if Y had been written"), which
    # may itself reference another SYN symbol not yet resolved, or a
    # location-counter symbol already known from the pass above. Retry
    # until a full round makes no progress; whatever's left references a
    # genuinely undefined or circular chain.
    resolve_syns(syn_stmts, symtab, final=True)

    # Pass 2: evaluate + emit.
    image = Image()
    image.skips = slc_skips
    end_pc = None
    # >>> WHAT IS ASSEMBLED UNDER PUNFUL IS NOT LOADED. <<<
    # C28-6129 printed p.36 (PDF 40): PUNFUL punches FULL cards, and
    # printed p.23 (PDF 27): the loader cannot load one.  MCP printed
    # pp.320, 335, 361 and 381 assemble their "(CC*)DD(BU,,12)" header
    # cards under PUNFUL: those bits are a control card, not storage.
    # So they move the counter (pass 1) and are emitted into a scratch
    # image here.  PUNNOR, PUNORG, PUNREL and END end PUNFUL (C22-6729
    # chart OR, p.151); TLB is not modelled by this assembler.
    punful = None
    for stmt in statements:
        up_op = stmt.op.upper()
        if up_op == 'PUNFUL':
            punful = Image()
        elif up_op in ('PUNNOR', 'PUNORG', 'PUNREL', 'END'):
            punful = None
        into = image if punful is None else punful
        emit_statement(stmt, symtab, into)
        apply_parenthetical_entries(stmt, symtab, into)
        if stmt.op.upper() == 'END' and stmt.fields and stmt.fields[0].strip():
            target_bits = eval_expr(stmt.fields[0], symtab, stmt.addr, lineno=stmt.lineno)
            if target_bits % 32 != 0:
                raise AssemblerError("END target is not half-word aligned", stmt.lineno)
            end_pc = target_bits // 32
    # >>> THE CNOP FILL GOES IN AFTER THE STATEMENTS, NOT BEFORE. <<<
    # It used to be laid down first, which made it "already written"
    # to any DRZ earlier in the source.  MCP printed p.319 line 14 is
    # "Y MPBUF DRZ(BU),1088 -RESERVE ROOM FOR OVERLAID AREA" and p.320
    # line 10 is "SLC,YMPBUF": the loader is assembled INTO that
    # reservation, as p.116 overlays its own DRZ (reserve_zero()).
    # p.321 line 42's CNOP gap at 234512.40 lies inside it, and the
    # pre-filled NOP made the DRZ refuse the whole merged image.  In
    # source order the reservation comes first and the code over it;
    # filling the gaps last keeps that order.
    for gap_start, gap_size in gaps:
        # A CNOP's gap need not start on a half-word boundary, because
        # the statement before it need not have ended on one.  MCP's
        # printed p.9 is the witness: line 39's eight-bit control code
        # sits at 000307.10 and ends at 000307.20, and line 40's CNOP
        # prints its NOP at 000307.40 -- so the counter was first
        # rounded up to the next HALF-WORD, bits 000307.20 to .40
        # going out as zeros, and only then was a whole half-word of
        # NOP laid down to reach the full word at 000310.00.
        #
        # THE ZERO FILL IS NOT PRINTED ANYWHERE, so it is an inference
        # from the NOP's position, not a transcription: what the page
        # pins is that the NOP is in the SECOND half-word and not the
        # first.  Leaving the leading bits zero is the only filling
        # that puts it there.
        pad = (-gap_start) % HALF
        if pad:
            if pad > gap_size:
                raise AssemblerError(
                    f"alignment gap at bit {gap_start} is {gap_size} bits, "
                    f"too short even to reach the next half-word", None)
            image.deposit(gap_start, pad, 0)
            gap_start += pad
            gap_size -= pad
        if gap_size % HALF != 0:
            raise AssemblerError(
                f"alignment gap at bit {gap_start} is {gap_size} bits, not a "
                f"whole number of half-words -- cannot fill with NOP", None)
        for off in range(0, gap_size, HALF):
            image.deposit_half((gap_start + off) // HALF, enc_branch_or_misc(0, UNCOND_BRANCH_CODES['NOP'], False, 0))


    prog = AssembledProgram(image.words, symtab, end_pc, image.reservations,
                            image.skips)
    prog.diagnostics = list(image.diagnostics)
    # The words some statement actually WROTE, as against those a DRZ's
    # zero fill alone holds: `words` cannot tell them apart, and inside
    # a reservation an overlay assembles over (printed p.319's Y MPBUF,
    # under the LOADER and the $DUMP) a lost page would read as zeros
    # that are "there" (tests/check_mcp_body_image.py).
    prog.written_words = frozenset(w for w, m in image._written.items() if m)
    return prog


def apply_parenthetical_entries(stmt, symtab, image):
    """OR each "(.n)A" of a statement into the word it just compiled.

    C28-6129 printed p.25: ".n represents the bit address of the
    RIGHTMOST bit of the field", the value is "formed as an unsigned
    field, n+1 bits in length", and bit zero is the first bit OF THE
    INSTRUCTION -- "in the case of an instruction, the position of the
    entry is determined by counting bits from the beginning of the
    instruction, starting with bit zero, NO MATTER IN WHICH SUBFIELD
    of the instruction the integer entry may be written."  So the
    field written is bits 0..n of the statement's own storage, and
    which comma the entry was written after does not matter.
    """
    if not stmt.pents:
        return
    _, size = statement_size(stmt, symtab)
    for n, expr in stmt.pents:
        # p.25: "<= 31 in a half word instruction, or 63 in a full
        # word instruction" -- i.e. the field must fit in what this
        # statement actually compiles.
        if n + 1 > size:
            raise AssemblerError(
                f"parenthetical integer entry (.{n}) needs {n + 1} bits but "
                f"this statement compiles only {size} "
                f"(C28-6129 printed p.25: 31 in a half word, 63 in a full)",
                stmt.lineno)
        val = eval_expr(expr, symtab, stmt.addr, lineno=stmt.lineno)
        # p.25: "a maximum of 24 significant bits can be converted in a
        # parenthetical entry".  Refusing is the project's convention
        # for a field that does not fit; truncating silently is how
        # every one of these has cost a session before.
        if not -(1 << 24) < val < (1 << 24):
            raise AssemblerError(
                f"parenthetical integer entry (.{n}){expr} evaluates to {val}, "
                f"more than the 24 significant bits the entry converts "
                f"(C28-6129 printed p.25)", stmt.lineno)
        # p.25: "evaluated modulo 2**(n+1)... All parenthetical fields
        # are regarded as unsigned by STRAP, so that a negative number
        # is compiled as the complement, re 2**(n+1), of the magnitude
        # of the number."  Masking is both of those.
        image.or_into(stmt.addr, n + 1, val & ((1 << (n + 1)) - 1))


def secondary_error(op, mods, kind=None):
    """The secondary operation written on a statement, checked against the
    operation it is written on.  Returns None, or the reason it is
    illegal.  kind is classify_vfl_or_fp's kind when the caller has it.

    C22-6729 printed p.22, read in the ink 2026-11-15: an entry in the
    secondary op table "contains a special leading 8-bit byte code number
    to identify the type of instruction which may have this secondary op
    ... Thus the cases, such as -- + (BU, 3) (SEOP) and CW (V + I) -- are
    illegal, although in each instance the primary op does allow a
    secondary op."  Three families of secondary op exist, each for one
    family of operation, and nothing else takes one:
      V+I V+IC V+ICR V-I V-IC V-ICR   VFL and connective operations only
                                      (Reference Manual printed p.21,
                                      field P "in variable-field-length
                                      instructions")
      SEOP                            the I-O operations with an SEOP
                                      form (N28-1081's I-O rows; the
                                      host's IO_OP)
      CR CCR CD CDSC SCR SCCR SCD     CW only (N28-1081's secondaries,
      SCDSC                           C22-6729 Fig. 24 p.192: "100 for a
                                      secondary op in the CW instruction")
    and one statement takes at most one (STRAP II message 4, "MORE THAN
    ONE SECONDARY OP", C22-6729 p.178).  MEASURED 2026-11-15: before
    this, "B(CCR)", "XW(CD)", "LX(SEOP)", "RD(CCR)" and "RD(V+I)" each
    assembled, without an error, to the word with the secondary dropped,
    and the STRAP II host's op table took any secondary on any op.  The
    corpus writes every secondary on an op of its own family.
    """
    secs = [m.strip().upper() for m in mods
            if m.strip().upper() in PROGRESSIVE_SECONDARY_OP
            or m.strip().upper() == 'SEOP'
            or m.strip().upper() in CW_SECONDARY]
    if not secs:
        return None
    # An IBM spelling (+NMG, *N+) is classified as the spelling it means:
    # before this, "+NMG(BU,8)(V+I)" classified as nothing and was refused
    # here, while the host's op table took it (found 2026-11-15 by
    # tests/check_strap2_secondary.py's sweep).
    op, mods = ibm_spelling(op, mods)
    if len(secs) > 1:
        return f"more than one secondary op ({', '.join(secs)})"
    sec = secs[0]
    if sec in CW_SECONDARY:
        return None if op == 'CW' else f"{sec} is a secondary op of CW only"
    if sec == 'SEOP':
        ok = op in IO_FUNCTION_OPS or (op in IO_BASE_OPS and op + 'SEOP' in IO_OP)
        return None if ok else f"{op} has no SEOP form"
    if kind is None:
        try:
            kind = _classify_vfl_or_fp(
                type('S', (), {'op': op, 'mods': list(mods), 'lineno': None})())[0]
        except AssemblerError:
            kind = None
    if kind in ('VFL', 'CONN'):
        return None
    return f"{sec} is a secondary op of VFL and connective operations only"


def emit_statement(stmt, symtab, image):
    if getattr(stmt, 'ext_suppressed', False):
        return  # the EXT above it already compiled and extracted this
    if stmt.op.upper() == 'EXT':
        i, j, count = _ext_params(stmt, symtab)
        # Compile the target into a zeroed 64-bit scratch word at a
        # word boundary, then read the field straight back out of it.
        # "up to 64 zeros will be added" (C28-6129) falls out of the
        # scratch word being zero to begin with.
        scratch = Image()
        target = stmt.ext_target
        saved_addr, saved_flag = target.addr, target.ext_suppressed
        target.addr, target.ext_suppressed = 0, False
        try:
            emit_statement(target, symtab, scratch)
            apply_parenthetical_entries(target, symtab, scratch)
        finally:
            target.addr, target.ext_suppressed = saved_addr, saved_flag
        word = scratch.words.get(0, 0)
        # IBM bit 0 is the MOST significant bit of the statement.
        field = 0
        for bit in range(i, i + count):
            field = (field << 1) | ((word >> (63 - bit)) & 1 if bit < 64 else 0)
        image.deposit(stmt.addr, count, field)
        return
    op = stmt.op.upper()
    loc = stmt.addr

    if op == '':
        # See statement_size's note: a NULL OPERATION emits the
        # address-and-index half word every full-word format begins
        # with (Reference Manual printed p.163).
        if len(stmt.fields) != 1:
            raise AssemblerError(
                "a null operation takes exactly one address field, got "
                f"{len(stmt.fields)}", stmt.lineno)
        base, paren = split_field_trailing_paren(stmt.fields[0])
        ea = eval_expr(base, symtab, loc, lineno=stmt.lineno)
        idx = eval_index(paren, symtab, stmt.lineno)
        image.deposit_half(loc // 32,
                           ((ea & 0xFFFFFF) << 8) | (0b1000 << 4) | (idx & 0xF))
        return

    if op in LISTING_CONTROL:
        return  # printout/punch control only -- see LISTING_CONTROL

    if op == 'SYN':
        # No storage element -- the symbol's value was already resolved
        # into symtab by assemble()'s fixpoint pass above (SYN's value
        # comes from its operand expression, not the location counter,
        # and evaluating it there rather than here is what lets a SYN
        # symbol be referenced by name -- as any other symbol -- from
        # statements the fixpoint pass hasn't reached yet). A SYN's own
        # (dds) modifier, when given, is defined by C22-6531 to also set
        # the *data description* an instruction implicitly inherits by
        # naming this symbol (mode/length/byte-size) -- this assembler's
        # symtab only ever stores numeric values, not per-symbol dds
        # metadata, for any pseudo-op (DD included), so that part of
        # SYN's own spec is out of scope here, same class of gap as
        # every other implicit-dds-inheritance rule this assembler
        # doesn't model.
        return

    if op == 'SLC':
        return  # location counter already moved in pass 1; no storage

    if op == 'CNOP':
        return  # any NOP it implies was emitted by assemble()'s gap filler

    if op == 'DD':
        if stmt.entry is not None and entry_radix(stmt) is None:
            bs = entry_byte_size(stmt, symtab)
            table = entry_table(stmt)
            pos = loc
            for ch in stmt.fields[0]:
                if ch not in table:
                    raise AssemblerError(
                        f"character {ch!r} is not in the {stmt.entry!r} "
                        f"character set (Reference Manual printed p.166)",
                        stmt.lineno)
                image.deposit(pos, bs, table[ch])
                pos += bs
            return
        length = dds_length_bits(stmt.mods, stmt.lineno, symtab)
        # A NUMERIC ENTRY MODE IS A RADIX FOR EVERY FIELD -- see
        # entry_radix.  The literal parser already understands a
        # "(R)" prefix anywhere (eval_expr's _TERM_RADIX), so the
        # mode is applied by writing the prefix onto each field
        # rather than by a second code path.  A field that carries
        # its own prefix keeps it.
        rad = entry_radix(stmt)
        # The use mode picks the conversion: N is a floating word
        # (_dd_normalized, C28-6129 printed p.28).
        dmode = parse_dds(stmt.mods[0], stmt.lineno)[0] \
            if stmt.mods and stmt.mods[0].strip() else None
        pos = loc
        for f in stmt.fields:
            t = f.strip()
            # The sign follows the radix, "(R)DD(B, FL, BS), +-xx..xx Sn"
            # and "(R) +-xx..xx Sn" (C28-6129 printed p.29), so a signed
            # field takes the operation's radix as an unsigned one does.
            # A field that opens with its point does too: "(2)DD(N),.1" was
            # read in decimal, silently, until 2026-12-23.
            if rad is not None and re.match(r'[+-]?\s*[\d.]', t):
                t = "(%d)%s" % (rad, t)
            if dmode in ('B', 'BU'):
                val = _dd_binary_mode(t, length, stmt.mods[0], dmode,
                                      symtab, stmt.lineno)
            elif dmode in ('D', 'DU'):
                val = _dd_decimal_mode(t, length, stmt.mods[0], dmode,
                                       symtab, stmt.lineno)
            else:
                val = parse_dd_literal(t, stmt.lineno, dmode)
            image.deposit(pos, length, val)
            pos += length
        return

    if op == 'DR':
        # NOTHING IS EMITTED, and that is the point of a reservation:
        # the location counter moves and the storage is left as the
        # loader found it.  The width is what the following rows'
        # addresses check.
        #
        # IT IS RECORDED, THOUGH, in AssembledProgram.reservations --
        # see the note there.  Without it an image walker cannot tell
        # this hole from a lost word.
        _, size = statement_size(stmt, symtab)
        image.reserve(loc, size)
        return

    if op == 'DRZ':
        # THE Z IS THE WHOLE DIFFERENCE: the region is ZEROED, so the
        # words are PRESENT in the image rather than left as the
        # loader found them.  That matters to strap/mcp_image.py,
        # which builds a tape from the emitted words: a DR region is
        # absent from it and a DRZ region is a hundred zero words.
        width = dds_length_bits(stmt.mods, stmt.lineno, symtab)
        for k in range(dr_count(stmt, symtab)):
            image.reserve_zero(loc + k * width, width)
        return

    if op == 'VF':
        # A BARE "VF" WITH NO VALUE IS LEGAL AND MEANS ZERO.  MCP
        # printed p.36 line 31 is "Y NLST  VF", commented "- NOT USED
        # IN UNCODE", and the listing prints 000000.00+ for it.  The
        # rule is printed twice:
        #
        #   C22-6531 printed p.7: "A MAJOR FIELD MAY BE NULL, even
        #   though other non-null fields follow it.  Such is the case
        #   if nothing but the comma denoting the field termination is
        #   written... a null field is always compiled as a zero."
        #   C28-6129 printed p.4: "missing fields are compiled by
        #   STRAP-II as if they contained zeros and were added at the
        #   end of the statement.  A missing field that is always
        #   compiled in some standard fashion (in this case zero) is
        #   referred to as a NULL FIELD."
        #
        # The second sentence is the one that covers an operand left
        # off entirely rather than written as a bare comma.  CW
        # already accepts its bare form for the same reason (MCP
        # printed p.8 lines 35 and 37); CF, RF and XW have not been
        # asked for it by any row in the corpus and still refuse.
        if not stmt.fields or not stmt.fields[0].strip():
            stmt = Statement(stmt.lineno, stmt.name, stmt.op, stmt.mods,
                             ['0'], stmt.raw, stmt.entry, stmt.pents)
            stmt.addr = loc
        if len(stmt.fields) != 1:
            raise AssemblerError("VF takes exactly one value field", stmt.lineno)
        val = eval_expr(stmt.fields[0], symtab, loc, lineno=stmt.lineno)
        sign = 1 if val < 0 else 0
        mag = abs(val) & 0xFFFFFF
        # TWENTY-FIVE BITS AT POSITIONS 0-24, not a whole half word:
        # C22-6531 printed p.18 says so and gives VF the data
        # description (B,25).  Depositing thirty-two here claimed
        # seven bits VF does not own, which only showed once CF --
        # whose own field is eighteen -- had to share a half word
        # boundary with one.
        image.deposit(loc, 25, ((mag & 0xFFFFFF) << 1) | sign)
        return

    if op in ('CF', 'RF'):
        # See statement_size: an 18-bit integer at positions 0-17 of
        # the half word.  "1.0" is a WORD count the same way LFI's
        # "8.0" is -- eval_addr_field with no unit shift gives the
        # bit address, and the field is the word number -- so the
        # value is taken through the same path every other count
        # field uses and then truncated to eighteen bits.
        if len(stmt.fields) != 1:
            raise AssemblerError(
                f"{op} takes exactly one field", stmt.lineno)
        val = eval_addr_field(stmt.fields[0], symtab, loc,
                              'S18CF' if op == 'CF' else 'S18RF',
                              lineno=stmt.lineno)
        image.deposit(loc, 18, val & 0x3FFFF)
        return

    if op == 'CW':
        # CW(OP), ADDRESS, COUNT, CHAIN ADDRESS -- STRAP-II's I/O
        # control word pseudo-operation.  C28-6129 printed p.14 (PDF
        # 18; this document runs printed + 4), section 8, read
        # first-hand:
        #
        #   "The pseudo operation CW is similar in function to XW.  CW
        #    creates a full word in storage, but in the format of an
        #    i/o control word... The quantity represented by the symbol
        #    ADDRESS is compiled in the first 18 bits of the full word
        #    created.  COUNT is compiled in bits 28-45 and CHAIN
        #    ADDRESS is compiled in 46-63."
        #
        #   "In a control word the flag bits (bits 25-27) are the chain
        #    flag, the multiple flag and the skip flag, IN THAT ORDER."
        #
        # The same page tabulates all eight secondary mnemonics with
        # their three bits -- CW_SECONDARY below is that table verbatim.
        #
        # ADDRESS IS A WORD ADDRESS, not a bit address, so a label
        # operand needs the same >> 6 conversion XW's REFILL needs and
        # for the same reason (see the long note under XW).  Getting
        # this wrong is silent: the control word assembles and the
        # transfer reads from word 0.
        #
        # VERIFIED against two independently printed control words in
        # MCP's listing, character for character:
        #   printed p.2   CW(CR),X IPL BS,X BS END-X IPL BS,1
        #                 -> 000041.00+ 000 000560 000001
        #   printed p.14  CW(CDSC),0 +X BUFER,513,$+1.0
        #                 -> 011406.00+ 110 001001 000553
        # The listing prints the three flag bits as three separate
        # digits, chain/multiple/skip -- NOT as an octal field, which
        # is what made this look undecodable before the manual was
        # read.
        # stmt.mods is the parsed parenthesised modifier list, so
        # CW(CR) arrives as ['CR'].
        mods = stmt.mods or []
        secondary = (mods[0] if len(mods) == 1 else '').strip().upper()
        # A BARE "CW" WITH NO SECONDARY IS LEGAL and means all three
        # flags zero -- the same bits CR sets.  MCP printed p.8 writes
        # it twice, "X MSG CW  CW,0,10,0" and "X ERR CW  CW,0", and
        # both print 000 in the flag group.  Before this the assembler
        # demanded one of the eight secondaries, which would have made
        # those two historical rows unassemblable.
        if not secondary and not mods:
            secondary = 'CR'
        if secondary not in CW_SECONDARY:
            raise AssemblerError(
                f"CW needs one of {sorted(CW_SECONDARY)} as its "
                f"secondary operation, got {secondary!r}", stmt.lineno)
        chain, multiple, skip = CW_SECONDARY[secondary]
        # A NULL ADDRESS IS ZERO, like any null field (C22-6531
        # printed p.7; C28-6129 PDF pp.8-9).  MCP printed p.210 line 15
        # is "C KERIC  CW," and prints address 000000.
        if not stmt.fields:
            stmt.fields = ['']
        # AN INTEGER AND A BIT ADDRESS ARE NOT THE SAME THING HERE,
        # and conflating them is a silent wrong answer.  C22-6531
        # printed p.12 (PDF 13), "A18 Full-Word Address":
        #
        #   "Note: An INTEGER in an 18-bit field counts full words or
        #    unit address, control operation, CONTROL WORD ADDRESS,
        #    and so on, in right I-O address."
        #
        # -- i.e. a bare integer is already in word units and goes in
        # as written, while a bit-address expression must be converted
        # (>> 6).  MCP uses both in the same field within twelve
        # pages: printed p.2 writes the chain address as the integer
        # `1` and prints 000001, while p.14 writes it as `$+1.0`, a
        # bit address, and prints 000553.  Shifting both gives 000000
        # for the first and no error.
        def _is_bit_address(text):
            # A bit address carries a dot (word.bit) or a symbol that
            # resolves to one; a bare integer, with or without a radix
            # prefix like (8), carries neither.
            #
            # AND A SYMBOL SYNNED TO AN INTEGER IS NOT ONE, which the
            # text alone cannot say -- see SymTab.sym_int and
            # C22-6531 printed p.31's "its bit address or INTEGER
            # CLASSIFICATION are transferred".
            body = re.sub(r'\(\s*\d+\s*\)', '', text)
            if '.' in body:
                return True
            names = referenced_symbols(text, stmt.lineno)
            if names and all(n in getattr(symtab, 'sym_int', ()) for n in names):
                return False
            return bool(re.search(r'[A-Za-z$]', body))

        def _word_field(text):
            # >>> THE TWO PARTS, as strap2's SCW, S18CF and S18RF insert
            # them: (bit part >> 6) + integer part (C22-6729 printed
            # p.144; p.59 Box 6 keeps the parts apart).  For a field
            # that is all one kind this is the rule below it; it differs
            # only where a field MIXES them -- "SAM+1", "SAM*2+N/4", a
            # mixed SYN -- where the total shifted lost the integer
            # (G3, docs/source_audit.md; strap2 gives SAM+1 word 401,
            # the total gave 400).  A field the parts path cannot read
            # (a blanked symbol) keeps the text rule.
            _t = text.strip()
            if not (' ' in _t and _BLANKED_SYMBOL.match(_t)):
                b, i = _arith_bi(text, symtab, loc, stmt.lineno)
                return (b >> 6) + i
            v = eval_expr(text, symtab, loc, lineno=stmt.lineno)
            return (v >> 6) if _is_bit_address(text) else v

        addr_text = _strip_index(stmt.fields[0], image, stmt.lineno)
        addr = _word_field(addr_text) if addr_text.strip() else 0
        # COUNT TAKES THE SAME RULE, which the first version missed.
        # C22-6531 p.12's note covers any 18-bit field, and the count
        # field is bits 28-45.  MCP writes it both ways within twelve
        # pages, exactly as it does the chain address: printed p.2 has
        # `X BS END-X IPL BS`, a difference of two BIT addresses that
        # must be converted (0o56000 bits -> 0o560 words), while
        # printed p.14 has the plain integer `513`, already a word
        # count.  Caught by the p.2 oracle: the count came out eight
        # times too large and nothing else moved.
        count = _word_field(stmt.fields[1]) \
            if len(stmt.fields) > 1 and stmt.fields[1].strip() else 0
        chain_addr = _word_field(stmt.fields[2]) \
            if len(stmt.fields) > 2 and stmt.fields[2].strip() else 0
        word = (((addr & 0x3FFFF) << 46)
                | ((chain & 1) << 38) | ((multiple & 1) << 37)
                | ((skip & 1) << 36)
                | ((count & 0x3FFFF) << 18)
                | (chain_addr & 0x3FFFF))
        image.deposit_full(loc, word)
        return

    if op == 'INDMK':
        # "INDMK, A, B, C, D,......." -- C28-6129 printed p.19.  Each
        # field NAMES A BIT of the word, in IBM numbering (bit 0 is the
        # most significant), and the word is those bits set and nothing
        # else.  "These integers may also be specified symbolically if
        # desired.  A sample usage is the creation of an indicator
        # mask, using the mnemonics for the desired bits in the address
        # field of the INDMK, e.g., INDMK, $ZM, $EXE, $IF."
        #
        # A BIT NAMED TWICE IS AN ERROR, and it is STRAP's own: the
        # same document's diagnostic 121 is "BIT ADDRESSED TWICE IN LVS
        # OR INDMK", glossed "A bit has been addressed more than once
        # in the address field of the LVS or the INDMK instruction."
        # Silently OR-ing a repeat would hide exactly what IBM's
        # assembler refused to hide.
        #
        # WITNESS: MCP printed p.103 line 53, "S IPL IN INDMK,4", which
        # the listing prints as "020000.00 00  000000.00 00" -- bit 4
        # of 64, i.e. 1 << 59, and nothing else set.
        word = 0
        seen = {}
        for i, f in enumerate(stmt.fields):
            if not f.strip():
                continue
            fld = f.strip()
            # >>> AN INDICATOR MNEMONIC NAMES A BIT, NOT AN ADDRESS. <<<
            # C28-6129 printed p.19's own example is "INDMK, $ZM, $EXE,
            # $IF", so a $-prefixed indicator name is the documented way
            # to write an indicator mask -- which is what INDMK is FOR.
            # eval_expr cannot be used for it: it resolves $IF to the
            # BIT ADDRESS word 11 bit 21 = 725 (see the INDICATOR_BITS
            # branch there), and 725 is not a bit of a word.  The mask
            # wants the indicator NUMBER, 21.
            #
            # WITNESS: MCP printed p.116 line 28 is "INDMK,$IF" and the
            # listing prints 000000.04 00 000000.00 00 -- bits 18-23 of
            # the first half word are 0o04, i.e. bit 21 alone.
            #
            # "$CPU" is NOT one: it is word 6 (opcodes.INDICATOR_SYMBOLS),
            # so it falls to eval_expr, gives 384, and fails loud below.
            # The indicator's $ name is $CPUS.
            if fld.startswith('$') and fld[1:].upper() in INDICATOR_SYMBOLS:
                bit = INDICATOR_SYMBOLS[fld[1:].upper()]
            else:
                bit = eval_expr(fld, symtab, loc, lineno=stmt.lineno)
            if not 0 <= bit <= 63:
                raise AssemblerError(
                    f"INDMK bit {bit} is outside a word's bits 0-63 "
                    f"(C28-6129 printed p.19)", stmt.lineno)
            if bit in seen:
                raise AssemblerError(
                    f"INDMK addresses bit {bit} twice (fields {seen[bit]} "
                    f"and {i}) -- STRAP diagnostic 121, 'BIT ADDRESSED "
                    f"TWICE IN LVS OR INDMK'", stmt.lineno)
            seen[bit] = i
            word |= 1 << (63 - bit)      # IBM bit 0 is the MSB
        image.deposit_full(loc, word)
        return

    if op == 'XW':
        # "XW, VALUE, COUNT, REFILL, FLAG" (C22-6531). VALUE is a
        # sign-magnitude 25-bit field like VF's (raw bit-count units,
        # no shift) -- it holds the index register's bit-address addr
        # field (StretchTypes.bsv IndexWord.addr, Bit#(24), IBM bits
        # 0-23). COUNT is 18-bit unsigned, same units as written. But
        # REFILL (IndexWord.refill, Bit#(18), IBM bits 46-63) is a
        # *word* address -- it feeds st.readWord(refill) directly
        # (StretchExecute.bsv's maybeRefill and BranchOrMisc's R/RCZ),
        # and WordAddr is Bit#(18) full-word units, NOT the bit-count
        # units every other address-like operand in this assembler
        # uses. A label operand here (the common case: self-refill to
        # a control word like CTLWD) evaluates to a bit address like
        # every other symbol, so it must be shifted right 6 bits (same
        # bit-count -> word-address conversion as the A18 field in
        # emit_fp_instruction, see the ">> 6" there) before packing --
        # WITHOUT the shift this silently refills from the wrong word
        # (usually word 0) with no error. Found by advisor review: the
        # only test that exercises XW's refill (figure7_progressive_
        # indexing.strap) never reads a record past the refill point,
        # so this bug produced a passing test before being caught.
        # >>> A NULL VALUE FIELD IS A ZERO, and MCP printed p.46 is
        # where it first mattered.  Lines 16-21 are six index words
        # written "Q SAV1  XW," -- and line 20 "XW" with no comma at
        # all -- six storage slots a routine saves its registers into,
        # whose contents before it runs are nothing.  C22-6531 printed
        # p.7: "the instruction is compiled as if the missing fields
        # contained zeros ... A null field is always compiled as a
        # zero."  The listing prints all six as
        # "000000.00+ 000 000000 000000".
        #
        # This used to raise "XW needs at least a VALUE field", which
        # is the right instinct for a typo and the wrong answer for
        # the manual's own rule.
        if not stmt.fields or not stmt.fields[0].strip():
            stmt = Statement(stmt.lineno, stmt.name, stmt.op, stmt.mods,
                             ['0'], stmt.entry, stmt.pents)
            stmt.addr = loc
        val = eval_expr(_strip_index(stmt.fields[0], image, stmt.lineno),
                        symtab, loc, lineno=stmt.lineno)
        sign = 1 if val < 0 else 0
        mag = abs(val) & 0xFFFFFF
        # COUNT is an 18-bit field of WORDS, and it takes exactly the
        # same "integer counts words, word.bit address scales >>6"
        # rule the REFILL field below does and that CW's count already
        # does (C22-6531 printed p.12).  I-Box 4 p.192's "BIT59
        # XW,0,0,16" and MCP printed p.13 line 35's "XW SR XW,0.0,29,
        # XW IND" both write a bare integer and get it unchanged; MCP
        # printed p.13 line 36's "XW IND XW,X IPLK+33.0,20.0" writes
        # the SAME NUMBER in word.bit form and the listing prints
        # count 000024, i.e. twenty -- not twenty words' worth of
        # bits.  Without the conversion that row came out 0002400,
        # sixty-four times too large, in the same shape as the CW
        # count bug of 2026-10-17.
        count = eval_addr_field(stmt.fields[1], symtab, loc, 'S18CF',
                                lineno=stmt.lineno) & 0x3FFFF \
            if len(stmt.fields) >= 2 and stmt.fields[1].strip() else 0
        # REFILL is an 18-bit WORD-address field: a label's bit count
        # scales >>6, a bare integer counts words (I-Box 4 p.192's
        # "BIT59 XW,0,0,16" prints refill 000000.00 10 = word 16).
        refill = eval_addr_field(stmt.fields[2], symtab, loc, 'S18RF', lineno=stmt.lineno) & 0x3FFFF \
            if len(stmt.fields) >= 3 and stmt.fields[2].strip() else 0
        # XW's FOURTH OPERAND IS THREE BITS, IBM 25-27 -- the index
        # flag plus the two spare bits -- not one.  This read `& 0x1`
        # and `<< 38` until 2026-09-23, so ",4" and ",2" both encoded
        # as ZERO and ",1" set the FLAG (IBM 25) instead of the second
        # spare bit (IBM 27).
        #
        # THE ORACLE IS jb_ax5b p.114's OWN BIT TABLE, three adjacent
        # rows that can only be read one way:
        #     BIT25  XW,0,0,0,4  ->  0.00 40   IBM bit 25
        #     BIT26  XW,0,0,0,2  ->  0.00 20   IBM bit 26
        #     BIT27  XW,0,0,0,1  ->  0.00 10   IBM bit 27
        # and p.84's "XW,$+1.07,(8)300000,(8)014000,4" prints its flag
        # bit set, which `& 0x1` turned off.
        #
        # BSV 36-38 is IBM 25-27 (63 - 27 = 36).  Only one program used
        # a non-zero fourth operand before this fix --
        # op_ad_indicators.strap's WOTHER, whose contents are never
        # inspected (it is the operand of an out-of-scope LVE).
        flagbits = eval_expr(stmt.fields[3], symtab, loc, lineno=stmt.lineno) & 0x7 \
            if len(stmt.fields) >= 4 and stmt.fields[3].strip() else 0
        packed = (mag << 40) | (sign << 39) | (flagbits << 36) | (count << 18) | refill
        image.deposit_full(loc, packed)
        return

    if op == 'END':
        return  # end_pc is set by the caller (assemble()), not here.

    # -- Instructions --------------------------------------------------
    if op == 'SIC':
        if len(stmt.fields) != 1:
            raise AssemblerError("SIC takes exactly one address field", stmt.lineno)
        base, paren = split_field_trailing_paren(stmt.fields[0])
        target_bits = eval_expr(base, symtab, loc, lineno=stmt.lineno)
        idx = eval_index(paren, symtab, stmt.lineno)
        image.deposit_half(loc // 32, enc_sic(target_bits, idx))
        return

    if op in UNCOND_BRANCH_CODES or op in MISC_CODES:
        if op == 'NOP' and not stmt.fields:
            stmt.fields = ['']  # bare "NOP" (docs/ja_ax1a_ibox-1.pdf p.50, 005433.00)
        if len(stmt.fields) != 1:
            raise AssemblerError(f"{op} takes exactly one address field", stmt.lineno)
        base, paren = split_field_trailing_paren(stmt.fields[0])
        # An empty address field ("NOP," -- the form the I-Box listings
        # use for a NOP placeholder, docs/jb_ax4b_ibox-4.pdf p.155/159,
        # printed as 0.30 00, i.e. address 0) compiles as address 0,
        # same as the listing's own explicit "NOP,0." form.
        # 19-bit half-word-address field: bit-address terms >>5, bare
        # integers as half-words (C22-6531 p.11) -- see eval_addr_field.
        addr19 = 0 if not base.strip() else \
            eval_addr_field(base, symtab, loc, 'S19IA', lineno=stmt.lineno) & 0x7FFFF
        idx = eval_index(paren, symtab, stmt.lineno)
        if op in UNCOND_BRANCH_CODES:
            image.deposit_half(loc // 32, enc_branch_or_misc(addr19, UNCOND_BRANCH_CODES[op], False, idx))
        else:
            image.deposit_half(loc // 32, enc_branch_or_misc(addr19, MISC_CODES[op], True, idx))
        return

    if op in DIR_INDEX_CODES:
        if len(stmt.fields) != 2:
            raise AssemblerError(f"{op} takes J and address fields", stmt.lineno)
        j = eval_reg(stmt.fields[0], symtab, stmt.lineno)
        base, paren = split_field_trailing_paren(stmt.fields[1])
        # LX/SX address full words ("bits 0-17 of the effective
        # address", p.24), so a bare integer counts words; every other
        # direct index op addresses a half-word (bits 0-18).
        addr19 = eval_addr_field(base, symtab, loc,
                                 'S18X' if op in ('LX', 'SX') else 'S19IA',
                                 lineno=stmt.lineno) & 0x7FFFF
        idx = eval_index(paren, symtab, stmt.lineno)
        image.deposit_half(loc // 32, enc_dir_index(addr19, j, DIR_INDEX_CODES[op], idx))
        return

    if op == 'LVS':
        # LOAD VALUE WITH SUM -- the one instruction whose address
        # field is not an address.  Reference Manual printed p.28
        # ("Multiple Indexing"): bits 0-15 of the address part select
        # which of X0-X15 take part, bit n for Xn, and bits 16-18 are
        # ignored.  The destination is J; there is no I field.
        #
        # THE MANUAL'S OWN PROSE SAYS "Bits 16-19 ... are ignored",
        # which cannot be right: bit 19 is the high bit of J in the
        # same page's format diagram and in X22-6533's IMMEDIATE INDEX
        # ARITHMETIC row, both of which end ADDRESS at 18.  Figure and
        # pocket card agree against the sentence, so 16-18 is what is
        # implemented and the discrepancy is recorded here rather than
        # smoothed over.
        #
        # IBM bit n of a 19-bit field has weight 2^(18-n), so the
        # assembled field is the mask shifted left three.  MCP's two
        # instances both decode under exactly this rule:
        #   p.4  line 23  LVS,$1,$12,$14      -> 64 + 16     = 80
        #   p.15 line 17  LVS,$9,$12,$11,$14  -> 128 + 64 + 16 = 208
        if len(stmt.fields) < 2:
            raise AssemblerError(
                "LVS takes a destination index and at least one "
                "participating index", stmt.lineno)
        j = eval_reg(stmt.fields[0], symtab, stmt.lineno)
        mask19 = 0
        for field in stmt.fields[1:]:
            n = eval_reg(field, symtab, stmt.lineno)
            mask19 |= 1 << (18 - n)
        image.deposit_half(loc // 32, enc_imm_index(mask19, j, IMM_INDEX_CODES['LVS']))
        return

    if op in IMM_INDEX_CODES:
        if len(stmt.fields) != 2:
            raise AssemblerError(f"{op} takes J and immediate fields", stmt.lineno)
        j = eval_reg(stmt.fields[0], symtab, stmt.lineno)
        if op in IMM_INDEX_COUNT_OPS:
            # Count/refill immediates: "bits 0-17 of the address part"
            # (Reference Manual p.25) -- an 18-bit integer in the TOP
            # 18 bits of the 19-bit field. I-Box 1's "LCI,$X1,4" prints
            # as 4.03 02 (docs/ja_ax1a_ibox-1.pdf p.50): 4 in bits 0-17.
            # A LABEL operand is a WORD address, not a bit count.
            # jb_ax5b p.86's "C+I,$X1,I60DMP" prints "23301.03 00" --
            # I60DMP's WORD, 023301, sitting in bits 0-17 -- and
            # eval_expr returns its BIT address, which wrapped.
            # eval_addr_field with shift 6 is what XW's refill field
            # already uses for the same reason: "a label's bit count
            # scales >>6, a bare integer counts words", so LCI,$X1,18
            # is unchanged.
            n = eval_addr_field(stmt.fields[1], symtab, loc, 'SIMC',
                                lineno=stmt.lineno)
            imm19 = (n & 0x3FFFF) << 1
        else:
            # Value immediates: the field is bits 0-18 of a bit address
            # (p.25: "bits 0-18 of the value field ... bits 19-24 set to
            # zero"), so a bit-address term is scaled >>5 like any other
            # 19-bit address field, while a bare integer is inserted as
            # an integer into the field (C22-6531 p.11), i.e. "LVI,$1,100"
            # yields value 100<<5 = 50.0. The DCP listing's
            # "V-I,$X15,1.0" -> 1.37 0D (1.0 = field 2) is the check.
            imm19 = eval_addr_field(stmt.fields[1], symtab, loc, 'SIM19', lineno=stmt.lineno) & 0x7FFFF
        image.deposit_half(loc // 32, enc_imm_index(imm19, j, IMM_INDEX_CODES[op]))
        return

    if op in CB_CODES:
        # Format 5: OP,J,B19(K). Full mnemonic table -- see opcodes.py
        # CB_CODES for the mnemonic grammar and its sourcing.
        if len(stmt.fields) != 2:
            raise AssemblerError(f"{op} takes J and branch-address fields", stmt.lineno)
        j = eval_reg(stmt.fields[0], symtab, stmt.lineno)
        base, paren = split_field_trailing_paren(stmt.fields[1])
        addr19 = eval_addr_field(base, symtab, loc, 'S19KF', lineno=stmt.lineno) & 0x7FFFF
        idx = eval_index(paren, symtab, stmt.lineno) & 0x1
        v, refill, bz = CB_CODES[op]
        image.deposit_half(loc // 32, enc_count_branch(addr19, j, v, refill, bz, idx))
        return

    bi = classify_branch_indicator(op)
    if bi is not None:
        indnum, clear, branchOn = bi
        if len(stmt.fields) != 1:
            raise AssemblerError(f"{op} takes exactly one address field", stmt.lineno)
        base, paren = split_field_trailing_paren(stmt.fields[0])
        addr19 = eval_addr_field(base, symtab, loc, 'S19KF', lineno=stmt.lineno) & 0x7FFFF
        idx = eval_index(paren, symtab, stmt.lineno) & 0x1
        image.deposit_half(loc // 32, enc_branch_ind(addr19, indnum, clear, branchOn, idx))
        return

    if op in TRANSMIT_CODES:
        # TRANSMIT / SWAP, Strap Format "OP, J, A1(I1), A2(I2)"
        # (X22-6533 pocket card, pcard-1's TRANSMIT heading).  A1 is a
        # BIT address, so its base is evaluated to raw bits (>>0, like
        # SIC's and BRANCH ON BIT's B); A2 is a HALF-WORD address
        # (bit-address terms >>5, like BRANCH ON BIT's A).
        if len(stmt.fields) != 3:
            raise AssemblerError(
                f"{op} takes J, A1(I1) and A2(I2) fields "
                "(pocket card: OP, J, A1(I1), A2(I2))", stmt.lineno)
        # >>> J IS A REGISTER NUMBER, SO IT MAY BE WRITTEN "$12". <<<
        # MCP printed p.124 line 40 is "T,$12,S LR PP,S TLR" and
        # eval_expr turned the "$12" into X12's BIT ADDRESS, 1792,
        # which the four-bit check then rightly refused.  eval_reg is
        # what the other J fields in this file already use -- see the
        # count-branch and branch-on-indicator paths above -- and it
        # takes a bare number too, so "T,12,..." still works.  The
        # page is the witness: both spellings compile to
        # 215266.00 80 215230.30 20, which is what line 40 prints.
        # J MAY CARRY FIELD ARITHMETIC, "T, N/4, ...": its INSERT routine
        # is STJFLD, "J field for transmit and swap instructions"
        # (C22-6729 printed p.144), which strap2 fills with (bit part
        # >> 6) + integer part, and so does eval_reg for a field with
        # arithmetic or a mixed SYN (G3, docs/source_audit.md).
        j = eval_reg(stmt.fields[0], symtab, stmt.lineno)
        # J is FOUR bits (51-54).  With the immediate-count modifier it
        # IS the count, so a count that does not fit has to be refused
        # rather than truncated -- every numeric field this project has
        # silently truncated has cost a session (see docs/NEXT.md's
        # trap list).
        if not 0 <= j <= 15:
            raise AssemblerError(
                f"{op}'s J field is 4 bits (pocket card, bits 51-54); "
                f"{j} does not fit", stmt.lineno)
        a1base, a1paren = split_field_trailing_paren(stmt.fields[1])
        a2base, a2paren = split_field_trailing_paren(stmt.fields[2])
        bitaddr24 = eval_addr_field(a1base, symtab, loc, 'STTI', lineno=stmt.lineno) & 0xFFFFFF
        i1 = eval_index(a1paren, symtab, stmt.lineno) & 0xF
        addr19 = eval_addr_field(a2base, symtab, loc, 'STT19A', lineno=stmt.lineno) & 0x7FFFF
        i2 = eval_index(a2paren, symtab, stmt.lineno) & 0xF
        backward, immCount, swap = TRANSMIT_CODES[op]
        image.deposit_word_instr(loc, enc_transmit(bitaddr24, i1, addr19, j,
                                                   backward, immCount, swap, i2))
        return

    if op in BB_CODES:
        # BRANCH ON BIT, Strap Format "OP,B,(I),A(K)" (X22-6533 pocket
        # card): field 0 is the BIT address B with an optional 4-bit
        # index I; field 1 is the branch address A with the optional
        # X1-only flag K (like CB's K). B is a bit address, so its base
        # is evaluated to raw bits (>>0, same as SIC's address); A is a
        # half-word branch address (bit-address terms >>5).
        if len(stmt.fields) != 2:
            raise AssemblerError(f"{op} takes B (bit address) and A "
                                 "(branch address) fields", stmt.lineno)
        bbase, bparen = split_field_trailing_paren(stmt.fields[0])
        abase, aparen = split_field_trailing_paren(stmt.fields[1])
        bitaddr24 = eval_expr(bbase, symtab, loc, lineno=stmt.lineno) & 0xFFFFFF
        i1 = eval_index(bparen, symtab, stmt.lineno) & 0xF
        addr19 = eval_addr_field(abase, symtab, loc, 'S19BBK', lineno=stmt.lineno) & 0x7FFFF
        idx1 = eval_index(aparen, symtab, stmt.lineno) & 0x1
        mod2, cond1 = BB_CODES[op]
        image.deposit_word_instr(loc, enc_branch_on_bit(bitaddr24, i1, addr19,
                                                  mod2, cond1, idx1))
        return

    if op in IO_BASE_OPS or op in IO_OP or op in IO_FUNCTION_OPS:
        # "OP1(OP2), C(I1), A(I2)" (X22-6533 pocket card "INPUT-OUTPUT
        # OPERATIONS"): OP2, if present, must be SEOP; C is the channel
        # address, A is the second effective address -- a control-word
        # address for RD/W/CCW, ignored for REL, but for CTL/LOC a raw
        # code (a control-function code or a unit selection address,
        # p.111: "control information which is decoded by the external
        # unit (CONTROL)... a selection address (LOCATE)") -- NOT a
        # core-storage address at all. See StretchIO.bsv's "CONTROL
        # FUNCTIONS" for what this implementation does with it.
        #
        # UNITS -- C is a plain, UNCONVERTED address field, exactly
        # like any other non-immediate address field in this assembler
        # (see the module docstring's "general... bare integer" note):
        # this codebase does not guess a subfield-aware scaling it
        # hasn't verified, and the channel-address field is a genuinely
        # unusual case -- the Reference Manual (p.111) puts the 7-bit
        # channel number at IBM bits 12-18 of this 24-bit field, NOT at
        # its low-order bits, so a literal channel number N is NOT the
        # right operand value; N<<5 is (confirmed independently by
        # direct bit-position derivation and by advisor review). For
        # RD/W/CCW/REL, A is converted from this assembler's bit-count
        # units to a WORD address the same way XW's REFILL field and
        # the FP A18 field already are (>> 6) -- a repeat of an
        # already-verified pattern. For CTL/LOC, A is a raw code, not
        # an address of anything, so it gets NO conversion at all --
        # the same "bare integer used as-is" treatment as C, and a
        # genuinely different case from RD/W/CCW/REL's A, caught only
        # once CTL had a real behavior (tape CONTROL functions) to
        # test the conversion against.
        seop_mod = bool(stmt.mods) and stmt.mods[0].strip().upper() == 'SEOP'
        # An I-O FUNCTION pseudo-operation names its own control code,
        # so it IS a CONTROL whose second field this assembler supplies
        # and the source never writes.  Rewriting it here rather than
        # in a branch of its own keeps one code path for the whole
        # family: the channel operand, the (SEOP) modifier and the
        # "raw code, no unit conversion" rule below are the same ones
        # CTL already has, and a second path would have to repeat all
        # three.
        fields = stmt.fields
        if op in IO_FUNCTION_OPS:
            if len(fields) != 1:
                raise AssemblerError(
                    f"{op} names its own control code and takes only the "
                    f"channel field", stmt.lineno)
            fields = [fields[0], str(IO_FUNCTION_OPS[op])]
            op = 'CTL'
        # RELEASE's second effective address is "not used; ignored"
        # (Reference Manual p.111, quoted in docs/exchange_and_io.md),
        # so it is the one I-O mnemonic a program may write with a
        # channel and nothing else -- MCP does, three times on printed
        # pp.3-4 ("REL(SEOP),0.0($15)"), and the listing prints 000000
        # in the field.  Supplying the zero here is what the real
        # assembler must have done; requiring the operand would make
        # the historical source unassemblable.
        if op == 'REL' and len(fields) == 1:
            fields = [fields[0], '0']
        lookup = (op + 'SEOP') if (seop_mod and op in IO_BASE_OPS) else op
        if lookup not in IO_OP:
            raise AssemblerError(
                f"unrecognized I-O mnemonic/modifier combination "
                f"{stmt.op!r}{stmt.mods!r}", stmt.lineno)
        if len(fields) != 2:
            raise AssemblerError(f"{op} takes channel and address fields", stmt.lineno)
        base1, paren1 = split_field_trailing_paren(fields[0])
        chan_bits = eval_expr(base1, symtab, loc, lineno=stmt.lineno)
        i1 = eval_index(paren1, symtab, stmt.lineno)
        base2, paren2 = split_field_trailing_paren(fields[1])
        addr2_bits = eval_expr(base2, symtab, loc, lineno=stmt.lineno) if base2.strip() else 0
        i2 = eval_index(paren2, symtab, stmt.lineno)
        addr24 = chan_bits & 0xFFFFFF
        is_code_field = lookup in ('CTL', 'CTLSEOP', 'LOC', 'LOCSEOP')
        # A CONTROL CODE WRITTEN AS AN ADDRESS IS STILL WORD-GRANULAR.
        # CTL/LOC's A is a raw code and NOT a core-storage address
        # (Reference Manual printed p.111, and the >>6 was removed from
        # this field once CTL had real tape behaviour to test against)
        # -- so an INTEGER operand is used exactly as written, which is
        # what decks/io_tape.strap's "CTL, 0($1), 126" relies on and
        # what this branch has always done.
        #
        # But MCP writes the same codes in STRAP's ADDRESS form, with a
        # trailing dot, and the listing shows the WORD number landing in
        # the field:
        #     printed p.154 l.8   46.        -> 000056   (0o56, "Erase
        #                                       Long Gap", RefMan p.132)
        #     printed p.155 l.18  (8)176.    -> 000176   (= 126, the
        #                                       code io_tape writes bare)
        #     printed p.156 l.14  (8)117.    -> 000117
        # The tokenizer already separates the two: "(8)176." is a
        # bitaddr of WORD 126 and "(8)176" and "126" are both the
        # integer 126.  Converting only the address-written form leaves
        # every bare code in the corpus bit-identical -- which is the
        # whole reason this is safe to do and the earlier blanket
        # conversion was not.
        if is_code_field and _written_as_bit_address(base2, stmt.lineno):
            addr18 = (addr2_bits >> 6) & 0x3FFFF
        elif is_code_field:
            addr18 = addr2_bits & 0x3FFFF
        else:
            addr18 = (addr2_bits >> 6) & 0x3FFFF
        image.deposit_word_instr(loc, enc_io(addr24, i1, addr18, IO_OP[lookup], i2))
        return

    kind, base_op, invert, immediate, p_progressive, dds_mods, conn = classify_vfl_or_fp(stmt)
    if kind == 'CONN':
        suffix_name, conn_value = conn
        # A BARE VFL STATEMENT TAKES ITS OPERAND SYMBOL'S dds --
        # C22-6531 printed p.31, see inherited_dds().
        dds_text = (dds_mods[0] if dds_mods and dds_mods[0].strip()
                    else inherited_dds(stmt, symtab))
        # >>> A FLOATING SYMBOL UNDER A CONNECTIVE: ONE WITNESS. <<<
        # C22-6531 PDF p.10 (C28-6129 the same): for N or U, "field
        # length and byte size not appropriate", and where description
        # and operation are "not mutually consistent ... the operation
        # overrules".  Neither manual says what is then COMPILED.  MCP
        # printed p.267 line 1, "CM0000,YC1DB-2.0" with printed p.268
        # line 8's "YC1DB DR(N),(13)", prints 000400.00: length 0 (64)
        # and BYTE SIZE 4, with no error flag.  That one row is the
        # whole evidence for the 4 (2026-11-05, the only connective in
        # pp.99-281 that inherits N or U); a second print that differs
        # overturns it.  check_instruction_label_dds pins it.
        if (not (dds_mods and dds_mods[0].strip()) and dds_text
                and _FLOAT_DDS.match(dds_text)):
            dds_text = 'BU,,4'
        # No dds at all: (BU, 64, 8), or (BU, 24, 8) for an immediate
        # (C28-6129 printed p.7 case 2; C22-6729 p.140 Box 5 rule 3).
        mode, length_expr, bs_expr = (('BU', '24' if immediate else None, None)
                                      if not dds_text
                                      else parse_dds(dds_text, stmt.lineno))
        if mode not in MODE_BITS:
            raise AssemblerError(f"unknown VFL mode {mode!r}", stmt.lineno)
        length_field = 0 if length_expr is None else eval_expr(length_expr, symtab, 0, lineno=stmt.lineno) & 0x3F
        bs_field = (MODE_DEFAULT_BS[mode] if bs_expr is None
                    else eval_expr(bs_expr, symtab, 0, lineno=stmt.lineno)) & 0x7

        # >>> A CONNECTIVE MAY CARRY NO ADDRESS FIELD AT ALL. <<<
        # MCP printed p.136 lines 19 and 23 print "C1111(BU,1)" and
        # nothing after it -- no operand, no comma -- and the listing
        # compiles 000000.00 80  001000.36 70: address zero, index
        # zero.  C22-6531 printed p.7 is the rule this file already
        # quotes for DR, VF and an omitted address before an index:
        # "the instruction is compiled as if the missing fields
        # contained zeros ... A NULL FIELD IS ALWAYS COMPILED AS A
        # ZERO."
        #
        # This was an AssemblerError, so it stopped the WHOLE deck and
        # the page could check nothing -- which is why printed p.136
        # had to substitute "C1111(BU,1),0.0" to get its other 53 rows
        # verified.
        # >>> AND THE FIELDS AFTER IT SURVIVE. <<<  This rewrite first
        # replaced the WHOLE list with ['0.0'], which silently threw
        # away the OFFSET field of "C1111(BU,3),,9" -- printed p.155
        # line 32, which compiles 003004.76 70 and came out 003000.36
        # 70.  Measured: ",,9" and ",,11" produced the SAME word, so
        # the offset was dropped rather than misread, and no
        # diagnostic was emitted.
        #
        # The half of C22-6531 printed p.7 quoted above is not the
        # half that matters here.  The sentence continues: "A MAJOR
        # FIELD MAY BE NULL, EVEN THOUGH OTHER NON-NULL FIELDS FOLLOW
        # IT.  Such is the case if nothing but the comma denoting the
        # field termination is written."  That is this statement
        # exactly -- a null address written as a bare comma, with a
        # live offset after it.
        if not stmt.fields or not stmt.fields[0].strip():
            stmt = Statement(stmt.lineno, stmt.name, stmt.op, stmt.mods,
                             ['0.0'] + list(stmt.fields[1:]),
                             stmt.raw, stmt.entry)
        base, paren = split_field_trailing_paren(stmt.fields[0])
        if immediate:
            # THE OPERAND FIELD'S UNIT IS NOT ONE BIT.  Reference
            # Manual p.56: a VFL-immediate operand is "the leftmost
            # bits of the effective address", so the operand occupies
            # A24's TOP `length` bits and one unit of the operand is
            # 2**(24-length) in A24 terms.  C22-6531 p.11 then says a
            # bit-address term is converted to the field's units while
            # a plain integer "adds into the low-order position of the
            # field" -- so both forms have to be evaluated in operand
            # units and packed by encode_vfl_immediate, not evaluated
            # as a raw bit count.
            #
            # Both readings of MCP printed p.18 line 34 agree on this.
            # "LFI(BU,18),8.0" prints an address field of 000010.00 =
            # 512, whose top 18 bits are 512>>6 = 8 -- and 8 is what
            # the code means: line 35 subtracts the units remaining
            # from it and line 37 stores the difference in FOUR bits,
            # which 512 would not fit.  Evaluating "8.0" as 512 and
            # packing that gives 32768, i.e. 002000.00, and the page
            # says otherwise.
            #
            # C22-6578 Problem 2.2 Method 2's "LI(BU,7), 127" is
            # unchanged by this: a plain integer passes through
            # eval_addr_field untouched and still packs to 127<<17.
            actual_len = 64 if length_field == 0 else length_field
            # >>> AN ADDRESS OPERAND IS DEPOSITED WHOLE; ONLY A LITERAL
            # IS PACKED BY LENGTH. <<<  Reference Manual printed p.56,
            # already quoted in encode_vfl_immediate: "the effective
            # address itself is used as the operand.  The field length
            # specifies the number of bits in the field starting with
            # the LEFTMOST bit of the effective address."  So for an
            # ADDRESS the whole 24-bit effective address goes in and
            # the HARDWARE takes the leftmost L bits; the assembler
            # must not pre-truncate it.
            #
            # Dividing by 2^(24-L) first loses the low bits whenever L
            # is small, and MCP printed p.186 catches it by writing
            # ONE immediate at TWO lengths:
            #     line 43  CI0111(BU,16),(8)300600.  -> 300600.00  OK
            #     line 47  CI0111(BU,8), (8)300600.  -> 300000.00  WRONG
            # the page prints 300600.00 for both.  At L=16 the shift
            # of 8 is exact and the bug is invisible; at L=8 it is not.
            # Gated on the operand's SPELLING, the same distinction
            # that governs a register field and a CTL control code, so
            # a plain integer still packs left-justified (127 -> 127<<17).
            if _written_as_bit_address(base, stmt.lineno):
                addr24 = eval_expr(base, symtab, loc,
                                   lineno=stmt.lineno) & 0xFFFFFF
            else:
                if actual_len <= 24:
                    raw_val = eval_addr_field(base, symtab, loc,
                                              ('SIMAD', actual_len),
                                              lineno=stmt.lineno)
                else:
                    raw_val = eval_expr(base, symtab, loc, lineno=stmt.lineno)
                addr24 = encode_vfl_immediate(raw_val, length_field,
                                              stmt.lineno)
        else:
            addr24 = eval_expr(base, symtab, loc, lineno=stmt.lineno) & 0xFFFFFF
        i1 = eval_index(paren, symtab, stmt.lineno)

        offset, i2 = 0, 0
        if len(stmt.fields) >= 2 and stmt.fields[1].strip():
            base2, paren2 = split_field_trailing_paren(stmt.fields[1])
            offset = eval_expr(base2, symtab, loc, lineno=stmt.lineno) & 0x7F
            i2 = eval_index(paren2, symtab, stmt.lineno)

        p = p_progressive if p_progressive is not None else (4 if immediate else 0)
        suffix = CONNECTIVE_SUFFIX[suffix_name]
        image.deposit_word_instr(loc, enc_connective(addr24, i1, p, length_field, bs_field,
                                                offset, conn_value, suffix, i2))
        return

    if kind == 'VFL':
        # A BARE VFL STATEMENT TAKES ITS OPERAND SYMBOL'S dds --
        # C22-6531 printed p.31, see inherited_dds().
        dds_text = (dds_mods[0] if dds_mods and dds_mods[0].strip()
                    else inherited_dds(stmt, symtab))
        # A floating symbol under an arithmetic VFL op has NO witness
        # yet (the connective case above has one), so it is refused
        # by name rather than guessed.
        if (not (dds_mods and dds_mods[0].strip()) and dds_text
                and _FLOAT_DDS.match(dds_text)):
            raise AssemblerError(
                f"VFL operation on a symbol defined ({dds_text}): what "
                f"STRAP compiles is not in C22-6531/C28-6129 and no MCP "
                f"row witnesses it yet; write the dds out", stmt.lineno)
        # No dds at all: (BU, 64, 8), or (BU, 24, 8) for an immediate
        # (C28-6129 printed p.7 case 2; C22-6729 p.140 Box 5 rule 3).
        mode, length_expr, bs_expr = (('BU', '24' if immediate else None, None)
                                      if not dds_text
                                      else parse_dds(dds_text, stmt.lineno))
        if mode not in MODE_BITS:
            raise AssemblerError(f"unknown VFL mode {mode!r}", stmt.lineno)
        unsign, decimal = MODE_BITS[mode]
        length_field = 0 if length_expr is None else eval_expr(length_expr, symtab, 0, lineno=stmt.lineno) & 0x3F
        bs_field = (MODE_DEFAULT_BS[mode] if bs_expr is None
                    else eval_expr(bs_expr, symtab, 0, lineno=stmt.lineno)) & 0x7

        # A NULL ADDRESS FIELD IS LEGAL.  C28-6129 printed p.4 (PDF
        # p.8): "A major field may be null even if other non-null
        # fields follow", and its right-to-left drop-out of a VFL
        # statement ends at "OP (dds), A".  MCP printed p.357 line 44
        # prints CV(BU,48) with no address at all as address 000000.00
        # -- a null address compiles zero.
        if not stmt.fields or not stmt.fields[0].strip():
            stmt.fields = ["0"] + list(stmt.fields[1:])
        base, paren = split_field_trailing_paren(stmt.fields[0])
        if immediate:
            # THE OPERAND FIELD'S UNIT IS NOT ONE BIT.  Reference
            # Manual p.56: a VFL-immediate operand is "the leftmost
            # bits of the effective address", so the operand occupies
            # A24's TOP `length` bits and one unit of the operand is
            # 2**(24-length) in A24 terms.  C22-6531 p.11 then says a
            # bit-address term is converted to the field's units while
            # a plain integer "adds into the low-order position of the
            # field" -- so both forms have to be evaluated in operand
            # units and packed by encode_vfl_immediate, not evaluated
            # as a raw bit count.
            #
            # Both readings of MCP printed p.18 line 34 agree on this.
            # "LFI(BU,18),8.0" prints an address field of 000010.00 =
            # 512, whose top 18 bits are 512>>6 = 8 -- and 8 is what
            # the code means: line 35 subtracts the units remaining
            # from it and line 37 stores the difference in FOUR bits,
            # which 512 would not fit.  Evaluating "8.0" as 512 and
            # packing that gives 32768, i.e. 002000.00, and the page
            # says otherwise.
            #
            # C22-6578 Problem 2.2 Method 2's "LI(BU,7), 127" is
            # unchanged by this: a plain integer passes through
            # eval_addr_field untouched and still packs to 127<<17.
            actual_len = 64 if length_field == 0 else length_field
            # >>> AN ADDRESS OPERAND IS DEPOSITED WHOLE; ONLY A LITERAL
            # IS PACKED BY LENGTH. <<<  Reference Manual printed p.56,
            # already quoted in encode_vfl_immediate: "the effective
            # address itself is used as the operand.  The field length
            # specifies the number of bits in the field starting with
            # the LEFTMOST bit of the effective address."  So for an
            # ADDRESS the whole 24-bit effective address goes in and
            # the HARDWARE takes the leftmost L bits; the assembler
            # must not pre-truncate it.
            #
            # Dividing by 2^(24-L) first loses the low bits whenever L
            # is small, and MCP printed p.186 catches it by writing
            # ONE immediate at TWO lengths:
            #     line 43  CI0111(BU,16),(8)300600.  -> 300600.00  OK
            #     line 47  CI0111(BU,8), (8)300600.  -> 300000.00  WRONG
            # the page prints 300600.00 for both.  At L=16 the shift
            # of 8 is exact and the bug is invisible; at L=8 it is not.
            # Gated on the operand's SPELLING, the same distinction
            # that governs a register field and a CTL control code, so
            # a plain integer still packs left-justified (127 -> 127<<17).
            if _written_as_bit_address(base, stmt.lineno):
                addr24 = eval_expr(base, symtab, loc,
                                   lineno=stmt.lineno) & 0xFFFFFF
            else:
                if actual_len <= 24:
                    raw_val = eval_addr_field(base, symtab, loc,
                                              ('SIMAD', actual_len),
                                              lineno=stmt.lineno)
                else:
                    raw_val = eval_expr(base, symtab, loc, lineno=stmt.lineno)
                addr24 = encode_vfl_immediate(raw_val, length_field,
                                              stmt.lineno)
        else:
            addr24 = eval_expr(base, symtab, loc, lineno=stmt.lineno) & 0xFFFFFF
        i1 = eval_index(paren, symtab, stmt.lineno)

        offset, i2 = 0, 0
        if len(stmt.fields) >= 2 and stmt.fields[1].strip():
            base2, paren2 = split_field_trailing_paren(stmt.fields[1])
            offset = eval_expr(base2, symtab, loc, lineno=stmt.lineno) & 0x7F
            i2 = eval_index(paren2, symtab, stmt.lineno)

        p = p_progressive if p_progressive is not None else (4 if immediate else 0)
        code = VFL_INT_CODES[base_op]
        image.deposit_word_instr(loc, enc_vfl_full(addr24, i1, p, length_field, bs_field,
                                              offset, unsign, invert, decimal, code, i2))
        return

    if kind == 'FP':
        if not stmt.fields or not stmt.fields[0].strip():
            raise AssemblerError(f"{op} needs an address field", stmt.lineno)
        # C22-6531 p.9 case 3: with no explicit dds, a floating-point-
        # only op is normalized unless it's E+/E+I, which default to
        # unnormalized. absSign/invSign are not implemented (always 0)
        # -- see module docstring.
        if stmt.mods and stmt.mods[0].strip():
            fp_mode = stmt.mods[0].split(',')[0].strip().upper()
        else:
            # The default belongs to the FAMILY, so it is read off the
            # base with any sign modifier stripped.  C28-6129 printed
            # p.46 (PDF p.50) gives it for all four of E+I, E-I, E+AI,
            # E-AI: "The unnormalized mode is given unless overruled by
            # dds = (N)", and for E+, E-, E+A, E-A likewise.  Testing
            # base_op alone gave E-I the normalized default; MCP printed
            # p.356 line 42 prints E-I,48 as 014000.57 60 -- bit 18,
            # the unnormalized bit, set.
            _fam = (strip_fp_sign(base_op) or (base_op,))[0]
            fp_mode = 'U' if _fam in ('E+', 'E+I') else 'N'
        unnorm = 1 if fp_mode == 'U' else 0
        # Sign modifiers (N/A/NA suffix): A -> absSign, N -> invSign.
        fp_base, absSign, invSign = base_op, 0, 0
        sm = strip_fp_sign(base_op)
        if sm is not None:
            fp_base, absSign, invSign = sm
        # >>> A BARE "-" IS "+" WITH THE INVERT BIT, IN FLOATING POINT
        # TOO. <<<  classify_vfl_or_fp turns "-" into base "+" with
        # invert=1, and until 2026-11-15 only the VFL branch used it:
        # "-(N),X" assembled to exactly "+(N),X", wrong output and no
        # error.  C28-6129 Appendix C p.47 gives FP "- a-m -> a" beside
        # "+ a+m -> a", and the N modifier negates the storage operand,
        # so "-" is "+N" -- as M-, D-, F- and E- are their "+" forms
        # with N (strip_fp_sign, each measured on jb_af1c).  No listing
        # in the corpus prints a bare FP subtract, which is how it hid.
        # Found by tests/check_ibm_spellings.py's controls.
        invSign |= invert
        base, paren = split_field_trailing_paren(stmt.fields[0])
        idx = eval_index(paren, symtab, stmt.lineno)
        if fp_base in ("E+I", "SHF") and (base.strip()[:1] in "+-"
                                          or base.strip().isdigit()):
            # ADD IMMEDIATE TO EXPONENT takes its addend as a SIGNED
            # EXPONENT when written with an explicit sign, which is how
            # jb_af1c F213-X spells it ("E+I%U,+2047", "E+I%U,-1791").
            # Reference Manual p.102: "the addend is bits 0-11 of the
            # effective address".  Those twelve bits are an ordinary
            # exponent field -- EF, a ten-bit magnitude, then ES -- and
            # they sit in the 18-bit address field at bits 17, 16-7 and
            # 6.  An out-of-range magnitude keeps its LOW TEN BITS with
            # EF marking the overflow, the same representation
            # fpMakeExp stores and fpExpFull reads back (see
            # StretchFP.bsv); +2047 is therefore EF 1 with a magnitude
            # field of 1023, printed 777600, and -1791 is EF 1 with 767
            # and ES 1, printed 677700.  Verified against all five
            # immediates F213XA prints.
            #
            # A bare INTEGER is the same count.  C28-6129 printed p.33
            # (PDF p.37), the address-environment table, category 4:
            # "Signed 11-Bit Address ... of shift and Add Immediate to
            # Exponent instructions ... Integer counts number of bits in
            # shift or number of bits to be added to exponent of
            # floating point word" -- the leftmost 13 bits of the
            # 24-bit field are truncated, so the integer's unit bit is
            # address bit 10, exactly where the signed form above puts
            # it.  MCP printed p.356 line 42 prints E-I,48 as 014000.57
            # (48 << 7 in the word field) and p.357 line 29 prints
            # SHFR,4 as 001000.37; F212 prints SHFL(U),1 as 200.67.
            # SHF takes the same field (its direction is bit 11 under
            # the sign modifiers, Reference Manual p.102).
            #
            # A BIT ADDRESS (a period, or a symbol) stays an ordinary
            # effective address, which is how fp_exp_shift.strap writes
            # it ("E+I(N), 128.0" for +1) and how the F212 decks write
            # their shifts ("SHFL(U), 128.0").
            v = eval_expr(base.strip().lstrip("+"), symtab, loc, lineno=stmt.lineno)
            mag = abs(v)
            addr18 = (((1 if mag > 1023 else 0) << 17)
                      | ((mag & 0x3FF) << 7)
                      | ((1 if v < 0 else 0) << 6))
        else:
            # C22-6578 Appendix A4.8.1, "Integer Addresses": "The bit
            # address equivalent of an integer address is decided by
            # the environment, which defines a subfield ... Then the
            # left margin of the subfield is placed in juxtaposition
            # with the leading bit of the address field", and its
            # table gives FLOATING POINT a subfield of "at most 18
            # bits" -- which is the whole FP address field, so a bare
            # integer is a WORD count.  The page's own example:
            #
            #     SRT(N), 215   is equivalent to   SRT(N), 215.0
            #
            # This used to call eval_expr, which returns a pure BIT
            # count, so "215" meant 215 bits (three words) and the two
            # forms disagreed.  strap/README.md "Next steps" item 5
            # recorded the general rule as implemented for VFL
            # immediate only, and as "untested, not yet a confirmed
            # bug" everywhere else.  It was a bug, and this is the
            # case the appendix pins.
            #
            # eval_addr_field also applies the per-term half of
            # C22-6531 p.11's rule -- symbols convert to the field's
            # units, integers add into its low-order position -- so
            # "SYM+5" is now SYM's word address plus five WORDS, not
            # plus five bits.  Every FP deck in the corpus writes
            # dotted addresses or bare labels, and all 271 assemble
            # byte-identically across this change; checked, not
            # assumed.
            addr18 = eval_addr_field(base, symtab, loc, 'S18A',
                                     lineno=stmt.lineno) & 0x3FFFF
        image.deposit_half(loc // 32, enc_fp(addr18, unnorm, absSign, invSign, FP_CODES[fp_base], idx))
        return

    raise AssemblerError(f"unhandled mnemonic {stmt.op!r}", stmt.lineno)


# BLANKS INSIDE A RADIX LITERAL ARE GROUPING, not separators.  MCP's
# printed p.9 writes its console control codes as "(2)1111 1101" and
# "(2) 1111 1110" -- binary in nibbles, sometimes with a blank after
# the radix too -- and both print as a single 8-bit datum (375, 376).
# A sign may stand after the radix: C28-6129 printed p.29's formats are
# "(R) +-xx..xx Sn", and its example b writes "(10) -972".
_DD_RADIX_LITERAL = re.compile(
    r'^\((\d+)\)\s*([+-]?)\s*([0-9A-Za-z][0-9A-Za-z\s]*)$')

# A DECIMAL NUMBER WITH A POINT AND/OR AN E SUFFIX.  C28-6129 printed
# p.27 (PDF p.31), "The Form of Data Entries in DD Statements": the two
# basic formats are the integer ("982104") and the decimal fraction
# ("-982104.2"); "The suffix letter E is used for this purpose ...  to
# multiply the number that precedes it by the power of 10 expressed by
# the number that follows it.  This number is always interpreted as a
# decimal integer ...  The presence of E automatically implies that
# the entry is written in the decimal radix."  The manual writes blanks
# inside the entry ("54.73 E 4 S 10", printed p.28), so blanks are
# squeezed out before matching.  The S (sign byte, octal) and X
# (machine exponent, decimal) suffixes of printed pp.27-28 are taken
# only for the N use mode; see _dd_normalized.
_DD_DECIMAL = re.compile(
    r'^([+-]?)(\d*)(?:\.(\d*))?(?:E([+-]?\d+))?((?:[SX][+-]?\d+)*)$')


def _dd_decimal_value(field, lineno=None):
    """(sign, exact Fraction value >= 0, suffix text), or None if
    `field` is not a decimal entry.  Exact: no binary float is used."""
    from fractions import Fraction
    m = _DD_DECIMAL.match("".join(field.split()).upper())
    if not m or not (m.group(2) or m.group(3)):
        return None
    sign, ip, fp, ex, suffix = m.groups()
    v = Fraction(int((ip or "") + (fp or "") or "0"), 10 ** len(fp or ""))
    if ex is not None:
        v *= Fraction(10) ** int(ex)
    return sign, v, suffix


# The same entry under a radix entry mode, DD(N) only: no E (C28-6129 printed
# p.29), and up to radix 16 the digits are 0-9 and A-F (C22-6729 p.110, DNUM
# Box 19), so S and X still end them.
_DD_N_RADIX = re.compile(
    r'^\((\d+)\)([+-]?)([0-9A-F]*)(?:\.([0-9A-F]*))?((?:[SX][+-]?\d+)*)$')


def _check_dd_radix(radix, field, lineno):
    if not 2 <= radix <= 16:
        raise AssemblerError(f"DD literal {field!r}: radix {radix} is not "
                             f"2-16 (C28-6129 printed p.25)", lineno)


_D96 = 96


def _d96_of(n):
    """A positive integer as STRAP II's double-precision floating number:
    (exp, f), value f/2^96 * 2^exp, 2^95 <= f < 2^96, truncated."""
    size = n.bit_length()
    return size, (n << (_D96 - size) if size <= _D96 else n >> (size - _D96))


def _d96_norm(exp, f):
    size = f.bit_length()
    if size > _D96:
        return exp + size - _D96, f >> (size - _D96)
    return exp - (_D96 - size), f << (_D96 - size)


def _d96_add(a, b):
    """Positive operands; the exact sum truncated to 96 bits."""
    if a[0] < b[0]:
        a, b = b, a
    shift = a[0] - b[0]
    if shift > _D96 + 2:
        return a
    return _d96_norm(a[0] - shift, (a[1] << shift) + b[1])


def _d96_mul(a, b):
    """MQ2: the upper 96 bits of the product."""
    return _d96_norm(a[0] + b[0] - _D96, a[1] * b[1])


def _d96_inv(b):
    """MQ3, 1/B: the quotient truncated to 96 bits."""
    return _d96_norm(1 - b[0] - 2, (1 << (_D96 - 1 + _D96 + 2)) // b[1])


def _d96_pow(radix, n):
    """MQDDPP (C22-6729 p.111): the entries radix**(2**k) by squaring, the
    product of those n's bits select, and for n < 0 (box 12) MQ3's
    inverse of that product (box 13)."""
    entry, out, m = _d96_of(radix), _d96_of(1), abs(n)
    while m:
        if m & 1:
            out = _d96_mul(out, entry)
        m >>= 1
        if m:
            entry = _d96_mul(entry, entry)
    return _d96_inv(out) if n < 0 else out


def _dnum_96(ip, fp, ex, radix=10):
    """DNUM, C22-6729 printed pp.108-110, for a DD(N) entry written in
    `radix` with integer digits `ip`, fraction digits `fp` and (radix 10
    only) E exponent `ex`; returns (binary exponent, 48-bit fraction).

    Read in the page images:
      p.108 box 13 "PREVIOUS RESULTS(P.R.) TIMES RADIX+NO. BECOMES NEW
            P.R."; box 14 "HAS THERE BEEN A POINT YET (A ON)" -> box 18
            "REDUCE THE RUNNING EXPONENT BY ONE".  Every digit after the
            point counts, a trailing 0 too: "1.0" is P.R. 10, running
            exponent -1.
      p.109 box 31 "ADD SPECIFIED EXPONENT TO RUNNING EXPONENT"; DNADJ
            box 36-38: "RAISE THE RADIX TO POWER OF EXP." (MQ4) and
            "MULTIPLY THIS BY THE PREVIOUS RESULT" (MQ2).  Boxes 24-26:
            a point in a radix other than 10 is adjusted by DNADJ in
            that radix.
      p.111 box 12 "NEGATIVE EXPONENT ON THIS DD" -> box 13 "MQ3 DD
            PRECISION ARITHMETIC - INVERSION".
      Reference Manual printed p.81: "After the shift, the result
            fraction is truncated to 48 or 96 bits" -- the machine the
            MQ routines run on truncates.
    So `1.0` is 10 x (1/10 truncated), which is below 1, and the word is
    the truncation of that (OUTPUT truncates: MCP printed p.359 lines
    38-40, 1.E32/1.E64/1.E128, print the truncated fraction where
    rounding would end in ...561, ...720, ...352).  1.0 assembles as
    000FFFFFFFFFFFF0, not 0028000000000000.

    CHOSEN, since p.112 says MQ1, MQ2 and MQ3 "are simple enough not to
    warrant flow charts": each step is exact-then-truncated to 96 bits.
    Any truncating MQ3 gives a quotient below 1/10 and so the same word
    for "1.0"; only an MQ3 that rounded up could make it 1.
    """
    pr = None
    for d in ip + fp:
        nd = _d96_of(int(d, 16)) if int(d, 16) else None
        if pr is None:
            pr = nd
        else:
            pr = _d96_mul(pr, _d96_of(radix))
            if nd is not None:
                pr = _d96_add(pr, nd)
    scale = ex - len(fp)
    if scale:
        pr = _d96_mul(pr, _d96_pow(radix, scale))
    return pr[0], pr[1] >> (_D96 - 48)


def _dd_normalized(field, lineno=None):
    """One DD(N) data entry as its 64-bit floating word.

    C28-6129 printed p.28 (PDF p.32), "Normalized Floating Point":
    "Name DD(N), +xx..xx.x..xxE+yyySn  The number is converted to a
    normalized floating binary number consisting of an 11-bit signed
    exponent, a 48-bit fraction, and a 4-bit sign byte.  If no sign
    byte has been entered by means of an S, the sign preceding the
    number is used with the flag bits set to zero.  If a different
    binary exponent is desired, it can be entered following an X".

    THE WORD.  Reference Manual 22-6530-2 printed p.78 (PDF p.81),
    "Data Format": bit 0 is the exponent flag EF, bits 1-10 the
    exponent magnitude EM, bit 11 the exponent sign ES; printed p.79
    (PDF p.82): bits 12-59 the fraction magnitude F, "a 1, in bit
    position 12, has the numerical value of one-half", bit 60 the
    fraction sign S, bits 61-63 the data flags T, U, V, and "The four
    bits S, T, U, and V are treated as the sign byte".  The listing
    prints the word as "exponent, exponent sign, fraction, fraction
    sign and data flags" (C28-6129 printed p.18, PDF p.22): "0004+
    5000000000000000 +000" is EF and EM as eleven bits in four octal
    digits, ES, sixteen octal fraction digits, then S and TUV.  The
    manual's own Figure 3 (printed p.19) prints "DOG DD(N),28671X7,
    183007S7" as "0007+ 6777700000000000 +000" and "0022+
    5453370000000000 +TUV", which is exactly this layout with X and S.

    NORMALIZED: 1/2 <= F < 1 and F x 2^exponent is the number.

    >>> THE FRACTION IS TRUNCATED, AND THAT IS FITTED TO MCP PRINTED
    p.359, NOT READ FROM C28-6129. <<<  The manual says only that the
    entry "is always converted to a 48-bit fraction" (printed p.27)
    and nothing of rounding.  The exact value truncated to 48 bits
    reproduces all eight in-range rows of p.359 lines 33-40; rounding
    to nearest puts lines 38, 39 and 40 (1.E32, 1.E64, 1.E128) one
    unit high and is refuted by them.  1.E1 .. 1.E16 are exact in 48
    bits and cannot tell.  What would settle it is a sentence in
    C28-6129, or more listed constants whose dropped bits begin with
    a 1 (1.E32's do; all three deciding rows are inexact).

    >>> AND IT IS THE TRUNCATION OF STRAP II's 96-BIT CHAIN, NOT OF THE
    EXACT VALUE (2026-11-16; _dnum_96). <<<  Up to then this function
    truncated the exact value, so `DD(N), 1.0` gave 0028000000000000.
    C22-6729 pp.108-111 compute "1.0" as 10 x (1/10), the inverse
    truncated, so STRAP II gives 000FFFFFFFFFFFF0; `.5` and `2.5` are
    likewise one unit low.  An entry with no net negative decimal
    scale (every p.359 row) is unchanged.

    >>> OUT OF RANGE IS REFUSED. <<<  printed p.27: "the only decimal
    quantities that can be expressed in 7030 floating point format
    must lie within the range 10^-308 to 10^308" -- the N range,
    exponent +1023 through -1023 (Reference Manual printed p.79).  MCP
    printed p.359 lines 41 and 42 (1.E512, 9.99999E615) lie outside
    it and print "3246+ 0000000000000000 +000" and "3246+
    7364320000000000 +000": EF set with EM 678, the same exponent for
    two different numbers.  Their exact exponents are 1701 and 2047;
    EF with the low ten bits (the E+I idiom above) would print 3245
    and 3777.  No cited rule gives the printed words, so none is
    invented here and those two entries stay unassembled.

    >>> A RADIX ENTRY MODE, "(8)DD(N),17" OR "DD(N),(8)17", IS TAKEN
    (2026-12-23), THOUGH THE PAGE SAYS TWO THINGS OF IT. <<<  Printed
    p.30 (PDF 34), "Summary of Rules for DD Statements", lists R as
    appropriate to "B, BU, D, DU, N, U", and then notes "Use mode N
    should have no entry mode."  The first makes it legal and the second
    advises against it (CHOSEN reading), and STRAP II's own charts read
    the radix whatever the use mode: MQDD Boxes 7, 14, 19 (C22-6729
    p.98) and DNUM Boxes 2-6 and 24-26 (pp.108-109), the last for a point
    in a radix other than 10.  Its meaning is printed p.25's: "the radix
    in which an integer is written on the card", 2 through 16.  E is
    refused under one, 10 included (p.29: "must be written without the
    aid of E"); S stays octal and X decimal (p.27).

    Arithmetic between entries (printed p.27), the system symbols $PI
    etc. (printed p.28) and a zero entry (no listed example) are not
    implemented and are refused."""
    m = _DD_N_RADIX.match("".join(field.split()).upper())
    if m:
        radix, sign, ip, fp, suffix = m.groups()
        radix, ip, fp, ex = int(radix), ip or "", fp or "", 0
        _check_dd_radix(radix, field, lineno)
        if not ip + fp or any(int(d, 16) >= radix for d in ip + fp):
            raise AssemblerError(f"cannot parse DD(N) literal {field!r}: not "
                                 f"a radix-{radix} number (E is not defined "
                                 f"under a radix, C28-6129 printed p.29)",
                                 lineno)
        dec = sign, int(ip + fp, radix), suffix
    else:
        radix = 10
        dec = _dd_decimal_value(field, lineno)
    if dec is None:
        raise AssemblerError(f"cannot parse DD(N) literal {field!r} (only "
                             f"[sign]digits[.digits][E exp][S oct][X exp] "
                             f"is supported -- C28-6129 printed p.28)", lineno)
    sign, v, suffix = dec
    sbyte = 8 if sign == '-' else 0      # S is the 8 of the STUV byte
    xexp = None
    for kind, num in re.findall(r'([SX])([+-]?\d+)', suffix):
        if kind == 'S':
            # printed p.27 "SIGN BYTE ENTRY": "Any integer that follows
            # the S is interpreted by STRAP as an octal integer ...
            # inserted by means of a logical OR into any previously
            # calculated sign byte"; the N sign byte is four bits, STUV,
            # so S10 is a minus sign and S7 is TUV (Figure 3, p.19).
            sbyte |= int(num, 8) & 0xF
        else:
            # printed p.27 "EXPONENT ENTRY": "The number following the
            # X is interpreted by STRAP as a decimal integer and is ...
            # compiled as the machine exponent ...  It overrules and
            # replaces the exponent computed by STRAP".
            xexp = int(num, 10)
    if v == 0:
        raise AssemblerError(f"DD(N) literal {field!r} is zero, which is "
                             f"not implemented (no listed example)", lineno)
    if not m:
        m = _DD_DECIMAL.match("".join(field.split()).upper())
        ip, fp, ex = m.group(2) or "", m.group(3) or "", int(m.group(4) or 0)
    e, frac = _dnum_96(ip, fp, ex, radix)
    if not -1023 <= e <= 1023:
        raise AssemblerError(
            f"DD(N) literal {field!r} needs binary exponent {e}, outside "
            f"+-1023 (C28-6129 printed p.27: 10^-308 to 10^308; Reference "
            f"Manual printed p.79); MCP printed p.359 lines 41-42 print "
            f"such entries with words no cited rule gives", lineno)
    if xexp is not None:
        if not -1023 <= xexp <= 1023:
            raise AssemblerError(f"X exponent {xexp} outside +-1023", lineno)
        e = xexp
    return ((abs(e) << 53) | ((1 if e < 0 else 0) << 52)
            | (frac << 4) | sbyte)


def _dd_decimal_mode(field, length, dds_text, mode, symtab, lineno=None):
    """A numeric DD in use mode D or DU: one decimal digit a byte.

    C28-6129 printed p.15 (PDF 19), read in the ink 2026-11-23: "When use
    mode D is specified, a character-by-character type of conversion is
    called for, wherein each decimal digit in the numeric entry is
    converted to the four bit binary coded decimal form.  If the byte
    size specified in the dds is greater than 4, high order zeros are
    added. ... If use mode DU is specified, the conversion process is
    the same.  However, no sign byte is compiled", with the printed
    example "DD(DU, 12, 4),12  000000010010".  The sign byte is "the low
    order byte of the converted number, equal in size to the byte size"
    (the same page, mode B), and minus is S10 at byte size 4 (printed
    p.29, PDF 33).  Printed p.30 (PDF 34), "Decimal Signed VFL": the
    radix entry mode gives the radix the number is WRITTEN in ("it is
    possible to write an integer in binary or octal and have it
    converted to decimal"), E multiplies by powers of ten, and an
    omitted field length or byte size is FL = 64, BS = 4.

    So the value is read as parse_dd_literal reads a B/BU entry (an
    integer, a radix literal, or E notation; an X suffix and a fraction
    are refused there) and its decimal digits are laid out
    right-justified, one per byte, the sign byte last for D.

    THE S SUFFIX (2026-12-23).  Every D format on printed p.30 ends in
    "Sn", and its examples write "18E10S13" and, example b, "(2)DD(D, 20),
    111010001101S7".  Printed p.27: the integer after S is octal and is
    "inserted by means of a logical OR into any previously calculated sign
    byte"; its table puts S, T, U, V at the right of a byte of 4 to 8 bits
    and zone bits Z to their left, so S377 fills an 8-bit sign byte.  The
    sign byte is made negative "by either a negative sign written with the
    numeric entry or by an S-type entry", so a written "-0" is minus.
    p.30's second D format is "+-(R) xx..xx Sn", the sign BEFORE the
    radix, and is taken here (the host refuses it, 67; docs/NEXT.md).

    DERIVED: on DU an S is ignored.  p.30 makes DU "just as in decimal
    signed mode except for the omission of the sign byte", and S writes
    nowhere else; p.29 says the same outright of BU.  CHOSEN, as for mode
    B: S bits above the byte size are dropped.

    REFUSED, LOUD, as the host STRAP II (strap/strap2 dnum.py) refuses
    them with message 45: a byte size under 4 (p.15 says "truncation
    occurs", and which bits go is not printed), and more digits than the
    field holds (p.15 prints no rule for D; for B it discards high-order
    bits).  CHOSEN, as the host does: a minus sign on a DU entry is
    dropped, the entry being unsigned (p.15).
    """
    _, _, bs_expr = parse_dds(dds_text, lineno)
    bs = 4 if bs_expr is None or not bs_expr.strip() else \
        eval_expr(bs_expr, symtab, 0, lineno=lineno)
    if bs < 4:
        raise AssemblerError(
            f"DD({mode}) byte size {bs}: a decimal byte under four bits "
            f"is 'truncated' (C28-6129 printed p.15) by a rule the page "
            f"does not print", lineno)
    entry, sbits = _dd_split_sign_byte(
        re.sub(r'^([+-])\s*(\(\d+\))\s*(?=\w)', r'\2\1', field))
    v = parse_dd_literal(entry, lineno, None)
    digits = str(abs(v))
    data = length if mode == 'DU' else length - bs
    if len(digits) > data // bs:
        raise AssemblerError(
            f"DD({mode}) entry {field!r} has {len(digits)} digits; a "
            f"{length}-bit field of {bs}-bit bytes holds {data // bs}", lineno)
    out = 0
    for ch in digits:
        out = (out << bs) | int(ch)
    if mode == 'DU':
        return out
    if _DD_MINUS.match(entry):
        sbits |= 0b1000
    return (out << bs) | (sbits & ((1 << bs) - 1))


# The S suffix, "Any integer that follows the S is interpreted by STRAP as an
# octal integer" (C28-6129 printed p.27), last in a B, BU (p.29) or D (p.30)
# entry.  A-F may stand before it, digits of a radix over 10.
_DD_SIGN_BYTE = re.compile(r'^(.*[0-9A-F.])\s*S\s*([0-7][0-7\s]*)$', re.I | re.S)
# The sign as written, not as valued: "-0" is a minus zero.
_DD_MINUS = re.compile(r'(\(\d+\))?\s*-')


def _dd_split_sign_byte(field):
    """(the entry without its S suffix, the S bits or 0)."""
    m = _DD_SIGN_BYTE.match(field)
    if not m:
        return field, 0
    return m.group(1), int("".join(m.group(2).split()), 8)


def _dd_binary_mode(field, length, dds_text, mode, symtab, lineno=None):
    """A numeric DD in use mode B or BU: binary, and for B a sign byte.

    C28-6129 printed p.15 (PDF 19), read in the ink 2026-12-23: "Use mode B
    converts the numeric entry from decimal to binary.  The sign byte is
    the low order byte of the converted number, equal in size to the byte
    size specified in the dds. ... the number is inserted in the field
    with the unit position aligned with the rightmost bit.  Any high order
    bits that will not fit in the field are discarded."  Printed p.29 (PDF
    33): "The implied field length in this case is 64; the implied byte
    size is 1", and "the sign bit position changes for a byte size less
    than 4": S1, S2, S4 for BS 1-3, S10 (octal, the 8 bit) at 4.  Above 4
    the added bits are zone bits on the left (p.27's table, "ZSTUV"), so
    it stays the 8 bit.  An Sn suffix is ORed into the sign byte (p.27).

    BU (p.29): "no sign byte is formed ... Any sign or sign byte (with S)
    written with mode BU is ignored."

    CHOSEN, as the host STRAP II does (strap/strap2 dnum.py final()): S
    bits above the byte size are dropped, and "-0" keeps its minus sign.
    DERIVED (2026-12-23) from the p.15 sentences above: the sign byte
    being the low-order byte of what is placed, a field shorter than the
    byte size keeps the sign byte's low bits, so DD(B,4,8),-5 is 1000 and
    DD(B,2,4),-5 loses its sign.  It was refused before.
    REFUSED: a byte size outside 1-8 for B (the host's message 37 is
    "BYTE SIZE GREATER THAN 8"; no page gives a written 0), and what
    parse_dd_literal refuses, a fraction among it ((Fn) is not
    implemented) and E under a radix (p.29).
    """
    field, sbits = _dd_split_sign_byte(field)
    v = parse_dd_literal(field, lineno, None)
    if mode == 'BU':
        return abs(v) & ((1 << length) - 1)
    _, _, bs_expr = parse_dds(dds_text, lineno)
    bs = 1 if bs_expr is None or not bs_expr.strip() else \
        eval_expr(bs_expr, symtab, 0, lineno=lineno)
    if not 1 <= bs <= 8:
        raise AssemblerError(f"DD(B) byte size {bs} is not 1-8", lineno)
    if _DD_MINUS.match(field):
        sbits |= 1 << (min(bs, 4) - 1)
    return ((abs(v) << bs) | (sbits & ((1 << bs) - 1))) & ((1 << length) - 1)


def parse_dd_literal(field, lineno=None, mode=None):
    field = field.strip()
    if not field:
        # "DD(BU,32),,,,,," (MCP printed p.213 line 52): six null
        # fields, six words of zeros -- C22-6531 printed p.7, "a null
        # field is always compiled as a zero".
        return 0
    if mode == 'N':
        return _dd_normalized(field, lineno)
    m = _DD_RADIX_LITERAL.match(field)
    if m:
        radix, digits = int(m.group(1)), "".join(m.group(3).split())
        _check_dd_radix(radix, field, lineno)
        try:
            v = int(digits, radix)
        except ValueError:
            raise AssemblerError(f"cannot parse DD literal {field!r}: not a "
                                 f"radix-{radix} integer", lineno)
        return -v if m.group(2) == '-' else v
    try:
        return int(field, 10)
    except ValueError:
        pass
    # A FIXED-POINT ENTRY WRITTEN WITH A POINT OR E.  C28-6129 printed
    # p.29 (PDF p.33), Binary Signed VFL: "If a number has no entry
    # mode at all, it must be a decimal integer, but may in this case
    # be written with the aid of the E notation", and "A decimal
    # fraction must have a controlling (Fn) entry mode"; Binary
    # Unsigned: "Numerical entry is exactly the same as in binary
    # signed data except that no sign byte is formed".  So "1.E14"
    # is the integer 10^14 -- MCP printed p.359 line 43, "A1E14
    # DD(BU,48),1.E14", prints 2657142036440000, which is 10^14 in
    # octal.  A value that is not an integer is refused ((Fn) is not
    # implemented), and so is an S or X suffix here.
    dec = _dd_decimal_value(field, lineno)
    if dec is not None and not dec[2] and dec[1].denominator == 1:
        sign, v, _ = dec
        return -int(v) if sign == '-' else int(v)
    raise AssemblerError(f"cannot parse DD literal {field!r} "
                          f"(only decimal, decimal-with-E integers and "
                          f"(radix)digits are supported)", lineno)


# ---------------------------------------------------------------------
# CLI: assemble a file, print the symbol table and the sparse memory
# image (for gen_tb.py, or for eyeballing).
# ---------------------------------------------------------------------

if __name__ == '__main__':
    if len(sys.argv) != 2:
        print(f"usage: {sys.argv[0]} program.strap", file=sys.stderr)
        sys.exit(1)
    with open(sys.argv[1]) as f:
        src = f.read()
    try:
        prog = assemble(src)
    except AssemblerError as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(1)
    print("Symbols:")
    for name, val in sorted(prog.symtab.items()):
        print(f"  {name:<8} bit {val} = word {val//64}.{val%64}"
              f"  (halfword {val//32})")
    print("Image:")
    for addr in sorted(prog.words):
        print(f"  word[{addr}] = {prog.words[addr]:016x}")
    if prog.end_pc is not None:
        print(f"END target: halfword {prog.end_pc}")
