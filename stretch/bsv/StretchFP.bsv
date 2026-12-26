// StretchFP.bsv -- IBM 7030 floating-point arithmetic, single and
// double precision
// (docs/microarchitecture_plan.md stage 4c). Pure functions over the
// Reference Manual's formats, called by StretchExecute's Fp arm.
//
// SOURCES (Reference Manual, printed pages; PDF page = printed + 3):
//   p.78-79 Data format: bits 0-11 exponent (EF flag, EM 10-bit
//     magnitude, ES sign; value = ±F × 2^±E), bits 12-59 fraction
//     magnitude with the binary point left of bit 12, bit 60 fraction
//     sign, bits 61-63 data flags T U V. Ranges: N (EF=0, |E| <= 1023),
//     XFP (EF=1, ES=0, "infinity"-like), XFN (EF=1, ES=1, zero-like).
//   p.79-80 Accumulator format: exponent in accumulator bits 0-11,
//     fraction 12-59, bits 60-63 unused; the fraction sign in bit 4 of
//     the sign byte register (address 10), the data flags in bits 5-7.
//   p.81 Normalization: normalized when instruction bit 18 is 0; a
//     normalized fraction has 1 > F >= 1/2 or is zero; left shift
//     subtracts from the exponent, a right shift for a fraction overflow
//     adds one; zero fractions are not normalized.
//   p.81-82 Sign control: bit 19 "absolute sign" makes the storage
//     operand's sign positive before bit 20 "negative sign" inverts the
//     operand not changed by the operation (the storage operand for
//     accumulator-changing ops, the accumulator for stores).
//   p.82-83 Zero definition: order-of-magnitude zero keeps the exponent
//     of the operand with the larger exponent; a forced zero from ADD TO
//     MAGNITUDE sets RZ but not LS.
//   p.83 Fig.23 result exponent ranges for flagged operands; propagated
//     vs generated exponent flags; normalization suppressed when the
//     result has a propagated EF.
//   p.84 Fig.24 comparison results; noisy mode (indicator NM: ones
//     shifted in during normalization) -- modeled.
//   p.85-86 Indicators: LC, PF, ZD, TF/UF/VF, MOP, RLZ/RZ/RGZ/RN,
//     AL/AE/AH, LS, PSH, XPFP, XPO, XPH (1024 > E >= 512), XPL (512 >
//     E >= 64), XPU, ZM.
//   p.86-94 Operations: +, +MG, L, LWF, M+, M+MG, ST, K, KMG, KR, KMGR,
//     *, /, R/. Add: exponents compared, the fraction with the smler
//     exponent shifted right by the difference into a 96-bit
//     intermediate sum with an overflow bit; difference > 48 sets PSH;
//     difference > 95 gives the operand with the higher exponent.
//     Multiply: exponents added, 96-bit product, post-normalization up
//     to 96 places, ZM. Divide: divisor and dividend pre-normalized,
//     48-bit quotient, exponent difference (+1 on quotient overflow),
//     ZD suppresses the division.
//
// NOT MODELED HERE (yet): the unnormalized divide's PF/LZC details (an
// unnormalized divide behaves as normalized with PF left off).
//
// >>> THAT LIST WAS NINE ITEMS LONG AND IS NOW ONE, 2026-10-28. <<<  It
// used to name "double precision (D+, DL, D*, D/, SRD, SLO, LFT, *+),
// store root, shift fraction, add to exponent" as well.  Re-derived
// against the files rather than from the list: `fpAddDouble`,
// `fpMulDouble`, `fpDivDouble` and `fpSqrt` are all here, and
// `fpop_SRD`, `fpop_SLO`, `fpop_LFT`, `fpop_SHF` and `fpop_E_PLUS` all
// dispatch in StretchExecute.  The first line of this file said "single
// precision" for the same reason and has been corrected too.

package StretchFP;

import StretchTypes::*;

typedef struct {
  Bit#(1)  ef;      // exponent flag
  Bit#(10) em;      // exponent magnitude
  Bit#(1)  es;      // exponent sign (1 = negative)
  Bit#(48) frac;    // fraction magnitude, binary point to the left
  Bit#(1)  sign;    // fraction sign (1 = negative)
  Bit#(3)  flags;   // T U V
} FpNum deriving (Bits, Eq, FShow);

// ---- format conversions ----
function FpNum fpFromWord(Word64 w) =
  FpNum { ef: w[63], em: w[62:53], es: w[52], frac: w[51:4], sign: w[3], flags: w[2:0] };

function Word64 fpToWord(FpNum x) = { x.ef, x.em, x.es, x.frac, x.sign, x.flags };

