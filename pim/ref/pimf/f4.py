"""pimf: the routines F4's counted run adds (docs/pu_fast_plan.md F4,
second milestone, 2026-12-08; ref/pu/readme/f4.md).  See pimf.py for the
labels.

Written from the built-ins' contracts (VPIM, PDSS, the PIMOS manual), NOT
from the held words, so that the compare with ref/pu at every routine
boundary is not circular.  Where the held words decide something the
contract leaves open (the in-place update, the scratch registers), the
routine follows the words and says so (HELD-derived); where they
disagree with VPIM / PDSS, that is a FINDING in f4.md, never an
assumption added here to match.

Arms not run raise Unreached.
"""
import pimf
from pimf import routine, Unreached, fmt, INT, STRG, UNDF, REF
from guards import free_refo
from vector import second_w4, body_operand, vector_parts, string_parts

# The 16 operations, op(S1, S2) element by element: VPIM
# klb_body_blt_struct.psl.c kblt_b_binary_string_operation's table
# (1373-1389: input (S2, S1), output; HELD-SOURCE), the same as the
# PIMOS manual's "General String Operations" and pimm.py STRING_OPS.
STRING_OPS = [
    lambda a, b: 0,          lambda a, b: a & b,     lambda a, b: ~a & b,
    lambda a, b: b,          lambda a, b: a & ~b,    lambda a, b: a,
    lambda a, b: a ^ b,      lambda a, b: a | b,     lambda a, b: ~(a | b),
    lambda a, b: ~(a ^ b),   lambda a, b: ~a,        lambda a, b: ~a | b,
    lambda a, b: ~b,         lambda a, b: a | ~b,    lambda a, b: ~(a & b),
    lambda a, b: -1]


def _elem(word, size, k):
    """element k of a word (element 0 at the top, as vector.string_elem)"""
    per = 32 // size
    return (word >> (32 - size * (k % per + 1))) & ((1 << size) - 1)


