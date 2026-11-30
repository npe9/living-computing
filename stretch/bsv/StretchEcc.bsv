// StretchEcc.bsv -- the storage word's error checking and correcting
// (ECC) bits: generation on the way into core storage, and the check
// that corrects a single error and detects a double one on the way out
// (fidelity_plan.md A10, 2026-11-30).
//
// THE WORD.  Reference Manual (22-6530-2) printed p.7 (PDF 10): "A word
// consists of 64 information bits and 8 non-addressable redundancy bits.
// Storage and bus action is checked, and any single-bit errors are
// automatically corrected without slowing the speed of operation."
// printed p.16 (PDF 19): "The extra 8 bits are check bits, not available
// to the programmer, which permit single-error correction and double-
// error detection."
//
// THE CODE.  R23-9695, 7030 CE Introduction to Programming Vol. 3
// (1961), §7.5 "The 7030 Error Correction Code", printed pp.43-45 (PDF
// 43-45) and Figure 7.5-1 "ECC bit-generation for each data bit" (PDF
// 46, read in the page image):
//   * "The ECC scheme uses seven ECC bits and one total parity bit. The
//     ECC bits are labeled C0, C1, C2, C4, C8, C16, C32, and CT
//     (parity)." (p.45)
//   * each data bit contributes "an amount equal to the position of
//     that bit in the data word" (p.43): C1, C2, ... C32 are the bits
//     of the position's binary number.  Figure 7.5-1 draws exactly that
//     -- C1 on every odd position, C2 on pairs, C4 on the right half of
//     every byte, C8 on bytes 2, 4, 6, 8, C16 on 16-31 and 48-63, C32 on
//     32-63.
//   * "C0 covers the first 33 bits of the data word ... so that each
//     data bit is covered by at least two ECC bits" (p.45); the figure's
//     C0 line runs from position 0 through 32.
//   * "position 0 is covered by C32 as well as C0 ... position 32, an
//     even number, is covered by C1.  This is a special case to provide
//     a method of distinguishing a data error in position 32 from a data
//     error in position 0." (p.45; the figure's short C32 tick at
//     position 0.)
//   * CT "is actually used as a parity bit for the entire word,
//     including the seven normal ECC bits.  An odd parity is used for
//     this purpose in the 7030." (p.44)
//   * a single error: the ECC differs and the total parity differs; a
//     double error: "the ECC bits differ but the parity bits are alike"
//     (p.45).  "The 7030 does correct single ECC bit errors." (p.45)
//
// WHAT IS INFERRED (labelled; none of it is visible to a program):
//   * the polarity of C0-C32.  p.44's worked example uses odd parity
//     ("Using odd parity, consider the ECC bits required"), and CT is
//     stated odd; C0-C32 are taken odd too.  INFERENCE.
//   * where the eight bits sit in the 72-bit word.  Figure 7.5-1 numbers
//     the positions 0-71 with the check bits in 64-71 (section 9) and
//     lists them C0, C1, C2, C4, C8, C16, C32, CT top to bottom; this
//     model puts them in that order in positions 64-71.  INFERENCE (the
//     figure does not draw which position carries which bit; the ECC-
//     mode tape byte comes FIRST, Ref. Manual printed p.128, which is
//     the exchange's recording format, not the storage word's).
//   * whether a syndrome that is neither zero, a data position nor a
//     single check bit, with total parity changed (an odd number of
//     errors, three or more), is reported as uncorrectable.  The pages
//     speak only of single and double errors; this model reports it as
//     uncorrectable rather than inverting some bit.  INFERENCE.
//
// BIT NUMBERING.  IBM bit n of a data word is model bit 63-n, as
// everywhere in this model.  The check byte is Bit#(8) with C0 at model
// bit 7 (IBM position 64) down to CT at model bit 0 (IBM position 71),
// so a 72-bit storage word {data, check} has IBM position n at model
// bit 71-n throughout.

package StretchEcc;