// Accumulator: left half bits 0-59 = exponent + fraction; sign byte
// (address 10, its bits 0-7 in the word's low byte) bit 4 = sign,
// bits 5-7 = flags.
// The accumulator sign byte register (word 10) is IBM bits 0-7 of that
// word: the sign in bit 4 ("fifth bit position from the left") and the
// data flags T/U/V in bits 5-7 (p.82: "sign byte register bit positions
// 5-7"). Both the floating-point arms (here) and the VFL accumulator
// helpers (StretchALU accToSM/packAcc) use this one layout. Before
// jb_af1c F204C the model kept the byte at IBM bits 56-63 and the VFL
// sign in bit 0 of word 8; F204C's CM1111(BU,8),10.0 / CT1100(BU,8),10.0
// and its 64-bit checks of word 8 need the real layout.
function Bit#(1) sbSign(Word64 sb)  = sb[59];
function Bit#(3) sbFlags(Word64 sb) = sb[58:56];
function Word64 sbWith(Word64 oldByte, Bit#(1) sign, Bit#(3) flags) =
  { oldByte[63:60], sign, flags, oldByte[55:0] };

function FpNum fpFromAcc(Word64 accLeft, Word64 signByte) =
  FpNum { ef: accLeft[63], em: accLeft[62:53], es: accLeft[52], frac: accLeft[51:4],
          sign: sbSign(signByte), flags: sbFlags(signByte) };

function Word64 fpAccLeft(FpNum x, Word64 oldLeft) = { x.ef, x.em, x.es, x.frac, oldLeft[3:0] };

function Word64 fpSignByte(FpNum x, Word64 oldByte) = sbWith(oldByte, x.sign, x.flags);

// Signed exponent as an integer (ignoring the flag).
function Int#(13) fpExp(FpNum x);
  Int#(13) m = unpack(zeroExtend(x.em));
  return (x.es == 1) ? -m : m;
endfunction

// The full signed exponent VALUE, EF's 1024 included.  fpExp above
// returns only the ten-bit magnitude field, which is all that a
// comparison between two operands of the SAME range needs and is what
// every existing caller wants.  But an exponent that has to be
// ARITHMETIC across the flagged boundary -- adjusted by a
// normalization shift and re-encoded -- needs the 1024 that EF stands
// for, because fpMakeExp stores an out-of-range exponent as "the LOW
// TEN BITS of its magnitude; EF only marks that it overflowed".
// jb_af1c F213A12 is where that matters: a generated XFP exponent of
// +1073 is held as EF 1 / EM 49, and normalizing shifts it by 12.
// Through fpExp that reads as 49 - 12 = 37, an N-range exponent;
// through this it reads as 1073 - 12 = 1061, which is FK57's.
//
// THE TWO COINCIDE EXACTLY WHEN ef == 0, which is why every other
// normalizing arm (L, LWF, E+I, ...) is correct with the plain fpExp:
// each guards its normalization with `v.ef == 0`, so it never
// normalizes a flagged value. The rule for anyone touching them: an
// arm that can normalize a POSSIBLY-FLAGGED value must use fpExpFull.
// Loosening such a guard without also switching the function
// reintroduces the F213A12 bug -- do not "clean up" the inconsistency
// by deleting this function.
function Int#(14) fpExpFull(FpNum x);
  Int#(14) m = unpack(zeroExtend({x.ef, x.em}));
  return (x.es == 1) ? -m : m;
endfunction

function Bool isXFP(FpNum x) = (x.ef == 1 && x.es == 0);
function Bool isXFN(FpNum x) = (x.ef == 1 && x.es == 1);
function Bool isN(FpNum x)   = (x.ef == 0);

// Build a number from a signed exponent, flagging out-of-range results
// (a *generated* flag). Returns the number and whether a flag was
// generated.
function Tuple2#(FpNum, Bool) fpMakeExp(Int#(14) e, Bit#(48) frac, Bit#(1) sign, Bit#(3) flags);
  Bool neg = (e < 0);
  Int#(14) mag = neg ? -e : e;
  Bool gen = (mag > 1023);
  // An out-of-range exponent keeps the LOW TEN BITS of its magnitude;
  // EF only marks that it overflowed. This used to write zero on a
  // generated flag, which is wrong and which nothing caught until
  // jb_af1c F211A10: that sub-test drives SLO's exponent to -1073 and
  // expects FK112, whose exponent field is -49 -- and 1073 - 1024 = 49.
  // Zeroing it halted A10 on its CT0110 at 016243.00 while A7-A9,
  // including A9's in-range normalization, all passed.
  Bit#(10) em = truncate(pack(mag));
  return tuple2(FpNum { ef: gen ? 1 : 0, em: em, es: neg ? 1 : 0, frac: frac, sign: sign, flags: flags }, gen);
endfunction

// Result of an arithmetic operation, with everything the executor
// needs to set indicators.
typedef struct {
  FpNum   res;
  Bool    lc;        // lost carry (unnormalized overflow)
  Bool    ls;        // lost significance
  Bool    psh;       // preparatory shift > 48
  Bool    generated; // result EF generated by over/underflow
  Bool    propagated;// result EF propagated from an operand
  Bool    zm;        // zero multiply
  Bool    zd;        // zero divisor (operation suppressed)
} FpResult deriving (Bits, Eq, FShow);

function FpResult fpNoResult(FpNum r) =
  FpResult { res: r, lc: False, ls: False, psh: False, generated: False,
             propagated: False, zm: False, zd: False };

// Apply the sign modifiers to a storage operand (p.81-82): absolute
// first, then negative.
function FpNum fpApplySignMods(FpNum x, Bit#(1) absSign, Bit#(1) negSign);
  Bit#(1) s = (absSign == 1) ? 0 : x.sign;
  if (negSign == 1) s = ~s;
  x.sign = s;
  return x;
endfunction

// Normalize a 96-bit fraction with overflow bit, keeping the WHOLE 96
// bits, plus an exponent adjustment; noisy mode shifts in ones. Zero
// fractions are left alone. Single-precision callers want only the
// high 48 (fpNormalize96 below); LOAD DOUBLE and the rest of the
// double-precision family need the low half too, since accumulator
// bits 60-107 are part of the fraction there (p.79-80, p.96) and
// noisy mode puts its one-bits exactly into them.
function Tuple3#(Bit#(96), Int#(14), Bool) fpNormalize96Wide(Bit#(1) ovf, Bit#(96) f96, Bool normalized, Bool noisy);
  Bit#(97) v = {ovf, f96};
  Bool lostCarry = False;
  if (v == 0) return tuple3(0, 0, False);
  else if (!normalized) begin
    // Unnormalized: the 96-bit sum stands; overflow bit lost.
    lostCarry = (ovf == 1);
    return tuple3(f96, 0, lostCarry);
  end else begin
    if (ovf == 1) begin
      // Right shift one to bring the overflow bit in (p.81).
      Bit#(96) sh = v[96:1];
      return tuple3(sh, 1, False);
    end else begin
      // Left shift until the high-order bit is one (up to 95 places):
      // a leading-zero count and one shift, with noisy mode filling the
      // vacated low-order bits with ones.
      UInt#(7) nz = countZerosMSB(f96);
      Int#(14) n = unpack(zeroExtend(pack(nz)));
      Bit#(96) w = f96 << nz;
      if (noisy) w = w | ((96'b1 << nz) - 1);
      return tuple3(w, -n, False);
    end
  end
endfunction

// SLO's normalization (p.97). Its fraction is the accumulator's LOW
// 48 bits, shifted left "until a high-order one bit is leftmost", and
// "if noisy mode is also specified, ones are entered from the right
// during the normalization shifting; otherwise zeros". That is the
// opposite of SRD, where "noisy mode does not affect this operation" --
// so this cannot go through fpNormalize96Wide, whose noisy fill lands
// in the low 48 bits that SLO does not have.
function Tuple2#(Bit#(48), Int#(14)) fpNormalize48(Bit#(48) f, Bool normalized, Bool noisy);
  if (!normalized || f == 0) return tuple2(f, 0);
  else begin
    let nz = countZerosMSB(f);
    Bit#(48) w = f << nz;
    if (noisy) w = w | ((48'b1 << nz) - 1);
    Int#(14) n = unpack(zeroExtend(pack(nz)));
    return tuple2(w, -n);
  end
endfunction

// Single-precision view of the same normalization: the high 48 bits.
function Tuple3#(Bit#(48), Int#(14), Bool) fpNormalize96(Bit#(1) ovf, Bit#(96) f96, Bool normalized, Bool noisy);
  let {w, adj, lc} = fpNormalize96Wide(ovf, f96, normalized, noisy);
  return tuple3(w[95:48], adj, lc);
endfunction

// ---- THE ADD'S DATAPATH, SPLIT OUT (2026-11-19, plan §1c step 5f stage 2).
// fpAdd and fpAddDouble are each three parts now:
//   * a PREPARATION (fpAddPrep / fpAddDoublePrep): the flagged-operand
//     rules, the "exponent difference exceeds 95" rule, which operand is
//     big, the noisy extension (p.87) and the sign rules.  It either
//     answers at once (`early`) or hands on an FpAddDp;
//   * the DATAPATH: the alignment shift, the 97-bit add or subtract and
//     the post-normalization -- the parallel unit's 96-bit shifter and
//     adder (Buchholz printed p.210).  fpAddSumRef below is its ONE-STEP
//     REFERENCE; mkFpBox (StretchPAU.bsv) has its own;
//   * a FINISH (fpAddFinish / fpAddDoubleFinish): the exponent, the
//     order-of-magnitude-zero exponent, and LC, LS, PSH.
// fpAdd and fpAddDouble are the three run in a row, and are what the
// box's testbench checks the box against.  The rules themselves, and
// the jb_af1c sub-tests that pinned each one, are in the comments that
// moved with them; nothing in them changed.

// What the datapath is asked.  `fb` is the larger-exponent operand's
// fraction and `fs` the smaller's, BOTH UNSHIFTED and already extended
// to 96 bits (with p.87's noisy ones where they belong); `shift` is the
// exponent difference, at most 95 (the preparation answers larger ones
// itself).  `tieSign` is the sign an exact cancellation takes (p.82).
// The forced-zero rule of the two TO MAGNITUDE operations is
// `magTest`: a non-zero sum whose sign is not `okSign` becomes a zero
// with sign `okSign` (+MG and D+MG: okSign 0; M+MG: the addressed
// operand's sign).
typedef struct {
  Bit#(96) fb;
  Bit#(96) fs;
  UInt#(7) shift;
  Bit#(1)  bigSign;
  Bit#(1)  smlSign;
  Bit#(1)  tieSign;
  Bool     magTest;
  Bit#(1)  okSign;
  Bool     normalized;
  Bool     noisy;
} FpAddDp deriving (Bits, Eq, FShow);

// What the datapath answers: the normalized 96-bit fraction (a single-
// precision result is its high 48, as fpNormalize96 always took), the
// exponent adjustment, the lost carry, whether the (97-bit) sum was
// zero, its sign, and whether the forced zero happened.
typedef struct {
  Bit#(96) frac;
  Int#(14) adj;
  Bool     lc;
  Bool     zero;
  Bit#(1)  sign;
  Bool     forcedZero;
} FpAddSum deriving (Bits, Eq, FShow);

// What the finish needs from the operands.  `big` and `a` are used for
// their exponent fields and `a` for its flags (the fraction is unused).
typedef struct {
  FpNum big;
  FpNum a;
  Bool  bothZero;
  Bool  psh;
  Bool  accIsB;
} FpAddCtx deriving (Bits, Eq, FShow);

typedef struct {
  Bool     viaDp;    // False: `early` is the whole answer
  FpResult early;
  FpAddDp  dp;
  FpAddCtx ctx;
} FpAddPrep deriving (Bits, Eq, FShow);

typedef struct {
  Bool      viaDp;
  FpdResult early;
  FpAddDp   dp;
  FpAddCtx  ctx;
} FpdAddPrep deriving (Bits, Eq, FShow);

// THE ONE-STEP REFERENCE DATAPATH: the code fpAdd and fpAddDouble ran
// inline before the box, unchanged -- a barrel shift, a compare to pick
// which magnitude to subtract from which, and fpNormalize96Wide.
function FpAddSum fpAddSumRef(FpAddDp d);
  Bit#(96) fsh = d.fs >> d.shift;
  Bit#(97) sum;
  Bit#(1) sign;
  if (d.bigSign == d.smlSign) begin
    sum = zeroExtend(d.fb) + zeroExtend(fsh);
    sign = d.bigSign;
  end else begin
    // Subtract the smaller magnitude; sign of the larger magnitude.
    if (d.fb >= fsh) begin sum = zeroExtend(d.fb - fsh); sign = d.bigSign; end
    else begin sum = zeroExtend(fsh - d.fb); sign = d.smlSign; end
    // Order-of-magnitude zero: the larger-exponent operand's sign;
    // on an exponent tie, the accumulator's (p.82, see fpAdd's header).
    if (d.fb == fsh) sign = d.tieSign;
  end
  Bool forcedZero = False;
  if (d.magTest && sum != 0 && sign != d.okSign) begin
    // ADD TO MAGNITUDE's forced zero; see fpAdd and fpAddDouble for
    // the rule and the `sum != 0` guard.
    forcedZero = True;
    sum = 0;
    sign = d.okSign;
  end
  let {f96, adj, lostCarry} = fpNormalize96Wide(sum[96], sum[95:0], d.normalized, d.noisy);
  return FpAddSum { frac: f96, adj: adj, lc: lostCarry, zero: (sum == 0),
                    sign: sign, forcedZero: forcedZero };
endfunction

function FpResult fpAddFinish(FpAddCtx x, FpAddSum s);
  FpResult r = fpNoResult(x.a);
  r.psh = x.psh;
  Bool zeroResult = s.zero;
  Int#(14) e = signExtend(fpExp(x.big)) + (zeroResult ? 0 : s.adj);
  let {res, gen} = fpMakeExp(e, s.frac[95:48], s.sign, x.a.flags);
  if (zeroResult) begin
    // Order-of-magnitude zero: exponent of the larger-exponent
    // operand, no normalization, no exponent change -- except a
    // forced zero from M+MG, which takes the addressed operand's
    // exponent whether or not that operand had the larger one
    // (p.89).
    FpNum ez = (s.forcedZero && x.accIsB) ? x.a : x.big;
    res.ef = ez.ef; res.em = ez.em; res.es = ez.es;
    gen = False;
  end
  r.res = res;
  r.lc = s.lc;
  r.generated = gen;
  // LS: see fpAdd's note (the RESULT fraction, as ADD DOUBLE's).
  r.ls = (res.frac == 0) && !x.bothZero && !s.forcedZero;
  return r;
endfunction

function FpdResult fpAddDoubleFinish(FpAddCtx x, FpAddSum s);
  Bool zeroResult = s.zero;
  let {hd, gen} = fpMakeExp(signExtend(fpExp(x.big)) + (zeroResult ? 0 : s.adj),
                            48'b0, s.sign, x.a.flags);
  FpDouble res = FpDouble { ef: hd.ef, em: hd.em, es: hd.es, frac: s.frac,
                            sign: s.sign, flags: x.a.flags };
  Bool g = gen;
  if (zeroResult) begin
    // "If the 96-bit intermediate sum has a zero fraction,
    // normalization, if specified, will be suppressed. The
    // exponent replacing accumulator bits 0-11 will be the
    // exponent of the intermediate result."
    res.ef = x.big.ef; res.em = x.big.em; res.es = x.big.es;
    g = False;
  end
  // LS: see fpAddDouble's note (F208D5); a forced zero leaves it off.
  return FpdResult { res: res, lc: s.lc,
                     ls: (res.frac == 0) && !x.bothZero && !s.forcedZero,
                     psh: x.psh, generated: g, propagated: False, zm: False };
endfunction

// ---- ADD (p.86-87) and its variants. a = accumulator operand, b =
// storage operand already sign-modified. addMag: ADD TO MAGNITUDE's
// forced-zero rule (accumulator sign taken positive; negative sum ->
// forced zero with the accumulator's sign and exponent).
// `a` is the operand being replaced (the accumulator for +/+MG, the
// storage word for M+/M+MG): its flags carry to the result and ADD TO
// MAGNITUDE takes its magnitude. `accIsB` says the ACCUMULATOR operand
// is `b` (the M+ family), which matters for one rule only: p.82 "Zero
// Definition" -- an order-of-magnitude zero from addition takes the
// (modified) sign of the operand with the algebraically larger
// exponent, and when the exponents are EQUAL, "the modified fraction
// sign of the operand in the accumulator". Found by jb_af1c F204B4
// (M-A of +1/3 with +1/3: the accumulator, negated by N, gives -0; with
// the storage operand's sign the model stored +0 and the sign check
// branched to SERS).
// PSH with exponent-flagged operands.  p.87 (ADD): it is turned on "if one
// operand is a value in the N range while the other operand is a value in
// the XFN range", and for no other pair with a flag.  COMPARE sets it "as in
// ADD" (p.91), ADD DOUBLE too.  ADD TO MEMORY (p.89) asks as well that the
// exponents differ by more than 48: `toMem`.
function Bool fpPshFlagged(FpNum a, FpNum b, Bool toMem);
  Int#(14) d = fpExpFull(a) - fpExpFull(b);
  return ((isN(a) && isXFN(b)) || (isXFN(a) && isN(b)))
      && (!toMem || d > 48 || d < -48);
endfunction

function FpAddPrep fpAddPrep(FpNum a, FpNum b, Bool normalized, Bool noisy, Bool addMag, Bool accIsB);
  FpAddPrep p = FpAddPrep { viaDp: False, early: fpNoResult(a), dp: unpack(0), ctx: unpack(0) };
  FpResult r = fpNoResult(a);
  // ADD TO MAGNITUDE (p.88) assumes the fraction sign of the operand IN
  // THE ACCUMULATOR positive -- that is `a` for +MG. ADD MAGNITUDE TO
  // MEMORY (p.89) does the same to its accumulator operand, `b`, but
  // does it "before the negative sign modification occurs": the M+ arm
  // of execute() therefore zeroes b.sign itself, ahead of the N
  // modifier, and this must not reach across and clear the ADDRESSED
  // operand's sign instead -- that sign is what the forced-zero rule
  // below is compared against.
  if (addMag && !accIsB) a.sign = 0;
  // Flagged operands (Fig.23 / p.87): the result is one operand or the
  // other, normalization suppressed, EF propagated.
  if (a.ef == 1 || b.ef == 1) begin
    FpNum res = a;
    if (isXFP(a) && isXFP(b)) res = a;               // both XFP: accumulator (equal ranges)
    else if (isXFN(a) && isXFN(b)) res = a;
    else if (isXFP(a) || isXFP(b)) res = isXFP(a) ? a : b;   // XFP dominates N and XFN
    else res = isN(a) ? a : b;                        // N dominates XFN
    // "the result is the operand in the same range having the
    // algebraically larger exponent" for equal ranges.  "When both
    // operands have the same exponent, the operand initially in the
    // accumulator is the result" (p.87): that is `b` for M+ and M+MG,
    // which got `a`, storage's, until 2026-12-25.  jb_af1c F204A9 halts
    // on that (docs/model_vs_manual.md case 12).
    if ((isXFP(a) && isXFP(b)) || (isXFN(a) && isXFN(b)))
      res = (fpExp(b) > fpExp(a) || (accIsB && fpExp(b) == fpExp(a))) ? b : a;
    Bool gen = False;
    if (addMag && (accIsB ? (res.sign != a.sign) : (res.sign == 1))) begin
      // ADD TO MAGNITUDE's forced zero (p.83) reached with a flagged
      // survivor. The two directions differ in what the forced zero
      // keeps, and each has its own check in the diagnostic:
      //
      // +MG: the accumulator's sign was made positive above, so a
      //   NEGATIVE survivor is the storage operand dominating and the
      //   sum would be negative -- a forced zero with the survivor's
      //   exponent and a zero fraction. jb_af1c F205A7 (XFN in the
      //   accumulator, negative XFP in storage) checks exactly that:
      //   exponent field = the XFP operand's, fraction forced zero.
      //   (p.88 words this as "the sign and exponent of the accumulator
      //   operand", which fits only if one reads the surviving operand
      //   as already gated into the accumulator; A7 is unambiguous.)
      //
      // M+MG: p.89 is explicit -- "the sum sign is compared with the
      //   addressed operand's effective sign... with opposite signs the
      //   result fraction is a forced zero in storage. The forced zero
      //   sign is the same as the addressed operand's original sign.
      //   The sign and exponent of the STORAGE operand become the sign
      //   and exponent of the forced order-of-magnitude zero result."
      //   Here that storage operand is `a`. jb_af1c F206A9 (XFN -2047
      //   negative in storage, XFN -1791 positive in the accumulator)
      //   needs it: the survivor is the accumulator's -1791, but the
      //   check is against FK19 -- exponent -2047, zero fraction -- and
      //   the following BB requires sign bit 1, the addressed
      //   operand's. Keeping the survivor's exponent halted there.
      //
      // Only the EXPONENT matters here for the to-memory direction: the
      // M+ arm overwrites the result sign with the addressed operand's
      // unmodified original one (p.83), which is what a forced zero
      // wants and what `a.sign` -- the sign after the absolute modifier
      // -- would get wrong under M-MGA. `a.sign` still decides WHETHER
      // the zero is forced, and there it is the A-modified sign that is
      // correct (p.89, and jb_af1c F206B23 against B24).
      res.frac = 0;
      if (accIsB) begin
        res.sign = a.sign; res.ef = a.ef; res.em = a.em; res.es = a.es;
      end else
        res.sign = 0;
    end
    if (res.ef == 0 && normalized) begin
      // The surviving operand is the UNFLAGGED one (XFN + N: N
      // dominates): it is a normal number, and a normalized operation
      // post-normalizes it like any other result. Only a flagged
      // result has normalization suppressed. jb_af1c F204E4 (XFN in
      // memory, N in the accumulator, M+(N)) expects the accumulator
      // operand normalized (FPK7 -> FPK6); E1-E3/E6, whose results
      // are flagged, expect them untouched.
      let {frac48, adj, lc} = fpNormalize96(0, {res.frac, 48'b0}, True, noisy);
      Int#(14) e = signExtend(fpExp(res)) + adj;
      let {nres, g} = fpMakeExp(e, frac48, res.sign, res.flags);
      res = nres; gen = g;
    end
    r.res = res; r.propagated = (res.ef == 1); r.generated = gen;
    r.ls = False;
    r.psh = fpPshFlagged(a, b, accIsB);
    p.early = r;
    return p;
  end else begin
    Int#(13) ea = fpExp(a), eb = fpExp(b);
    Int#(14) diff = signExtend(ea) - signExtend(eb);   // positive: a has the larger exponent
    Int#(14) adiff = (diff < 0) ? -diff : diff;
    Bool aBig = (diff >= 0);
    FpNum big = aBig ? a : b;
    FpNum sml = aBig ? b : a;
    r.psh = (adiff > 48);
    if (adiff > 95) begin
      // No addition: the result is the number with the higher exponent.
      r.res = big;
      Bool bothZero = (a.frac == 0 && b.frac == 0);
      r.ls = False;
      if (big.frac == 0 && !bothZero) r.ls = True;
      p.early = r;
      return p;
    end else begin
      // NOISY MODE EXTENDS ONE OPERAND WITH ONES, NOT BOTH, AND ONLY
      // WHEN NORMALIZED.  p.87, verbatim: "When the noisy mode and
      // normalized operation are specified, the 48-bit fraction of the
      // number with high exponent is extended with 48 low-order
      // one-bits.  If the operands have equal exponents, the
      // accumulator operand is extended.  The extension takes place
      // before the intermediate sum is formed."
      //
      // This function used to extend BOTH with zeros and let noisy
      // mode show only in fpNormalize96's fill of the vacated
      // positions.  jb_af1c F219A1 is what catches that: FPK38 + FPK35
      // wants aaaaaaaaaaad and the zero-extended form gives
      // aaaaaaaaaaab, the ones-carry out of the low half being the
      // whole difference.  F219A3 and F219B2 then pin that it is ONE
      // operand and not both -- with equal exponents (A3) or a shift of
      // one (B2), extending both leaves the shifted operand's ones in
      // play and the answers come out ffffffffffff and aaaaaaaaaaaf
      // where the listing wants ffffffffffff at a different exponent
      // and aaaaaaaaaaab.
      //
      // On a tie `big` is `a`, so the accumulator gets the ones unless
      // the accumulator is `b` -- which is M+'s case, accIsB.
      Bool onesToBig = (diff != 0) || !accIsB;
      Bit#(48) ext = (normalized && noisy) ? 48'hFFFFFFFFFFFF : 48'h000000000000;
      Bit#(96) fb = { big.frac, onesToBig ? ext : 48'h000000000000 };
      // THE UNSHIFTED fraction: the alignment is the datapath's.
      Bit#(96) fs = { sml.frac, onesToBig ? 48'h000000000000 : ext };
      // THE DATAPATH (alignment, sum, ADD TO MAGNITUDE's forced zero,
      // normalization) is fpAddSumRef here and mkFpBox in the machine;
      // what it is handed is below, and its rules are in fpAddSumRef.
      // The forced zero (p.83, p.88-89): for +MG a negative sum, with the
      // accumulator's sign and exponent; for M+MG a sum whose sign differs
      // from the addressed operand's, with THAT operand's sign and exponent
      // (see the flagged path above).  `sum != 0`: an exact cancellation
      // is not "a fraction sign reversal obtained during the addition"
      // (p.83) but an ordinary order-of-magnitude zero, which sets LS --
      // p.89 says a forced zero leaves LS off and that "this action
      // distinguishes it from a zero sum".  Without the guard M+MG of x and
      // -x would be read as a forced zero, since the tie rule gives the
      // zero the accumulator's (positive) sign against a negative
      // addressed operand.  The forced zero's sign is overwritten by the
      // M+ arm with the unmodified original sign; see the flagged path's
      // note.
      p.viaDp = True;
      p.dp = FpAddDp { fb: fb, fs: fs, shift: unpack(truncate(pack(adiff))),
                       bigSign: big.sign, smlSign: sml.sign,
                       // Order-of-magnitude zero: the larger-exponent
                       // operand's sign; on an exponent tie, the
                       // accumulator's (p.82, see the header).
                       tieSign: (diff == 0 && accIsB) ? b.sign : big.sign,
                       magTest: addMag, okSign: accIsB ? a.sign : 0,
                       normalized: normalized, noisy: noisy };
      // Same LS rule as ADD DOUBLE's below, and for the same reason: LS
      // asks whether the RESULT fraction is zero, and an unnormalized
      // add can carry out of the top leaving 48 zeros behind. Proven
      // for D+ by jb_af1c F208D5; NOT proven here -- no single-
      // precision sub-test in the suite distinguishes the two forms,
      // and the F204D/F206D indicator blocks reach LS only through
      // exact cancellations, where sum and result fraction are both
      // zero anyway.  (fpAddFinish applies it.)
      p.ctx = FpAddCtx { big: big, a: a, bothZero: (a.frac == 0 && b.frac == 0),
                         psh: r.psh, accIsB: accIsB };
      return p;
    end
  end
endfunction

// ADD as one step: the preparation, the reference datapath, the finish.
// What the E-box arms ran before mkFpBox took the datapath, and what
// mkFpBoxTb checks the box against.
function FpResult fpAdd(FpNum a, FpNum b, Bool normalized, Bool noisy, Bool addMag, Bool accIsB);
  FpAddPrep p = fpAddPrep(a, b, normalized, noisy, addMag, accIsB);
  return p.viaDp ? fpAddFinish(p.ctx, fpAddSumRef(p.dp)) : p.early;
endfunction

// ---- DOUBLE PRECISION (p.79-80, p.95-96) ----------------------------
// The accumulator's fraction is 96 bits, IBM 12-107; a storage operand
// carries 48 and is "extended with 48 zeros during the operation".
// Everything about the exponent, the ranges and the sign is the
// single-precision rule, so this type repeats those fields with a
// wider fraction and `fpdHead` hands the narrow helpers (fpExp, isXFP,
// fpMakeExp, fpRangeBits) an FpNum to work on.
typedef struct {
  Bit#(1)  ef;
  Bit#(10) em;
  Bit#(1)  es;
  Bit#(96) frac;
  Bit#(1)  sign;
  Bit#(3)  flags;
} FpDouble deriving (Bits, Eq, FShow);

function FpNum fpdHead(FpDouble x) =
  FpNum { ef: x.ef, em: x.em, es: x.es, frac: 0, sign: x.sign, flags: x.flags };

// IBM bit n is bit 127-n of the accumulator's 128 magnitude bits, so
// the exponent and the fraction's high 48 are the left half's 63-4,
// the fraction's low 48 are the left half's 3-0 followed by the right
// half's 63-20, and IBM 108-127 -- the right half's low twenty --
// are outside the fraction entirely.
function FpDouble fpdFromAcc(Word64 accLeft, Word64 accRight, Word64 signByte) =
  FpDouble { ef: accLeft[63], em: accLeft[62:53], es: accLeft[52],
             frac: { accLeft[51:0], accRight[63:20] },
             sign: sbSign(signByte), flags: sbFlags(signByte) };

function FpDouble fpdFromWord(Word64 w) =
  FpDouble { ef: w[63], em: w[62:53], es: w[52], frac: { w[51:4], 48'b0 },
             sign: w[3], flags: w[2:0] };

function Word64 fpdAccLeft(FpDouble x) = { x.ef, x.em, x.es, x.frac[95:44] };
function Word64 fpdAccRight(FpDouble x, Word64 oldRight) = { x.frac[43:0], oldRight[19:0] };

typedef struct {
  FpDouble res;
  Bool lc;
  Bool ls;
  Bool psh;
  Bool generated;
  Bool propagated;
  Bool zm;          // zero multiply (MULTIPLY DOUBLE only)
} FpdResult deriving (Bits, Eq, FShow);

// ADD DOUBLE (p.95). `a` is the accumulator operand, `b` the storage
// operand, already sign-modified and already extended with 48 zeros.
// The shape is ADD's, with three differences the manual is explicit
// about: the fractions are 96 bits rather than 48 extended to 96, so
// what a preparatory shift pushes past the right end is LOST (in ADD
// it is retained in the intermediate and participates); PSH is still
// "difference exceeds 48" even though the fraction is twice as long;
// and noisy mode does not add one-bits to the operands beforehand, it
// only fills the vacated positions during normalization.
// `addMag` selects ADD DOUBLE TO MAGNITUDE (D+MG, Ref. Manual p.95):
// "the same as ADD DOUBLE except that the sign of the accumulator
// operand is assumed positive and the result is made a forced zero
// when a negative sum is obtained... a zero fraction is placed into
// bits 12-107 of the accumulator and the sign and exponent of the
// accumulator operand remain equal to the original accumulator sign
// and exponent. Normalization, noisy mode, and values in the XFP or
// XFN range are handled as in ADD DOUBLE."
//
// There is no ADD DOUBLE MAGNITUDE TO MEMORY, so unlike fpAdd this
// takes no accIsB: the accumulator is always `a` and always the
// destination. The rules below mirror fpAdd's non-accIsB arm exactly,
// including the reading of "the accumulator operand" that jb_af1c
// F205A7 forced on the single-precision case -- see fpAdd's header.
function FpdAddPrep fpAddDoublePrep(FpDouble a, FpDouble b, Bool normalized, Bool noisy,
                                    Bool addMag);
  FpdAddPrep p = FpdAddPrep { viaDp: False, early: unpack(0), dp: unpack(0), ctx: unpack(0) };
  FpdResult r = FpdResult { res: a, lc: False, ls: False, psh: False,
                            generated: False, propagated: False, zm: False };
  // Only the accumulator's MAGNITUDE takes part; its sign is what the
  // forced-zero rule below is compared against, so force it first.
  if (addMag) a.sign = 0;
  if (a.ef == 1 || b.ef == 1) begin
    // Flagged operands: "the addition process follows the operation
    // outlined under ADD except that the accumulator fraction is 96
    // bits". Fig.23's table and the equal-range tie-break are the
    // single-precision ones.
    FpNum ha = fpdHead(a), hb = fpdHead(b);
    FpDouble res = a;
    if (isXFP(ha) && isXFP(hb)) res = a;
    else if (isXFN(ha) && isXFN(hb)) res = a;
    else if (isXFP(ha) || isXFP(hb)) res = isXFP(ha) ? a : b;
    else res = isN(ha) ? a : b;
    if ((isXFP(ha) && isXFP(hb)) || (isXFN(ha) && isXFN(hb)))
      res = (fpExp(hb) > fpExp(ha)) ? b : a;
    if (addMag && res.sign == 1) begin
      // The accumulator's sign was made positive above, so a NEGATIVE
      // survivor is the storage operand dominating and the sum would
      // be negative: a forced zero, keeping the survivor's exponent.
      // Same shape as fpAdd's +MG arm, which F205A7 pinned.
      res.frac = 0;
      res.sign = 0;
    end
    Bool gen = False;
    if (res.ef == 0 && normalized) begin
      // The survivor is the UNFLAGGED operand, so it normalizes like
      // any other result -- the single-precision rule F204E4 pinned.
      let {w96, adj, lc} = fpNormalize96Wide(0, res.frac, True, noisy);
      let {nres, g} = fpMakeExp(signExtend(fpExp(fpdHead(res))) + adj, 48'b0, res.sign, res.flags);
      res.ef = nres.ef; res.em = nres.em; res.es = nres.es; res.frac = w96;
      gen = g;
    end
    r.res = res; r.propagated = (res.ef == 1); r.generated = gen;
    r.psh = fpPshFlagged(ha, hb, False);
    p.early = r;
    return p;
  end else begin
    Int#(13) ea = fpExp(fpdHead(a)), eb = fpExp(fpdHead(b));
    Int#(14) diff = signExtend(ea) - signExtend(eb);
    Int#(14) adiff = (diff < 0) ? -diff : diff;
    Bool aBig = (diff >= 0);
    FpDouble big = aBig ? a : b;
    FpDouble sml = aBig ? b : a;
    r.psh = (adiff > 48);
    if (adiff > 95) begin
      // "When the difference between the exponents exceeds 95 the
      // number with the lower exponent is not added."
      r.res = big;
      Bool bothZero = (a.frac == 0 && b.frac == 0);
      r.ls = (big.frac == 0 && !bothZero);
      p.early = r;
      return p;
    end else begin
      // THE DATAPATH is fpAddSumRef here and mkFpBox in the machine,
      // handed the two fractions UNSHIFTED.  Its rules, as they stood
      // here: an exact cancellation takes the larger-exponent operand's
      // sign, and on a tie the accumulator's (p.82) -- which for D+ is
      // `a`, and `a` is `big` whenever the exponents are equal; a sum
      // whose fraction sign came out negative becomes a forced zero
      // (D+MG), with `sum != 0` because an exact cancellation is not "a
      // fraction sign reversal obtained during the addition" but an
      // ordinary order-of-magnitude zero, which DOES set LS -- the same
      // guard F206A forced on the single-precision path.
      p.viaDp = True;
      p.dp = FpAddDp { fb: big.frac, fs: sml.frac, shift: unpack(truncate(pack(adiff))),
                       bigSign: big.sign, smlSign: sml.sign, tieSign: big.sign,
                       magTest: addMag, okSign: 0,
                       normalized: normalized, noisy: noisy };
      // LS (fpAddDoubleFinish): "LS is set to one when at least one
      // operand is non-zero and when the 96 bits of the result fraction
      // are zero" (p.96). LS asks about the RESULT fraction, not the
      // intermediate sum: an unnormalized add can carry out of the top
      // with all 96 low bits zero -- the carry is lost, and what lands in
      // the accumulator is 96 zeros -- so `sum` is non-zero while the
      // result fraction is not. jb_af1c F208D5 is exactly that:
      // 0xffffffffffff400000000000 plus 0x600000000000 shifted right 47
      // gives 1 followed by 96 zeros. Testing `sum` there leaves LS off
      // and the listing demands it on.  A forced zero leaves LS off: p.89
      // says that "distinguishes it from a zero sum".
      p.ctx = FpAddCtx { big: fpdHead(big), a: fpdHead(a),
                         bothZero: (a.frac == 0 && b.frac == 0),
                         psh: r.psh, accIsB: False };
      return p;
    end
  end
endfunction

// ADD DOUBLE as one step, for the same two uses as fpAdd above.
function FpdResult fpAddDouble(FpDouble a, FpDouble b, Bool normalized, Bool noisy,
                               Bool addMag);
  FpdAddPrep p = fpAddDoublePrep(a, b, normalized, noisy, addMag);
  return p.viaDp ? fpAddDoubleFinish(p.ctx, fpAddSumRef(p.dp)) : p.early;
endfunction

// ---- COMPARE (p.90-91): algebraic comparison a ? b. Returns -1/0/+1
// (accumulator low / equal / high).
// COMPARE (K/KMG/KR/KMGR, p.90).  "The two numbers are compared
// algebraically by subtraction... In the intermediate stage the
// subtraction operation is identical to ADD except for a sign
// inversion.  The result is discarded and the comparison result
// indicators rather than the arithmetic result indicators are set...
// When the exponent difference is 48 or less, A ZERO RESULT IS
// CONSIDERED AN EQUALITY, and for this case + 0 is equal to - 0."
//
// Two consequences this function used to miss, both found by jb_af1c
// F219H:
//
//   * "A zero result" is ADD's result, which is the HIGH 48 BITS of the
//     96-bit difference.  Two numbers differing only below that are
//     EQUAL to a compare.  Comparing the full 96 bits made F219H's
//     FK124-against-FPK32 come out low.
//   * Noisy mode reaches comparisons: "Since there is no stored
//     arithmetic result in a comparison operation, the normalization
//     modifier affects the operation only during noisy mode operation.
//     When noisy mode and normalized operation are specified, the
//     operand having the higher exponent, or the accumulator operand if
//     both operands have equal exponents, is extended with 48 low-order
//     ones prior to forming the intermediate difference, as in ADD."
//     So the same one-operand extension fpAdd does.
//
// Normalization on its own changes nothing here, which is why the
// difference is taken unnormalized however the modifier is set.
function Int#(2) fpCompare(FpNum a, FpNum b, Bool magnitude,
                           Bool normalized, Bool noisy);
  if (magnitude) a.sign = 0;
  // Zero fractions: "plus zero is equal to negative zero"; otherwise
  // sign, then exponent, then fraction (Fig.24), with flagged ranges
  // per p.91 (XFP > N > XFN for positive; reversed for negative).
  Bool aZero = (a.frac == 0), bZero = (b.frac == 0);
  if (a.sign != b.sign && !(aZero && bZero)) return (a.sign == 0) ? 1 : -1;
  else begin
    // Same sign (or both zero): compare magnitudes.
    Int#(2) mag = 0;
    Bit#(2) ra = isXFP(a) ? 2 : (isN(a) ? 1 : 0);
    Bit#(2) rb = isXFP(b) ? 2 : (isN(b) ? 1 : 0);
    if (a.ef == 1 || b.ef == 1) begin
      if (ra != rb) mag = (ra > rb) ? 1 : -1;
      else mag = 0;
    end else begin
      Int#(13) ea = fpExp(a), eb = fpExp(b);
      Int#(14) diff = signExtend(ea) - signExtend(eb);
      Int#(14) adiff = (diff < 0) ? -diff : diff;
      if (adiff > 48) mag = (diff > 0) ? 1 : -1;   // judged by exponent (p.90)
      else begin
        // Align and subtract.  The ones go to the higher-exponent
        // operand, or to the accumulator (`a`) on a tie, exactly as in
        // fpAdd.
        Bit#(48) ext = (normalized && noisy) ? 48'hFFFFFFFFFFFF : 48'h000000000000;
        Bool aBig = (diff >= 0);
        Bit#(96) fa = { a.frac, aBig ? ext : 48'h000000000000 };
        Bit#(96) fb = { b.frac, aBig ? 48'h000000000000 : ext };
        if (diff > 0) fb = fb >> adiff; else fa = fa >> adiff;
        Bit#(96) d96 = (fa >= fb) ? (fa - fb) : (fb - fa);
        // "a zero result is considered an equality" -- the result is
        // ADD's 48 high-order bits, not the whole 96-bit difference.
        if (d96[95:48] == 0) mag = 0;
        else mag = (fa > fb) ? 1 : -1;
      end
    end
    if (aZero && bZero) return 0;
    else return (a.sign == 0) ? mag : -mag;
  end
endfunction

// ---- Figure 32, the EXPONENT MULTIPLICATION TABLE (Ref. Manual
// p.102). XFP dominates every combination, XFN dominates N, and two
// operands of the same range tie to `a` -- which for every caller here
// is the accumulator. MULTIPLY defines the table and ADD TO EXPONENT
// is defined by reference to it: "When the exponents of either or both
// operands lie in the XFP or XFN range, the rules for exponent
// handling follow the definitions given under MULTIPLY" (p.102). Only
// meaningful when a.ef == 1 || b.ef == 1; the N/N cell of the table is
// the ordinary arithmetic each caller does on its own.
function FpNum fpExpRangeWinner(FpNum a, FpNum b) =
  (isXFP(a) || isXFP(b)) ? (isXFP(a) ? a : b) : (isXFN(a) ? a : b);

// ---- MULTIPLY (p.92): 96-bit product, exponent sum, post-normalization
// up to 96 places, ZM for a normalized order-of-magnitude zero above
// -1024.
//
// THE PRODUCT IS AN ARGUMENT SINCE 2026-11-19 (plan §1c step 5f): the
// 48 x 48 fraction product is mkFpBox's (StretchPAU.bsv), formed twelve
// multiplier bits a clock, and the box hands it to fpMulProd for the
// exponent, the normalization and the indicators.  `p` must be
// a.frac * b.frac; fpMul, below, is exactly that and is now only the
// REFERENCE mkFpBoxTb checks the box against.
function FpResult fpMulProd(FpNum a, FpNum b, Bool normalized, Bool noisy,
                            Bit#(96) p);
  FpResult r = fpNoResult(a);
  Bit#(1) sign = a.sign ^ b.sign;
  if (a.ef == 1 || b.ef == 1) begin
    // Fig.32 multiplication table: XFP dominates; XFN otherwise;
    // result fraction = unnormalized product, EF propagated.
    FpNum res = fpExpRangeWinner(a, b);
    res.frac = p[95:48];
    res.sign = sign;
    res.flags = a.flags;
    r.res = res; r.propagated = True;
    return r;
  end else begin
    Int#(14) e = signExtend(fpExp(a)) + signExtend(fpExp(b));
    // p.92: "With underflow, when EF of 1 and ES of 1 are part of the result
    // exponent, normalization of the result fraction, if specified, is
    // suppressed in order to prevent occurrence of a double carry."
    let {frac48, adj, lc} = fpNormalize96(0, p, normalized && e > -1024, noisy);
    Bool zero = (p == 0);
    let {res, gen} = fpMakeExp(e + (zero ? 0 : adj), frac48, sign, a.flags);
    if (zero) begin
      // Order-of-magnitude zero keeps the summed exponent unmodified.
      Int#(14) mag = (e < 0) ? -e : e;
      res.ef = (mag > 1023) ? 1 : 0; res.em = (mag > 1023) ? 0 : truncate(pack(mag)); res.es = (e < 0) ? 1 : 0;
      gen = (mag > 1023);
    end
    r.res = res; r.generated = gen;
    r.zm = normalized && zero && (e > -1024);
    return r;
  end
endfunction

// The combinational reference: the product formed in one step.
function FpResult fpMul(FpNum a, FpNum b, Bool normalized, Bool noisy) =
  fpMulProd(a, b, normalized, noisy, zeroExtend(a.frac) * zeroExtend(b.frac));

// Restoring division of a 96-bit dividend fraction by a 48-bit divisor
// fraction (Ref. Manual pp.93-94).  The caller pre-normalizes both, so
// the divisor's high bit is one and the quotient needs 49 bits: 48 for
// the fraction plus the one p.94 calls the "quotient overflow
// condition", which arises whenever the dividend fraction is not
// smaller than the divisor's.
//
// Ninety-six compare-subtract steps, unrolled.  That is the same class
// of thing as fpMul's combinational 48x48 multiply and fpMulDouble's
// 96-bit one, and it keeps the E-box's shape; a multi-cycle divider is
// a structural change nothing in the diagnostic asks for.
//
// >>> NOTHING IN THE CORE CALLS THIS ANY MORE (2026-11-15). <<<  The
// FPGA asked for the structural change: fpDiv and fpDivDouble now take
// the quotient and remainder as an ARGUMENT and report the dividend
// and divisor they want divided, and mkEBox's one divide box
// (StretchPAU.bsv, mkDivBox) does these same 96 steps a few per
// clock.  This function stays as the REFERENCE the box's testbenches
// are checked against, bit for bit -- and everything below about why
// it is 96 steps and what the 49th bit is still describes the box.
//
// IT IS 96 STEPS AND NOT 49, WHICH IS THE BUG jb_af1c F217A1 CAUGHT ON
// THE FIRST RUN.  Stopping after 49 iterations computes
// floor(dvd[95:47] / dvs), not floor(dvd / dvs) -- the whole 96-bit
// dividend has to be consumed.  A1 divides a value by itself and wants
// 2^48; the short loop returns 2.  The quotient still needs only 49
// bits, because dvs is pre-normalized so dvs >= 2^47 and the quotient
// is under 2^49; the leading iterations produce zero bits, so shifting
// a 49-bit accumulator left and dropping its top bit is safe until the
// final step, where the top bit is the one p.94 calls quotient
// overflow.  `rem` likewise stays below dvs and so fits in 49 bits.
function Tuple2#(Bit#(49), Bit#(49)) fpDivFrac(Bit#(96) dvd, Bit#(48) dvs);
  Bit#(49) rem = 0;
  Bit#(49) q   = 0;
  Bit#(49) d   = {1'b0, dvs};
  for (Integer i = 95; i >= 0; i = i - 1) begin
    rem = {rem[47:0], dvd[i]};
    if (rem >= d) begin
      rem = rem - d;
      q = {q[47:0], 1'b1};
    end else
      q = {q[47:0], 1'b0};
  end
  return tuple2(q, rem);
endfunction

typedef struct {
  FpNum   res;
  Bool    zd;         // zero divisor: the operation is suppressed entirely
  Bool    pf;         // partial field: unnormalized operation with LZC > 0
  Bit#(7) lzc;        // left zeros count, p.94's "excess of divisor shifting"
  Bool    generated;
  Bool    propagated;
  // WHAT THE DIVIDE BOX IS TO DIVIDE: the pre-normalized 96-bit
  // dividend fraction and 48-bit divisor fraction, i.e. exactly the
  // two arguments fpDivFrac used to be called with here.  They do not
  // depend on the `qr` argument, so the caller reads them from a first
  // evaluation, sends them to the box, and evaluates again with the
  // answer.  Meaningless (zero) when `zd`: nothing is divided.
  Bit#(96) boxDvd;
  Bit#(48) boxDvs;
  // Table 2's DATA-DEPENDENT FIXED TERMS for this operand pair, in
  // clocks (fpDivFixedClocks); the reduction loops are counted by the
  // divide box.  Meaningless when `zd`.
  Bit#(8)  boxFixed;
} FpDivResult deriving (Bits, Eq, FShow);

// >>> FLOATING-POINT DIVIDE TIME, THE PART THAT IS NOT THE REDUCTION
// LOOP (2026-11-17). <<<  Perf. Char. Vol. 1 Table 2, printed p.3-5
// (PDF 23), read at the page image:
//   PRE-EXECUTION  "2 cycles (divisor shift <= 6)"
//                  "2 cycles for each additional divisor shift of 6"
//   EXECUTION      "2 cycles (dividend shift <= 6)"
//                  "2 cycles for each additional dividend shift of 6
//                   or total of 3 cycles if dividend is all zero"
//                  "2 cycles for initial reduction loop if dividend is
//                   normalized"
//                  "3 cycles for initial dividend pass if dividend has
//                   leading zeros."
//                  [2 per additional reduction loop, 2 if the final
//                   remainder is complemented: mkPAU's divide walk]
//                  "1 cycle - all"
// `vs` and `ds` are the divisor's and the dividend's pre-normalization
// shifts exactly as fpDiv / fpDivDouble perform them (p.93), and
// `dvdTop` is the dividend's leading bit AFTER its shift: an
// unnormalized divide may leave the dividend with leading zeros (it is
// shifted no further than the divisor), which is the "3 cycles for
// initial dividend pass" case.
function Bit#(8) fpDivFixedClocks(Int#(14) vs, Int#(14) ds, Bool dvdZero, Bit#(1) dvdTop);
  function Bit#(8) per6(Int#(14) sh) =
    (sh <= 6) ? 0 : 2 * truncate(pack((sh - 6 + 5) / 6));
  Bit#(8) pre  = 2 + per6(vs);
  Bit#(8) dvdS = dvdZero ? 3 : 2 + per6(ds);
  Bit#(8) init = (dvdTop == 1) ? 2 : 3;
  return pre + dvdS + init + 1;
endfunction

// DIVIDE (/, pp.93-94).  `dvd` is the accumulator operand (the
// dividend), `dvs` the addressed operand (the divisor), already
// sign-modified.
//
// The shape p.93 describes:
//   - pre-normalize the DIVISOR always, "independent of the
//     normalization modifier", putting the shift into LZC;
//   - a zero divisor fraction suppresses everything and sets ZD, with
//     the accumulator and sign byte left alone;
//   - extend the dividend to 96 bits and shift it left -- fully if
//     normalized, otherwise by the LESSER of the divisor's shift and
//     the dividend's own requirement -- taking the same amount off LZC;
//   - divide, and if the quotient overflows add one to the dividend
//     exponent and to LZC and take the top 48 bits;
//   - quotient exponent = adjusted dividend exponent minus adjusted
//     divisor exponent.
// When either operand is flagged the fraction is developed exactly the
// same way ("the pre-normalization process follows the rules for
// unnormalized processing") and only the EXPONENT comes from p.94's
// table instead of the subtraction.
//
// `qr` IS THE DIVISION'S ANSWER, SUPPLIED FROM OUTSIDE: the 49-bit
// quotient and the remainder of r.boxDvd by r.boxDvs, which is what
// fpDivFrac returned when it was called in the middle of this
// function.  See FpDivResult's boxDvd/boxDvs.
function FpDivResult fpDiv(FpNum dvd, FpNum dvs, Bool normalized, Bool noisy,
                           Tuple2#(Bit#(49), Bit#(49)) qr);
  FpDivResult r = FpDivResult { res: dvd, zd: False, pf: False, lzc: 0,
                                generated: False, propagated: False,
                                boxDvd: 0, boxDvs: 0, boxFixed: 0 };
  if (dvs.frac == 0) begin
    // "When the indicator ZD is set to one, further processing of the
    // division is suspended and the accumulator contents remain
    // undisturbed."  The caller writes nothing at all.
    r.zd = True;
    return r;
  end else begin
  Bit#(1) sign = dvd.sign ^ dvs.sign;
  Bool flagged = (dvd.ef == 1 || dvs.ef == 1);

  // Divisor pre-normalization.  Noisy mode with a normalized quotient
  // shifts ones in rather than zeros (p.93).
  UInt#(6) vsu = countZerosMSB(dvs.frac);
  Int#(14) vs  = unpack(zeroExtend(pack(vsu)));
  Bit#(48) vf  = dvs.frac << vsu;
  if (normalized && noisy) vf = vf | ((48'b1 << vsu) - 1);
  Int#(14) ve  = fpExpFull(dvs) - vs;
  Int#(14) lzc = vs;

  // The dividend becomes a 96-bit fraction.  Normalized noisy mode
  // extends it with ones instead of zeros.
  Bit#(96) d96 = { dvd.frac, (normalized && noisy) ? 48'hFFFFFFFFFFFF : 48'h000000000000 };
  UInt#(7) dreqU = countZerosMSB(d96);
  Int#(14) dreq  = unpack(zeroExtend(pack(dreqU)));
  // "the amount of the shift is equal to the shift that occurred in
  // divisor normalization, or the left shift required for dividend
  // normalization, whichever is less" -- and when normalized, the
  // dividend is fully normalized instead.  A zero dividend shifts by
  // the LZC value only.
  Int#(14) ds = (dvd.frac == 0) ? lzc
              : (normalized && !flagged) ? dreq
              : ((vs < dreq) ? vs : dreq);
  Bit#(7) dsB = truncate(pack(ds));
  d96 = d96 << dsB;
  Int#(14) de = fpExpFull(dvd) - ds;
  lzc = lzc - ds;

  r.boxDvd = d96;
  r.boxDvs = vf;
  r.boxFixed = fpDivFixedClocks(vs, ds, dvd.frac == 0, d96[95]);
  let {q, rem} = qr;
  Bool ovf = (q[48] == 1);
  Bit#(48) qf = ovf ? q[48:1] : q[47:0];
  if (ovf) begin de = de + 1; lzc = lzc + 1; end

  FpNum res = dvd;
  Bool gen = False;
  if (flagged) begin
    // p.94's table.  A divisor in the XFN range, or an XFP divisor
    // against an N or XFN dividend, gives the divisor's exponent with
    // its sign reversed; everything else gives the dividend's.
    Int#(14) e = (isXFN(dvs) || (isXFP(dvs) && !isXFP(dvd))) ? -fpExpFull(dvs)
                                                             : fpExpFull(dvd);
    let {h, g} = fpMakeExp(e, qf, sign, dvd.flags);
    res = h;
    // "When either operand in division has EF of 1, the exponent of
    // the result always has a propagated EF of 1."
    res.ef = 1;
    r.propagated = True;
  end else begin
    let {h, g} = fpMakeExp(de - ve, qf, sign, dvd.flags);
    res = h; gen = g;
    if (normalized && res.frac != 0) begin
      let {f48, adj, lc} = fpNormalize96(0, {res.frac, 48'b0}, True, noisy);
      let {h2, g2} = fpMakeExp(fpExpFull(res) + adj, f48, sign, dvd.flags);
      res = h2; gen = gen || g2;
    end
  end
  r.res = res;
  r.generated = gen;
  // "This indicator is turned on when unnormalized operation is
  // specified, if the left zeros counter (LZC) is greater than zero."
  r.pf  = !normalized && (lzc > 0);
  r.lzc = (lzc < 0) ? 0 : truncate(pack(lzc));
  return r;
  end
endfunction

// MULTIPLY DOUBLE (D*, Ref. Manual p.97): "The operation is the same
// as MULTIPLY, except that the 96-bit product fraction is placed in
// accumulator bits 12-107." So the two 48-bit fractions still make a
// 96-bit product, but nothing is discarded off the right end -- where
// MULTIPLY keeps p[95:48] and drops the rest, D* keeps all of it --
// and the normalization MULTIPLY applies to the high half applies to
// the whole 96 bits (fpNormalize96Wide, whose vacated low-order bits
// are exactly where noisy mode's one-bits belong).
//
// Accumulator bits 108-127 are outside the product field and are left
// alone; jb_af1c F214XB checks that with a CT0101 over R 44-63.
//
// Everything else -- Fig.32's exponent table on a flagged operand, the
// summed exponent otherwise, the order-of-magnitude-zero rule, ZM --
// is MULTIPLY's, so the two arms below mirror fpMul line for line.
//
// The product is an argument, as for fpMulProd above (mkFpBox forms it);
// fpMulDouble, below, is the one-step reference.
function FpdResult fpMulDoubleProd(FpNum a, FpNum b, Bool normalized, Bool noisy,
                                   Bit#(96) p);
  FpDouble z = FpDouble { ef: a.ef, em: a.em, es: a.es, frac: 0,
                          sign: a.sign, flags: a.flags };
  FpdResult r = FpdResult { res: z, lc: False, ls: False, psh: False,
                            generated: False, propagated: False, zm: False };
  Bit#(1) sign = a.sign ^ b.sign;
  if (a.ef == 1 || b.ef == 1) begin
    // Fig.32: XFP dominates; XFN otherwise; ties to the accumulator.
    // The product fraction is unnormalized and EF is propagated.
    FpNum w = fpExpRangeWinner(a, b);
    r.res = FpDouble { ef: w.ef, em: w.em, es: w.es, frac: p,
                       sign: sign, flags: a.flags };
    r.propagated = True;
    return r;
  end else begin
    Int#(14) e = signExtend(fpExp(a)) + signExtend(fpExp(b));
    // Suppressed on underflow, as in fpMulProd (pp.97-98).
    let {frac96, adj, lc} = fpNormalize96Wide(0, p, normalized && e > -1024, noisy);
    Bool zero = (p == 0);
    let {h, gen} = fpMakeExp(e + (zero ? 0 : adj), 48'b0, sign, a.flags);
    if (zero) begin
      // Order-of-magnitude zero keeps the summed exponent unmodified,
      // as in fpMul. Nothing in F214X reaches this: XA1's zero product
      // is on the flagged path above, and XA2/XA3 are both non-zero.
      Int#(14) mag = (e < 0) ? -e : e;
      h.ef = (mag > 1023) ? 1 : 0;
      h.em = (mag > 1023) ? 0 : truncate(pack(mag));
      h.es = (e < 0) ? 1 : 0;
      gen = (mag > 1023);
    end
    r.res = FpDouble { ef: h.ef, em: h.em, es: h.es, frac: frac96,
                       sign: sign, flags: a.flags };
    r.generated = gen;
    r.zm = normalized && zero && (e > -1024);
    return r;
  end
endfunction

function FpdResult fpMulDouble(FpNum a, FpNum b, Bool normalized, Bool noisy) =
  fpMulDoubleProd(a, b, normalized, noisy, zeroExtend(a.frac) * zeroExtend(b.frac));

// Square root of a 48-bit FRACTION, to 48 bits (Ref. Manual p.93).
// The radicand is the fraction extended with 48 low-order zeros --
// "during the process the fraction is extended with low-order zeros"
// -- so this is the integer square root of a 96-bit value, and the
// classic restoring bit-by-bit method gives one root bit per step.
//
// `rem` stays at or below twice the root so far, hence under 2^49
// before its shift and under 2^51 after; the trial subtrahend is under
// 2^50.  Fifty-two bits covers both.
// The root of a 96-bit radicand.  p.95 has the fraction being 48 OR 49
// bits -- 49 when an odd exponent has forced a right shift -- so the
// radicand cannot be held in a Bit#(48) without losing the shifted-out
// bit.  It is passed in already scaled: a 48-bit fraction F is
// {F, 48'b0}, and the 49-bit form is that shifted right one, which
// keeps the bit F would have dropped.
function Bit#(48) fpSqrt96(Bit#(96) n);
  Bit#(52) rem = 0;
  Bit#(48) root = 0;
  for (Integer i = 47; i >= 0; i = i - 1) begin
    rem = { rem[49:0], n[2*i+1], n[2*i] };
    Bit#(52) trial = zeroExtend({ root, 2'b01 });
    if (rem >= trial) begin
      rem  = rem - trial;
      root = { root[46:0], 1'b1 };
    end else
      root = { root[46:0], 1'b0 };
  end
  return root;
endfunction

// The 48-bit entry point, kept for callers with an even exponent.
function Bit#(48) fpSqrt48(Bit#(48) frac) = fpSqrt96({ frac, 48'b0 });

typedef struct {
  FpNum   res;         // the value stored: exponent, fraction, sign
  Bool    ir;          // imaginary root: the radicand's sign is negative
  Bool    generated;
  Bool    propagated;
} FpSqrtResult deriving (Bits, Eq, FShow);

// STORE ROOT (SRT, pp.93 and 95).  "The square root of the operand in
// the left half of the accumulator is placed in the storage location
// specified by the effective address.  The entire accumulator and its
// sign byte remain unchanged."
//
// p.93 for the N range: "The exponent is divided by two.  When the
// exponent is odd, a one is added to the exponent prior to the
// division and the fraction is shifted right one position."  That
// keeps the value the same -- halving the fraction and adding one to
// the exponent cancel -- and leaves an even exponent to halve.
//
// AND FOR THE FLAGGED RANGES THE SHIFT HAPPENS BUT THE ADDITION DOES
// NOT: "the result exponent is the same as the operand exponent...
// Note that when the operand exponent is odd the fraction is shifted
// one position to the right prior to taking the square root.  However,
// the exponent is not modified as a result of the shift for operands
// in the XFP or XFN range."  jb_af1c F218A5 is exactly that case --
// FK126 at +1791, an odd exponent, whose answer keeps +1791.
//
// The sign modifiers do two different jobs here (p.93): the ABSOLUTE
// one is applied to the accumulator sign BEFORE the extraction and
// governs whether IR can come on, and the NEGATIVE one is applied to
// the RESULT "as in the store operation" -- so the stored sign is just
// the negative modifier, positive when it is zero.
function FpSqrtResult fpSqrt(FpNum a, Bit#(1) absSign, Bit#(1) negSign,
                             Bool normalized);
  Bit#(1) radicand = (absSign == 1) ? 0 : a.sign;
  Int#(14) e  = fpExpFull(a);
  Bool flagged = (a.ef == 1);
  // THE RADICAND IS 48 OR 49 BITS, p.95 verbatim: "When the exponent is
  // odd, a one is added to the exponent prior to the division and the
  // fraction is shifted right one position.  Subsequently, the square
  // root of the 48- OR 49-BIT FRACTION is obtained."
  //
  // This used to shift a Bit#(48) right one, which drops the bit that
  // leaves the bottom -- so a radicand whose only fraction bit was at
  // IBM 59 came back with a root of zero.  The PAU GATES ROUTINE's
  // SRTE30 is built to catch exactly that and says so in its own error
  // message, "SHIFT R1-BIT LOST": it loads a single bit at IBM 59, adds
  // a one into IBM 10 to make the exponent odd, and halts if the root
  // is zero.  Shifting the 96-bit radicand instead keeps the bit as the
  // 49th, which is what the manual's "48- or 49-bit" means.
  //
  // Nothing with an even exponent changes, and nothing with an odd
  // exponent and an EVEN fraction changes either: only an odd fraction
  // has a bit to lose.
  Bit#(96) rad = { a.frac, 48'b0 };
  if (pack(e)[0] == 1) begin
    rad = rad >> 1;
    if (!flagged) e = e + 1;
  end
  Bit#(48) q = fpSqrt96(rad);
  Int#(14) re = flagged ? e : (e >> 1);   // arithmetic shift: e is even here
  let {h, gen} = fpMakeExp(re, q, negSign, a.flags);
  FpNum res = h;
  // HALF OF MINUS ZERO IS MINUS ZERO.  The exponent went through an integer,
  // which has one zero.  No page says it; IBM's random square root test
  // (jb_af1c PDF pp.281-282, SRT(U)) compares all 60 bits and wants the sign
  // kept (docs/model_vs_manual.md case 13: DERIVED).  SRT(N) of such a number
  // is not decided by that test and is as it was.
  if (!normalized && !flagged && a.em == 0) res.es = a.es;
  if (normalized && !flagged && res.frac != 0) begin
    // "No noisy mode 1-bits are entered when normalizing and noisy
    // mode are specified", so this normalization is never noisy.
    let {f48, adj, lc} = fpNormalize96(0, {res.frac, 48'b0}, True, False);
    let {h2, g2} = fpMakeExp(fpExpFull(res) + adj, f48, negSign, a.flags);
    res = h2; gen = gen || g2;
  end
  return FpSqrtResult { res: res, ir: (radicand == 1),
                        generated: gen, propagated: flagged };
endfunction

typedef struct {
  FpNum    res;        // quotient: exponent, high 48 fraction bits, sign
  Bit#(1)  q49;        // the 49th quotient bit -> accumulator IBM 60
  FpNum    rem;        // remainder for RM (word 13); its sign is the
                       // ORIGINAL accumulator sign, per p.94
  Bool     zd;
  Bool     pf;
  Bool     lc;
  Bool     ru;        // remainder underflow: the REMAINDER exponent is
                      // <= -1024 by GENERATION, not by propagation
  Bit#(7)  lzc;
  Bool     generated;
  Bool     propagated;
  // The divide box's operands, as in FpDivResult.
  Bit#(96) boxDvd;
  Bit#(48) boxDvs;
  Bit#(8)  boxFixed;   // as in FpDivResult
} FpDivDblResult deriving (Bits, Eq, FShow);

// DIVIDE DOUBLE (D/, p.94).  "The operand in the accumulator bits
// 0-107, the dividend, is divided by the operand specified by the
// effective address, the divisor. ... The quotient exponent and
// fraction replace accumulator bits 0-60.  Accumulator bits 61-107 are
// set to zero. ... Accumulator bits 108-127 remain unchanged.  The
// remainder is placed in the remainder register, RM address 13.  The
// original accumulator sign becomes the sign of the remainder RM
// register bit 60.  The flag bits 61-63 of the remainder register are
// set to zero."
//
// Everything before the writeback is DIVIDE's, with one difference and
// one addition.  The difference: the dividend is the accumulator's own
// 96-bit fraction rather than a 48-bit one extended with zeros.  The
// addition: a FORTY-NINTH quotient bit, which is what makes the
// accumulator field 0-60 rather than 0-59, and the remainder.
//
// THE 49TH BIT IS ONE MORE RESTORING STEP.  On a quotient overflow the
// 49-bit quotient is shifted right one and the bit shifted out is the
// 49th; otherwise it is the next bit the division would have produced,
// obtained from the remainder fpDivFrac already returns.  jb_af1c
// F217WA checks it in all seven sub-tests and expects zero in every
// one -- all seven divisions are exact -- so which of the two readings
// applies is not pinned there.
//
// THE REMAINDER EXPONENT follows the quotient's split: when either
// operand is flagged it is the DIVIDEND's own exponent, and otherwise
// it is the adjusted dividend exponent (the quotient overflow's +1
// included) less 48, the remainder being what is left after 48
// quotient bits.  F217WA4 and WA5 are what pin the unflagged half:
// they want -46 and -47 from dividends at +2.
// `qr` is the division's answer supplied from outside, as in fpDiv.
function FpDivDblResult fpDivDouble(FpDouble dvd, FpNum dvs, Bool normalized, Bool noisy,
                                    Tuple2#(Bit#(49), Bit#(49)) qr);
  FpNum z = fpdHead(dvd);
  FpDivDblResult r = FpDivDblResult { res: z, q49: 0, rem: z, zd: False, pf: False,
                                      lc: False, ru: False, lzc: 0, generated: False,
                                      propagated: False, boxDvd: 0, boxDvs: 0,
                                      boxFixed: 0 };
  if (dvs.frac == 0) begin
    r.zd = True;
    return r;
  end else begin
  Bit#(1) sign = dvd.sign ^ dvs.sign;
  Bool flagged = (dvd.ef == 1 || dvs.ef == 1);

  UInt#(6) vsu = countZerosMSB(dvs.frac);
  Int#(14) vs  = unpack(zeroExtend(pack(vsu)));
  Bit#(48) vf  = dvs.frac << vsu;
  if (normalized && noisy) vf = vf | ((48'b1 << vsu) - 1);
  Int#(14) ve  = fpExpFull(dvs) - vs;
  Int#(14) lzc = vs;

  Bit#(96) d96  = dvd.frac;
  UInt#(7) dreqU = countZerosMSB(d96);
  Int#(14) dreq  = unpack(zeroExtend(pack(dreqU)));
  Int#(14) ds = (d96 == 0) ? lzc
              : (normalized && !flagged) ? dreq
              : ((vs < dreq) ? vs : dreq);
  Bit#(7) dsB = truncate(pack(ds));
  d96 = d96 << dsB;
  // NOISY MODE REACHES A DOUBLE DIVIDEND HERE AND NOWHERE ELSE.
  // Single DIVIDE gives its 48-bit dividend a 96-bit form by extending
  // it with ones (see fpDiv above); a DOUBLE dividend is already 96
  // bits wide, so the only positions noisy mode can fill are the ones
  // this pre-division normalization shift vacates.  p.87's rule is
  // that ones, not zeros, enter the low-order positions vacated by a
  // left shift, and this shift is one.  Without it jb_af1c F219Y's
  // 49th quotient bit comes out zero, which is precisely the symptom
  // the listing names: "NOISY MODE FAILED IF 49TH QUOT BIT NOT A ONE".
  if (normalized && noisy && ds > 0) d96 = d96 | ((96'b1 << dsB) - 1);
  Int#(14) de = fpExpFull(fpdHead(dvd)) - ds;
  lzc = lzc - ds;

  r.boxDvd = d96;
  r.boxDvs = vf;
  r.boxFixed = fpDivFixedClocks(vs, ds, dvd.frac == 0, d96[95]);
  let {q, rem} = qr;
  Bool ovf = (q[48] == 1);
  Bit#(48) qf = ovf ? q[48:1] : q[47:0];
  // The 49th quotient bit, accumulator IBM 60 -- p.99: "the quotient
  // exponent and fraction replace accumulator bits 0-60".  When the
  // quotient overflowed those 49 bits are already in hand and the last
  // of them IS that bit; otherwise it takes one more restoring step.
  Bit#(49) rem2 = {rem[47:0], 1'b0};
  Bool take = (rem2 >= {1'b0, vf});
  Bit#(1) b49 = ovf ? q[0] : (take ? 1'b1 : 1'b0);
  // THE REMAINDER BELONGS TO THE 48-BIT QUOTIENT, not to the 49-bit
  // one.  p.99, verbatim: "the remainder may be 48 or 49 bits AFTER A
  // 48-BIT QUOTIENT IS DEVELOPED.  In normalized operation, the entire
  // remainder is normalized and in the case of 49 significant bits,
  // the low-order bit is discarded ... If the low-order 49th bit
  // dropped in storing is a one, the lost carry indicator (LC) is
  // turned on."
  //
  // When the quotient overflowed, the stored 48 bits are q[48:1] and
  // the divide has consumed one further quotient bit, q[0].  The
  // residue that matches the 48-bit quotient is therefore rem with
  // that one divisor added back, a 49-bit quantity; its top bit says
  // whether the remainder has 49 significant bits, in which case the
  // low-order bit is the one p.99 discards.  This function used to
  // store the residue left AFTER the 49th bit was taken, which is a
  // different number and is what F219Y caught.
  Bit#(49) r48 = {1'b0, rem[47:0]} + ((ovf && q[0] == 1) ? {1'b0, vf} : 49'b0);
  // p.100: "When the divisor fraction is equal to or smaller than the 48
  // high-order bits of the dividend fraction, a remainder of 49 bits is
  // obtained.  Otherwise a 48-bit remainder fraction is obtained."  Held
  // as 49 bits either way; a 48-bit one has a zero below it.
  Bit#(49) r49 = ovf ? r48 : { rem[47:0], 1'b0 };
  // "When normalized operation is specified, the remainder is normalized"
  // (p.100), by as many places as it takes: Figure 30 example 3 moves it
  // three.  No ones enter in noisy mode (Figure 30 example 1, nm-N, -4.110).
  // With a propagated EF normalization "is suppressed" (p.100).  A zero
  // remainder is left alone (jb_af1c F217WA4).
  UInt#(6) rz = (normalized && !flagged && r49 != 0) ? countZerosMSB(r49) : 0;
  Bit#(49) rn = r49 << rz;
  Bit#(48) remFrac = rn[48:1];
  Int#(14) rexpAdj = -unpack(zeroExtend(pack(rz)));
  // The bit lost in storing.  The remainder need not have a leading one:
  // Figure 30 example 3, unnormalized, is .000 with L beside it.  Only "when
  // unnormalized division is specified" (p.101): Figure 30 example 1 loses a
  // one in its N row too and has no L there.  p.99 reads as both; the owner
  // chose p.101, 2026-12-25 (docs/model_vs_manual.md 11).
  Bool remDropped = !normalized && (rn[0] == 1);
  if (ovf) begin de = de + 1; lzc = lzc + 1; end

  FpNum res = fpdHead(dvd);
  Bool gen = False;
  if (flagged) begin
    Int#(14) e = (isXFN(dvs) || (isXFP(dvs) && !isXFP(fpdHead(dvd)))) ? -fpExpFull(dvs)
                                                                     : fpExpFull(fpdHead(dvd));
    let {h, g} = fpMakeExp(e, qf, sign, dvd.flags);
    res = h; res.ef = 1;
    r.propagated = True;
  end else begin
    let {h, g} = fpMakeExp(de - ve, qf, sign, dvd.flags);
    res = h; gen = g;
  end
  r.res = res;
  r.q49 = b49;
  r.generated = gen;

  // The remainder.  p.99: unnormalized stores "the 48 high-order bits
  // of the remainder"; normalized normalizes it and drops the low bit
  // of a 49-bit one.
  //
  // THIS NOTE USED TO SAY the 49-significant-bit case was "unreachable
  // in this formulation and untested by F217WA, whose seven remainders
  // are all zero", and that LC could never fire here.  Both were true
  // of the old formulation and both are now wrong: F219Y reaches it
  // exactly -- r48 = 0x1F3EFBEFBEFC1, forty-nine significant bits,
  // low-order bit one -- and it was the block that showed the old
  // formulation was computing the residue of the wrong quotient.
  // "Unreachable" was a statement about what had been transcribed, not
  // about the machine, and it expired when a block arrived.
  Int#(14) rexp = flagged ? fpExpFull(fpdHead(dvd)) : (de - 48 + rexpAdj);
  let {rh, rg} = fpMakeExp(rexp, remFrac, dvd.sign, 3'b0);
  r.rem = rh;
  // REMAINDER UNDERFLOW (RU, indicator 34): the remainder exponent has
  // gone at or below -1024 by GENERATION.  jb_af1c F217WE is built to
  // separate that from a merely propagated flag: WE1 divides FK98
  // (-1021) by FK97 (-1022), both unflagged, so the remainder exponent
  // is the adjusted dividend exponent less 48 = -1070 and RU must come
  // on; WE2 uses F217WA1's flagged pair, whose remainder exponent is
  // the dividend's own +1028 -- EF of 1 but PROPAGATED and positive --
  // and RU must stay off.  fpMakeExp's generated flag with es == 1 is
  // exactly that distinction.
  r.ru = rg && (rh.es == 1);
  // p.99 again: LC comes on when the discarded 49th bit was a one.
  // F219Y does not branch on LC, so this line is on the manual's
  // authority alone and no transcribed block pins it yet.
  r.lc = remDropped;

  r.pf  = !normalized && (lzc > 0);
  r.lzc = (lzc < 0) ? 0 : truncate(pack(lzc));
  return r;
  end
endfunction

// The earlier FpResult fpDiv that stood here has been removed.  It was
// dead code -- never in the executor's `known` list -- and its flagged
// table was wrong in a way jb_af1c F217A3 catches: it tested the
// DIVIDEND's range first, so an XFN dividend over an XFP divisor kept
// the dividend's exponent, where p.94 gives it the divisor's exponent
// with the sign reversed.  A3 is exactly that case (FK86 -1791 over
// FK59 +1024) and demands FK60's -1024.  fpDiv above is the
// replacement; see its header for the rules it follows.

// Exponent range indicator selection for a result (p.85-86): returns
// which of XPFP / XPO / XPH / XPL / XPU applies (as a 5-bit one-hot in
// that order), given propagated/generated flags.
function Bit#(5) fpRangeBits(FpNum res, Bool generated, Bool propagated);
  if (res.ef == 1) begin
    if (propagated && res.es == 0) return 5'b10000;        // XPFP
    else if (generated && res.es == 0) return 5'b01000;    // XPO
    else if (generated && res.es == 1) return 5'b00001;    // XPU
    else return 0;                                          // propagated XFN: none listed
  end else if (res.es == 0) begin
    if (res.em[9] == 1) return 5'b00100;                    // XPH: 1024 > E >= 512
    else if (res.em[8:6] != 0) return 5'b00010;             // XPL: 512 > E >= 64
    else return 0;
  end else return 0;
endfunction

endpackage