@routine('string_operation')
def string_operation_5400(m):
    """two cells (w4 in the second): string_operation(Op = A[x], V = A[y],
    ^NewS1 = A[z], ^NewS2 = A[w4]), the compiler's form of
    binary_string_operation(Op, S1, P1, Len, S2, P2, NewS1, NewS2) with
    V = {P1, S1, Len, P2, S2} (pimm.py i_string_operation, from
    library/compiler/blt.kl1 specialPredicate).

    Contract (VPIM kblt_b_binary_string_operation, klb_body_blt_struct.psl.c
    1315-1850, HELD-SOURCE): Op an integer 0..15, else out_of_bounds; S1,
    S2 strings, P1 + Len <= |S1|, P2 + Len <= |S2|, equal element sizes,
    else the exception; an unbound input suspends.  f_CopyStringMRB
    (f_reduce_string_ope.psl.c 123-137): S1 with its MRB off is updated IN
    PLACE (NewS1 is S1 itself), with it on a copy is made first.  Then for
    each of Len elements S1[P1 + i] := Op(S1[P1 + i], S2[P2 + i]); the
    reads are not affected by the writes when S1 and S2 overlap (the
    note at 1394-1430); NewS2 := S2.

    Run here (the counted run's shape, instruction 71; SYNTHETIC shapes in
    f4_count.py --string-ops): Op 0..15, the five-element vector, S1 with
    its MRB off, every element held directly.  The arms that raise: the
    unary (three) and shifting (four) vectors, S1 with its MRB on (the
    copy), an element that is a reference or unbound (the suspension),
    and every exception.

    HELD-derived (the held words, labelled; f4.md): the vector's five
    cells are written back as read (540c-5424, '[MAR1++] <- MDR1');
    the scratch registers at the end: R02 := the instruction word's value
    (5431 'ir' -> 5433), R06 := it + 1 (5438 rfar, then 5439's '++ rfar'),
    R03 := 0 (the copy loop's lc spent), R04 := pc + 2 (5434)."""
    w4 = second_w4(m)
    op = body_operand(m, m.x, 1)
    if op[0] != INT:
        raise Unreached('string_operation: Op %s (the suspension or the exception)' % fmt(op))
    if op[1] > 15:          # unsigned (5403's carry): a negative Op too
        raise Unreached('string_operation: Op %d (out_of_bounds, the exception)' % op[1])
    v = body_operand(m, m.y, 2)
    parts = vector_parts(m, v)
    if parts is None:
        raise Unreached('string_operation: %s is not a vector (the exception)' % fmt(v))
    base, n = parts
    if n != 5:
        raise Unreached('string_operation: a vector of %d (the unary / shifting forms) not run' % n)
    e = [m.M(base + i) for i in range(5)]
    for i, w in enumerate(e):
        if w[0] == REF and m.M(w[1])[0] == UNDF and 'so_suspend_off' not in pimf.INJECTED:
            # F4 eighteenth milestone, owner decision 25 (OBSERVED once,
            # ipl:boot/0 3853: element 1, S1, a REFo to new_string's
            # deferred output): the elements up to it written back as read
            # (540c, 572f), the tag case 4d70-4d78 -> 0df0 / 0e12 -> 572a;
            # A[y] := the vector, A[x] := Op (572d / 572e, rassy select d =
            # W1d at 572e: 'so_susp_w1d'), then the shared suspension
            # 4d80 (bodies.bb_suspend) on the four operands x, y, z, w4.
            # A REF to a bound value, a chain, a hooked variable: NOT run.
            # Injection 'so_suspend_off' (the old raise)
            import bodies
            if i and 'so_susp_w10_off' not in pimf.INJECTED:
                # F4 thirty-third milestone: 540d 'W10 <- MDR1', element 0
                # (P1), already run when a later element suspends (5430's
                # shift is not); OBSERVED on 148 steps, {INT, 0}.
                # INFERENCE, word-scoped.  Injection 'so_susp_w10_off'
                m.w10 = e[0]
            for k in range(i + 1):
                m.setM(base + k, e[k])
            m.setA(m.y, v)
            m.setA(m.x, op)
            bodies.bb_suspend(m, w, (m.x, m.y, m.z, w4))
        c = m.M(w[1]) if w[0] == REF else None
        if c is not None and c[0] in (STRG, INT) and 'so_elem_ref_off' not in pimf.INJECTED:
            # F4 eighteenth milestone (OBSERVED once, ipl:boot/0 4048, the
            # D-code 240 of the goal suspended at 3853, woken when
            # new_string's deferred goal bound S1): an element a REFo to a
            # bound string: 4d70-4d78 -> 0df0 / 0df6 -> 0e10 (the STRGo row,
            # 0e0b's twin, 'so_elem_w1d'; an INTo, boot/0 4213: 0e02, the
            # same form), 0dfb frees the REFo's cell onto
            # R19 (with VECT1o, as body_operand's) and the element is
            # written back as the string (5410).  Other tags through a REFo,
            # a REFx, a chain: NOT run.  Injection 'so_elem_ref_off'
            from guards import free_refo
            from vector import VECT1
            free_refo(m, w, VECT1)
            e[i] = w = c
        elif w[0] == REF and c[0] & ~1 == STRG and 'so_elem_strgx_off' not in pimf.INJECTED:
            # (a STRGx: 0e03, nothing freed: F4 thirty-third milestone,
            # OBSERVED ipl:boot/0 199977813; injection 'so_elem_strgx_off')
            e[i] = w = c
        elif w[0] == REF and c[0] == REF and m.M(c[1])[0] in (STRG, INT) \
                and 'so_elem_chain2_off' not in pimf.INJECTED:
            # (two REFo: both cells freed in order, 0e00 0df7-0dfa 0e10 0dfb:
            # 199977823; injection 'so_elem_chain2_off')
            from guards import free_refo
            from vector import VECT1
            v2 = m.M(c[1])
            free_refo(m, w, VECT1)
            free_refo(m, c, VECT1)
            e[i] = w = v2
        if w[0] & ~1 in (REF, UNDF) or w[0] in (0x0a, 0x0b, 0x28):
            raise Unreached('string_operation: an element %s (the suspension) not run' % fmt(w))
    p1, s1, ln, p2, s2 = e
    for w in (p1, ln, p2):
        if w[0] != INT:
            raise Unreached('string_operation: an element %s (the exception)' % fmt(w))
    for w in (s1, s2):
        if w[0] & ~1 != STRG:
            raise Unreached('string_operation: %s is not a string (the exception)' % fmt(w))
    size1, n1 = string_parts(m, s1)
    size2, n2 = string_parts(m, s2)
    if size1 != size2:
        raise Unreached('string_operation: element sizes %d, %d (the exception)' % (size1, size2))
    if p1[1] + ln[1] > n1 or p2[1] + ln[1] > n2 or p1[1] >> 31 or p2[1] >> 31 or ln[1] >> 31:
        raise Unreached('string_operation: P1 %d, Len %d, P2 %d outside (the exception)'
                        % (p1[1], ln[1], p2[1]))
    for i in range(5):
        m.setM(base + i, e[i])
    if 'so_w10_off' not in pimf.INJECTED:
        # F4 thirty-first milestone (OBSERVED ipl:boot/0 35408447: the
        # run-out's %request_resource send writes (10 : 2e) := W10 at 46bc,
        # and the last held writer of W10 before it is this routine, at
        # 35408410): 540d W10 := P1 (MDR1, the vector's element 0), 542f /
        # 5430 W10 := W10 shift_left W18 (the element size's shift), so
        # W10 = {INT, P1 * size}, the bit offset.  OBSERVED on the 86 equal
        # cases of --string-ops (P1 0..17, sizes 1, 8, 16, 32) and the
        # counted run.  INFERENCE, word-scoped: the main path only (the
        # suspension and exception arms leave W10 otherwise, not run here).
        # Injection 'so_w10_off' (W10 left as the last named writer left it)
        m.w10 = (INT, (p1[1] * size1) & pimf.M32)
    if s1[0] & 1:
        if 'so_copy_off' in pimf.INJECTED:
            raise Unreached('string_operation: S1 with its MRB on (f_CopyStringMRB\'s copy) not run')
        # F4 nineteenth milestone (OBSERVED, f4_segments starts 1282 / 2000:
        # the D-code 240, S1 a STRGx of 4000 words, Op 3, HELD 8228 words
        # 5400 .. 1ee7-1f17 ..): VPIM f_CopyStringMRB (f_reduce_string_
        # ope.psl.c 123-137): a record as new_string's, the descriptor and
        # every word copied (vector.copy_string, set_string_element's),
        # then the operation on the copy; NewS1 := {STRGo, the copy}, the
        # original and the vector's element not written.  R03 as below.
        # Injection 'so_copy_off' (the old raise)
        from vector import copy_string
        s1 = copy_string(m, s1)
    size, per = size1, 32 // size1
    mask = (1 << size) - 1
    fn = STRING_OPS[op[1]]
    b = [_elem(m.M(s2[1] + 1 + (p2[1] + i) // per)[1], size, p2[1] + i) for i in range(ln[1])]
    a = [_elem(m.M(s1[1] + 1 + (p1[1] + i) // per)[1], size, p1[1] + i) for i in range(ln[1])]
    if 'strop_low_first' in pimf.INJECTED:      # the injection: element 0 at the bottom
        a.reverse()
    words = {}
    for i in range(ln[1]):
        k = p1[1] + i
        ad = s1[1] + 1 + k // per
        w = words.get(ad, m.M(ad)[1])
        sh = size * (per - 1 - k % per)
        words[ad] = w & ~(mask << sh) & 0xffffffff | (fn(a[i], b[i]) & mask) << sh
    for ad in sorted(words):
        m.setM(ad, (INT, words[ad]))
    m.setA(m.z, s1)
    m.setA(w4, s2)
    # R02 / R06: the instruction word and + 1, its tag carried (5431 reads
    # rassy's 'ir', the whole word with its tag, decision 8's IR_S2_WORDS
    # reading; HELD-derived)
    m.setR(2, (m.cell[0], m.cell[1]))
    m.setR(6, (m.cell[0], (m.cell[1] + 1) & pimf.M32))
    # R03, the copy loop's lc at the end (HELD-derived, from the counted
    # run's shape and the SYNTHETIC shapes of f4_count.py --string-ops):
    # 554d-5554 set it to the S1 words spanned less one; Op 5 (S1 kept)
    # skips the loop and leaves it; the loops of the ops that read both
    # strings with the two element offsets in a word differing (54ba-54be,
    # one call of 555f per word) leave 1 when S1 spans two words or more;
    # every other path counts it to 0
    span = (p1[1] + ln[1] - 1) // per - p1[1] // per if ln[1] else 0
    if 'strop_r03_zero' in pimf.INJECTED:
        r03 = 0
    elif op[1] == 5:
        r03 = span
    elif op[1] not in (0, 3, 12, 15) and (p1[1] - p2[1]) % per and span:
        r03 = 1
    else:
        r03 = 0
    m.setR(3, (INT, r03))
    m.jump(m.pc + 2)



PENO_CELL = 0xa0000000      # (10 : 0) peno, this PE's number (psi/csp_after_start INIT_PENO)


def to_proc_suspend(m, n, ref, old):
    """N unbound (F4 thirty-third milestone, OBSERVED ipl:boot/0
    199286583, HELD 652 words 4caa 0d87 .. 0dd9 4d80-4dcf 4de8-4deb 4dd0-
    4dd3 4d86-4dbc; VPIM klb_fork.psl.c's explanation, HELD-SOURCE): the
    goal's arguments go into a vector, its record is used again for the
    D-code goal dcode_enqueue_processor(N, Code, Argv), hooked on N:
      b a 3-cell record (R13, {MOD, m}, {INT, pc - m}), as bb_suspend's;
      Argv of n = 9 cells: a record off R1b (the 9-16 class, 31b1's jump)
        under a 3-cell descriptor {VDESC, r}, {INT, n}, {INT, n}; the
        cells as they stand in the goal;
      the goal a: {GOAL, 3}, N's REF, {COD, label}, {VECTo, desc}; 12 :=
        {COD, [2ff]} (the OURS D-code, f4_count.dcode_to_proc_words); 13
        := R12, 14 := {VECT3o, b}, 15 := []; [N] := {HOOKx, a} through a
        REFx ({HOOKo, a} through a REFo, bb_suspend's rule);
      R10 := R1b's next, R03 := 0, R15 - 1, R16 + 1, R04 := pc + 2.
    Another arity, R1b's refill, a variable already hooked or a longer
    chain are NOT run (raised).  Injection 'to_proc_susp_off'"""
    from heap import code_module
    arity = m.M(m.pc + 1)[1] >> 24
    # (1 to 6 arguments: a short vector {VECTn, cells} off the size's list,
    # 4e39's multiway; F4 thirty-third milestone, OBSERVED ipl:boot/0
    # 199323566, 2 arguments.  Injection 'to_proc_susp_short_off')
    short = 1 <= arity <= 6 and 'to_proc_susp_short_off' not in pimf.INJECTED
    # (7 and 8: a body off the sized list, as new_vector 7's, under a
    # descriptor; 199341760.  Injection 'to_proc_susp_mid_off')
    mid = arity in (7, 8) and 'to_proc_susp_mid_off' not in pimf.INJECTED
    if not short and not mid and not 9 <= arity <= 11 or m.pc < 0xc0000000:
        raise Unreached('enqueue_goal_to_processor: the suspension with %d arguments, not run' % arity)
    r = m.R(0x1b)
    nxt = r if short or mid else m.M(r[1])
    link = m.M(nxt[1])
    refill = link == pimf.NIL and nxt[0] != pimf.ATOM and 'to_proc_susp_refill_off' not in pimf.INJECTED
    if nxt[0] == pimf.ATOM or link[0] == pimf.ATOM and not refill:
        raise Unreached("enqueue_goal_to_processor: the suspension with R1b's refill, not run")
    a = m.R(0x10)[1]
    mod = code_module(m, m.pc)
    b = m.popn(3)
    for i, w in enumerate((m.R(0x13), (pimf.MOD, mod), (INT, m.pc - mod))):
        m.setM(b + i, w)
    if short:
        from vector import _new_string_cell
        cells = _new_string_cell(m, arity)
        argv = (pimf.VECT0 + 2 * arity, cells)
    else:
        cells = m.popn(arity) if mid else r[1]
        desc = m.popn(3)
        argv = (pimf.VECT, desc)
    for i in range(arity):
        m.setM(cells + i, m.M(a + 1 + i))
    if not short:
        for i, w in enumerate(((pimf.VDESC, cells), (INT, arity), (INT, arity))):
            m.setM(desc + i, w)
    for i, w in ((0, (pimf.GOAL, 3)), (1, ref), (2, (pimf.COD, m.label())), (3, argv),
                 (12, (pimf.COD, m.M(DCODE_TO_PROC)[1])), (13, m.R(0x12)),
                 (14, (pimf.VECT0 + 6, b)), (15, pimf.NIL if old[0] == UNDF else old)):
        m.setM(a + i, w)
    m.setM(ref[1], (0x0a | ref[0] & 1, a))
    m.setA(m.x, ref)
    if 'to_proc_susp_w10_off' not in pimf.INJECTED:
        m.w10 = (INT, m.label())        # (the code's address, untagged: OBSERVED 199294507, the W10 shadow)
    m.setR(0x10, (nxt[0], nxt[1]))       # (4dd3 4d86: MAR1 as read off the list, no {HOOKo} stamp)
    m.setR(0x1b, link)
    m.setR(3, (INT, 0))                  # 4df3's copy loop run out
    if refill:
        # (4d87 -> 3349-3350 336b-3375: R1b's eight records, OBSERVED
        # 199993911, 7 arguments.  Injection 'to_proc_susp_refill_off')
        pimf.refill_records(m)
    m.setR(0x15, (m.R(0x15)[0], (m.R(0x15)[1] - 1) & pimf.M32))
    m.setR(0x16, (INT, m.R(0x16)[1] + 1))
    m.jump(m.pc + 2)
    raise pimf.InstrEnd()


DCODE_TO_PROC = 0x2ff       # the cell 4dcc / 4dcd name


@routine('enqueue_goal_to_processor')
def enqueue_goal_to_processor_4c67(m):
    """two cells: enqueue_goal_to_processor x, label, the arity in the next
    cell's top byte (pimm.py i_enqueue_goal_to_processor; VPIM
    klb_enqueue_to_processor, klb_fork.psl.c 406-497, and i_ExecEnqueue
    1087-1121, HELD-SOURCE): the goal record R10 takes the arity and the
    code; the target processor N = A[x] equal to this PE's number
    (D_PE_Number; here peno, (10 : 0)) pushes the goal on this PE's stack
    (f_PushGoalToStack), another N sends it (f_SendGoalToPE_in_cluster).

    Run here (instruction 83 on boot0, N = peno = 0; SYNTHETIC shapes in
    f4_count.py --to-processor): N an integer equal to peno, pstr clear.
    The held words (4c67-4c71, then 4c12 / 4c25-4c2e / 4c13-4c15, the
    requeue part of the slit arm) write the record as enqueue_goal does,
    with cell 13 := R12, the current goal's priority (4c27, SC2F e with
    WRBF = R(10 | EM2); HELD-derived; VPIM's s_PutProcessorIdGoalRecord
    puts the processor number into the record instead: see f4.md), and
    end at pc + 2.  Raise: N not an integer (the dereference 4caa / the
    suspension), N not this PE (the send), pstr not clear (4c28's test),
    R1b's refill."""
    n = m.A(m.x)
    if n is not None and n[0] & ~1 == REF and 'to_proc_susp_off' not in pimf.INJECTED:
        e, refs = n, []
        while e[0] & ~1 == REF and len(refs) < 3:
            refs.append(e)
            e = m.M(e[1])
        # (a variable other goals wait on, HOOKo / HOOKx: the old hook into
        # the goal's link, as bb_suspend's; F4 thirty-third milestone,
        # OBSERVED ipl:boot/0 199347698.  Injection 'to_proc_susp_hook_off')
        if len(refs) == 1 and (e[0] == UNDF or e[0] & ~1 == pimf.HOOK
                               and 'to_proc_susp_hook_off' not in pimf.INJECTED):
            to_proc_suspend(m, n, refs[-1], e)
        if e[0] & ~1 == INT and len(refs) == 1 and n[0] == REF | 1:
            # (one REFx to an integer, the D-code goal woken: OBSERVED
            # 199286747, HELD 29 words .. 0da4 4cab 4cac 4c69 ..: A[x] as
            # it is, nothing freed; R03 := 1, 0d87's operand number)
            m.setR(3, (INT, 1))
            n = (INT, e[1])
        elif e[0] == INT and len(refs) == 1 and 'to_proc_refo_off' not in pimf.INJECTED:
            # (one REFo: its cell freed by 0d95, {VECT1o, cell}, A[x] as it
            # is: 199842506, HELD 30 words; injection 'to_proc_refo_off')
            free_refo(m, refs[0], pimf.VECT0 + 2)
            m.setR(3, (INT, 1))
            n = e
    if n is None or n[0] != INT:
        raise Unreached('enqueue_goal_to_processor: N %s (4caa, the suspension) not run' % fmt(n))
    peno = m.M(PENO_CELL)
    if peno is None or peno[0] != INT:
        raise Unreached('enqueue_goal_to_processor: peno (10 : 0) %s' % fmt(peno))
    if n[1] != peno[1] and 'to_proc_any_pe' not in pimf.INJECTED:
        raise Unreached('enqueue_goal_to_processor: N %d is not this PE (%d): the send not run'
                        % (n[1], peno[1]))
    # (bit 16, a goal above waiting: the same words, 4c28 4c29 4c2e: F4
    # thirty-third milestone, OBSERVED ipl:boot/0 199826629; injection
    # 'to_proc_high_prio_off')
    if m.s.w1f[1] & ~(0 if 'to_proc_high_prio_off' in pimf.INJECTED else pimf.PSTR_HIGH_PRIO):
        raise Unreached('enqueue_goal_to_processor: pstr %x (4c28\'s event test) not run'
                        % m.s.w1f[1])
    arity = m.M(m.pc + 1)[1] >> 24
    g = m.R(0x10)
    a = g[1]
    m.setM(a, (pimf.GOAL, arity))
    m.setM(a + 12, (pimf.COD, m.label()))
    if 'to_proc_cell13_off' not in pimf.INJECTED:
        m.setM(a + 13, m.R(0x12))
    m.setM(a + 14, m.R(0x13))
    m.setM(a + 15, m.R(0x14))
    m.setR(0x14, (g[0], a))
    if 'to_proc_w10_off' not in pimf.INJECTED:
        # F4 thirty-third milestone: the label as an INT, read back at 4c71
        # 'MAR1 <- W10' (mekbn rtl); OBSERVED at ipl:boot/0 211 ({INT,
        # e0001a95}).  INFERENCE, word-scoped.  Injection 'to_proc_w10_off'
        m.w10 = (INT, m.label())
    nxt = m.R(0x1b)
    link = m.M(nxt[1])
    if link[0] == pimf.ATOM and link != pimf.NIL:
        raise Unreached('enqueue_goal_to_processor: an R1b link %s not run' % fmt(link))
    m.setR(0x10, (g[0], nxt[1]))
    if link == pimf.NIL:
        pimf.refill_records(m)           # 3350, as elsewhere (INFERENCE here until a run takes it)
    else:
        m.setR(0x1b, link)
    crr = m.R(0x15)
    # (R15's tag as it stands: 4c6b 'R15 <- as1_3 - YR'; {GOAL} was the one
    # case before, {INT} at ipl:boot/0 199286747)
    m.setR(0x15, (crr[0], (crr[1] - 1) & pimf.M32))
    m.setR(0x16, (INT, m.R(0x16)[1] + 1))
    m.jump(m.pc + 2)


PSTR_PACKET = 1 << 20       # pstr bit 20 (shoen.PSTR_PACKET)


@routine('apply')
def apply_1aa6(m):
    """apply(Code, Argv) (22:F1 x y; F4 fourteenth milestone, the OURS
    D-code at 2f1, owner decision 17).

    Contract (VPIM kblt_b_apply / i_AllocApplyGoal, klb_body_blt_cont.psl.c
    66-484, HELD-SOURCE): Code dereferenced, a code; Argv dereferenced, a
    vector whose size is the code's arity (else the arity exception); a
    goal record of that arity, its foster parent the current one, its code
    Code, its arguments Argv's elements AS STORED (s_GetVectElementPosReg,
    no dereference: PDSS's blt_b_apply dereferences each, the held words
    and VPIM do not), pushed on the goal stack (f_PushGoalToStack), the
    fork counter + 1.  PDSS (blt_system.c blt_b_apply) also frees Argv's
    block when its MRB is off (FreeVector), as the held words do; VPIM
    does not.

    The cell layout and the registers are the held words' (OBSERVED at two
    instances: ipl:boot/0 126, Argv VECT0; ipl:boot0 1680, Argv VECT4o):
    a 16-cell record G off R1b (3349); [G + 13] := R12 (the current
    priority), [G + 14] := R13, [G + 12] := Code, [G] := {GOAL, n}, [G + 1
    ..] := the elements; G pushed on R14 at the current priority (4d1a:
    [G + 15] := R14, R14 := {HOOK, G}); R15 - 1, R16 + 1; R03 := {GOAL, 0}
    (19f8 R03 := {GOAL, n}, the record's word 0, TGIF 2 EM 3c; the copy
    loop 1a0b-1a0d counts it down to 0: OBSERVED at n 0 and 4).  Argv's body freed
    onto (10 : n) (30b4 -> 3095-3098) when its MRB is off and n > 0.
    Every other shape raises Unreached: an unbound or non-code Code, a
    long or MRB-on Argv, the arity mismatch (1b2a), pstr non-zero (1aae /
    1ac7's event arms), another priority (4d1a's other arms)."""
    if 'apply_off' in pimf.INJECTED:
        raise Unreached('apply: not modelled (injection)')
    code, argv = m.A(m.x), m.A(m.y)
    shared = False
    if 'apply_deref_off' not in pimf.INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 191749973, raise's
        # apply(NewCode, NewArgv), HELD 75 words 1aa6 .. 0d8f 0d90 0dd3 ..
        # 0d8f 0d90 0dca 0d95 ..): each one REFo from its value: Code's cell
        # kept (a COD), Argv's freed (0d95, R19 := {VECT1o, cell}).
        # Injection 'apply_deref_off' (the old raise)
        if code and code[0] == REF and m.M(code[1])[0] == pimf.COD:
            code = m.M(code[1])
        if argv and argv[0] == REF and (pimf.VECT0 < m.M(argv[1])[0] or m.M(argv[1])[0] == pimf.VECT0
                     # (VECT0o, an empty Argv: 199342872; 'apply_deref0_off')
                     and 'apply_deref0_off' not in pimf.INJECTED) \
                and (m.M(argv[1])[0] <= pimf.VECT0 + 12
                     # (a long one: 199934197; 'apply_deref_long_off')
                     or m.M(argv[1])[0] == pimf.VECT and 'apply_deref_long_off' not in pimf.INJECTED) \
                and not m.M(argv[1])[0] & 1:
            w, argv = argv, m.M(argv[1])
            free_refo(m, w, pimf.VECT0 + 2)
        elif argv and argv[0] == REF and m.M(argv[1])[0] & 1 and pimf.VECT0 < m.M(argv[1])[0] <= pimf.VECT0 + 13 \
                and 'apply_mrb_off' not in pimf.INJECTED:
            # (MRB on: the cell kept, 0dc3; the elements copied with their
            # MRB on, written back so too, 3df6-3e01, and the vector kept:
            # 200013911.  Injection 'apply_mrb_off' (the old raise))
            argv, shared = m.M(argv[1]), True
            argv = (argv[0] & ~1, argv[1])
    if code is None or code[0] != pimf.COD:
        raise Unreached('apply: Code %s (the dereference / exception arms) not run' % fmt(code))
    t = argv[0] if argv else None
    long_ = t == pimf.VECT and 'apply_long_off' not in pimf.INJECTED
    if t is None or t & 1 or not (pimf.VECT0 <= t <= pimf.VECT0 + 12 or long_):
        raise Unreached('apply: Argv %s (long, MRB on, unbound or not a vector) not run'
                        % fmt(argv))
    if long_:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 199286749, Argv of
        # 9 cells, the D-code enqueue's; HELD 104 words .. 30b4 3095 3096
        # 308f 30bc-30c4 30a4 ..): the elements copied from the body, then
        # the vector collected as collect_vector collects a long one.
        # Injection 'apply_long_off' (the old raise)
        header, argv = argv, (t, m.M(argv[1])[1])
        n = m.M(header[1] + 2)[1]
    else:
        n = (t - pimf.VECT0) >> 1
    head = m.M(code[1] - 2)
    if head[0] != pimf.PREDH or head[1] >> 24 != n:
        raise Unreached('apply: the predicate header %s against %d arguments (1b2a) not run'
                        % (fmt(head), n))
    if m.s.w1f[1] & ~((0 if 'apply_high_prio_off' in pimf.INJECTED else pimf.PSTR_HIGH_PRIO)
                      # (bit 20, a packet waiting: the event left as it is,
                      # OBSERVED 199342872; injection 'apply_packet_off')
                      | (0 if 'apply_packet_off' in pimf.INJECTED else PSTR_PACKET)):
        # (bit 16, a goal above waiting: the same words, 1aaf 1ab6 1ab7 and
        # 1ac7 1ac8 1acb; F4 thirty-third milestone, OBSERVED ipl:boot/0
        # 191749262.  Injection 'apply_high_prio_off')
        raise Unreached('apply: pstr %x (1aaf / 1ac8, the event arms) not run' % m.s.w1f[1])
    import shoen
    g = shoen._r1b_pop(m)
    prio = m.R(0x12)
    m.setM(g + 13, (INT, 0) if 'apply_prio_r12' in pimf.INJECTED else prio)
    m.setM(g + 14, m.R(0x13))
    m.setM(g + 12, code)
    m.setM(g + 15, pimf.NIL)
    m.setM(g, (pimf.GOAL, n))
    args = [m.M(argv[1] + i) for i in range(n)]
    if shared:
        from data import mrb_on
        # (an atomic element held MRB off stays so, 3df7's row 3e02, as
        # mark_element's: an atom OBSERVED 199929036; an integer and the
        # empty vector by that rule, INFERENCE.  Injection 'apply_mrb_atom_off')
        args = [w if w[0] in (pimf.ATOM, INT, pimf.VECT0) and 'apply_mrb_atom_off' not in pimf.INJECTED
                else mrb_on(w) for w in args]
        for i, w in enumerate(args):
            m.setM(argv[1] + i, w)
    if 'apply_args_rev' in pimf.INJECTED:
        args.reverse()
    for i, w in enumerate(args):
        m.setM(g + 1 + i, w)
    m.setR(3, (pimf.GOAL, 0))
    if n and not shared and 'apply_free_off' not in pimf.INJECTED:
        if long_:
            from bodies import collect_long_vector
            collect_long_vector(m, header)
        elif n == 1 and 'apply_free1_off' not in pimf.INJECTED:
            # (3089: a VECT1o's cell onto R19, F4 thirty-third milestone,
            # OBSERVED ipl:boot/0 199830709; injection 'apply_free1_off')
            m.setM(argv[1], m.R(0x19))
            m.setR(0x19, (pimf.VECT0x, argv[1]))
        elif n == 2:
            # (F4 thirty-third milestone, 308a: a VECT2o onto R1a, as
            # pimf.dispatch's)
            m.setM(argv[1], (pimf.VECT0x, m.R(0x1a)[1]))
            m.setR(0x1a, (pimf.VECT0x, argv[1]))
        else:
            fl = 0xa0000000 + n
            old = m.M(fl)
            # (the old head as it stands: OBSERVED ipl:boot/0 199527048, a
            # REFo after the refill; injection 'apply_free_stamp')
            m.setM(argv[1], (pimf.VECT0x, old[1]) if 'apply_free_stamp' in pimf.INJECTED else old)
            m.setM(fl, (pimf.VECT0x, argv[1]))
    top = m.R(0x14)
    m.setM(g + 15, top)
    m.setR(0x14, (pimf.HOOK, g))
    if 'apply_crr_off' not in pimf.INJECTED:
        crr = m.R(0x15)
        m.setR(0x15, (crr[0], (crr[1] - 1) & pimf.M32))
    m.setR(0x16, (INT, m.R(0x16)[1] + 1))


# F4 twenty-fourth milestone: new_module(Vector, ^Module) (decode 2d6,
# entry 1eb3; OBSERVED on the held words at ipl:boot/0 754232, 863 words,
# one shape: a long vector of ceb cells).  The contract is pimm.py's
# i_new_module (library/loader/loader.kl1: "First Element is for CDESC
# created by new_module", the caller puts 06000000 | (size - 1) there):
# the vector becomes the module in place.  HELD-derived (the words, not a
# contract): the body's cell 0 retagged CDESC (1eba-1ebb), the header's
# three cells onto (10 : 3) (1ebb -> 33a1-33b8, as collect_vector's long
# arm), A[y] := {MOD, body} (1ebc); 1ed4-1ed7 the code length (n - 1) -
# [body + 1] - 1 checked below 1000 (else the trap 6c22, NOT run);
# 1edc-1ede one misc command per step of 4 over the code: clear_D_Cache
# (MCR 02, TR-709 Table 2; pu.MISC_NOP_WORDS: no memory effect without a
# cache model); 1ede-1ee1 a two-cell
# record carved at R1f onto R1a: [R1f] := R1a, [R1f + 1] := {INT, 0}, R1a
# := {VECT0x, R1f}, R1f := R1f + 2 (its own tag); R0e := the old R1a (1edf),
# R03 := {CDESC, -1} (the step count's end).  The {INT, 0} at R1f + 1 and
# R03's value are copied from the held trace (HELD-derived, not from a
# contract: what the record is for is not established).  Every other
# shape raises.  Injections 'pimf_new_module_off', 'pimf_nm_r1a_off'
NM_CODE_LIMIT = 0x1000      # 1ed4's YR (rassy's SC2F b immediate), 1ed7's carry


@routine('new_module')
def new_module_1eb3(m):
    if 'new_module_off' in pimf.INJECTED:
        raise Unreached('new_module: no routine')
    w = m.A(m.x)
    if w[0] != pimf.VECT:
        raise Unreached('new_module of %s, not run' % fmt(w))
    h = w[1]
    hd, n = m.M(h), m.M(h + 1)
    if hd[0] != pimf.VDESC or n[0] != INT or m.M(h + 2) != n:
        raise Unreached('new_module: the header %s %s, not run' % (fmt(hd), fmt(n)))
    body, n = hd[1], n[1]
    e0, e1 = m.M(body), m.M(body + 1)
    if e0 != (INT, 6 << 24 | (n - 1)) or e1[0] != INT:
        raise Unreached('new_module: element 0 %s, element 1 %s, not run' % (fmt(e0), fmt(e1)))
    ln = (n - 1) - e1[1] - 1
    if ln < 0 or ln >= NM_CODE_LIMIT and 'nm_long_off' in pimf.INJECTED:
        # F4 twenty-sixth milestone (OBSERVED ipl:boot/0 9720600, HELD 1060
        # words .. 1ed4-1ed9 1edc 1edd x 1024 1ede-1ee1 1ebd): a code length
        # of 27ce (YR 1000, 1ed7's ALU 17ce) does NOT take 1ed7's call to
        # 6c22 either: the held words run the same path as below 1000.  The
        # tension is recorded, not decided: JMPF d is 'call if NOT cond'
        # and ref/pu's 1ed7 COND is true on both sides of 1000 (CND1_WORDS
        # reads it as the carry), so what 6c22 guards is not run.  The
        # rest of the routine does not depend on the length (1edc-1ede are
        # MISC_NOP_WORDS).  Injection 'nm_long_off' (the old stop)
        raise Unreached('new_module: the code length past 1000 (1ed7 -> 6c22), not run')
    m.setM(body, (pimf.CDESC, e0[1]))
    old = m.M(0xa0000003)
    m.setM(0xa0000003, (pimf.VECT0x, h))
    m.setM(h, old)
    m.setA(m.y, (pimf.MOD, body))
    r1a, hp = m.R(0x1a), m.R(0x1f)
    m.setR(0x0e, r1a)
    if 'nm_r1a_off' not in pimf.INJECTED:
        m.setM(hp[1], r1a)
        m.setM(hp[1] + 1, (INT, 0))
        m.setR(0x1a, (pimf.VECT0x, hp[1]))
        # R1f keeps its own tag (F4 twenty-fifth milestone, OBSERVED
        # ipl:boot/0 1123144 with R1f a REFo: the held words leave 06;
        # at 754232 it held VECT0x, so the stamp was not discriminated).
        # Injection 'nm_r1f_stamp' (the old VECT0x stamp)
        m.setR(0x1f, (pimf.VECT0x if 'nm_r1f_stamp' in pimf.INJECTED else hp[0], hp[1] + 2))
    # a length past 1000: the loop count is 1ed8's {INTo, 400} (OBSERVED
    # 9720600: 1edd run 1024 times, R03 ends {INTo, -1}), not the CDESC
    # count, so R03's tag is INTo.  INFERENCE (one length run).  Injection
    # 'nm_long_r03_cdesc' (CDESC as below 1000)
    long_ = ln >= NM_CODE_LIMIT and 'nm_long_r03_cdesc' not in pimf.INJECTED
    m.setR(3, (INT if long_ else pimf.CDESC, pimf.M32))