import StretchTypes::*;

// The C1..C32 coverage of data position p (0-63) is p's own binary
// number; C0 covers 0-32; position 0 adds C32 and position 32 adds C1.
// Returned as {C1, C2, C4, C8, C16, C32} in that bit order, MSB = C1
// would read backwards, so the syndrome is kept as a NUMBER: bit k of
// the result is C(2^k).
function Bit#(6) eccPosCode(Integer p);
  Bit#(6) c = fromInteger(p);       // C1 = bit 0 ... C32 = bit 5
  if (p == 0)  c = 6'b100000;        // C32 (p.45)
  if (p == 32) c = 6'b100001;        // C32 by its number, C1 by p.45
  return c;
endfunction

function Bool eccC0Covers(Integer p) = (p <= 32);

// The eight check bits for a 64-bit data word, odd parity throughout.
function Bit#(8) eccGen(Word64 d);
  Bit#(6) x = 0;    // even-parity sums of C1..C32 (bit k = C(2^k))
  Bit#(1) x0 = 0;   // even-parity sum of C0
  for (Integer p = 0; p < 64; p = p + 1)
    if (d[63 - p] == 1) begin
      x = x ^ eccPosCode(p);
      if (eccC0Covers(p)) x0 = x0 ^ 1;
    end
  // Odd parity: each check bit makes its group's count of ones odd.
  Bit#(6) c  = ~x;
  Bit#(1) c0 = ~x0;
  // {C0, C1, C2, C4, C8, C16, C32} = IBM positions 64-70.
  Bit#(7) seven = {c0, c[0], c[1], c[2], c[3], c[4], c[5]};
  // CT: odd parity over all 71 other positions.
  Bit#(1) ct = ~(reduceXor(d) ^ reduceXor(seven));
  return {seven, ct};
endfunction

// What the I checker found.
typedef enum { EccClean, EccCorrected, EccUncorrectable } EccStatus
  deriving (Bits, Eq, FShow);

// Check a 72-bit storage word: the (possibly corrected) data and what
// was found.  An uncorrectable word is returned UNALTERED: "When the
// exchange encounters a double error, the bits of the word, including
// the ECC bits, are not altered" (Ref. Manual printed p.128, PDF 131 --
// the exchange's rule; the CPU's I checker is taken to do the same, as
// no page has it invert anything it cannot locate.  INFERENCE).
function Tuple2#(Word64, EccStatus) eccCheck(Word64 d, Bit#(8) chk);
  Bit#(8) gen = eccGen(d);
  // The syndrome: which of C0..C32 disagree, and whether total parity
  // changed (the stored word's 72 bits must hold an odd count of ones).
  Bit#(7) syn7 = gen[7:1] ^ chk[7:1];
  Bool parityChanged = (reduceXor(d) ^ reduceXor(chk)) == 0; // even = changed
  // As a number: bit k = C(2^k), and C0 apart.
  Bit#(6) sx = {syn7[0], syn7[1], syn7[2], syn7[3], syn7[4], syn7[5]};
  Bit#(1) s0 = syn7[6];
  Word64 out = d;
  EccStatus st = EccClean;
  if (syn7 == 0 && !parityChanged)
    st = EccClean;
  else if (!parityChanged)
    st = EccUncorrectable;          // ECC differs, parity alike: double
  else if (syn7 == 0)
    st = EccCorrected;              // CT itself flipped
  else begin
    // A single error: a data position whose code matches, or one check
    // bit alone (countOnes == 1).
    Bool found = False;
    for (Integer p = 0; p < 64; p = p + 1)
      if (!found && sx == eccPosCode(p) && s0 == (eccC0Covers(p) ? 1 : 0)) begin
        found = True;
        out[63 - p] = ~d[63 - p];
      end
    if (found || countOnes(syn7) == 1) st = EccCorrected;
    else st = EccUncorrectable;     // three or more: see the header
  end
  return tuple2(out, st);
endfunction

endpackage
