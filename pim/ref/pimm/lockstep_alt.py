#!/usr/bin/env python3
"""Lockstep: read_eagerly (`alternatively`), not_equal, wait_vector_0/1/4/6, wait_vector,
jump, set_marked_variable, get_constant, b_vector,
code_to_predicate, the unification of two vectors of seven or more.

    python3 ref/pimm/lockstep_alt.py --script FILE     write the script
    sim_pimm_driver | python3 ref/pimm/lockstep_alt.py compare
    python3 ref/pimm/lockstep_alt.py --reference       the reference alone

Four guard-side instructions the reference model had alone, on real
predicates of the IPL image (sources: pimm.py at each i_*):

  read_eagerly, 23:6B   what the compiler writes for `alternatively.`;
                        one processor has no external references, so
                        nothing is done and the variables noted so far
                        STAY noted
  not_equal, 23:F3      the guard X =\\= Y on integers
  wait_vector_4, 23:AC  as wait_vector_2/3/5
  wait_vector_6, 23:AE
  wait_vector_1, 23:A9  NOT IN THE IPL IMAGE (asm/kbndis.py finds no
                        site): run on six cells of code the bench
                        writes into the heap, OURS, see part vector 1

Parts, the expected values from the KL1 source as asm/kl1decomp.py
gives it, not from either model:
  attention     scsi_fep_util:set_attention/1, close_attention/1 and
                close_device/2, `p(3) :- true | true.  alternatively.
                p(A) :- true | A = N.`: on 3 nothing; on a variable
                the first clause notes it, read_eagerly is passed and
                the second clause binds it (3, 0, and 0 with []).
  taken twice   set_attention(5): 5 = 3 fails in the body.
  not equal     scsi_fep_file:reply_with_attention([], B,
                [normal({7, H, 9})], [receive({7, X, Y}, F)]), whose
                second clause has the guard H =\\= 3: with H = 1,
                F = normal and scsi_fep_util:set_value/2 unifies the
                two vectors, {7, 1, 9}; with H = 2 its other clause
                gives {7, 2, 0}.  B stays unbound.
  equal         the same with [normal({7, 3, 9}), normal({7, 1, 9})]:
                not_equal FAILS on the first, the third clause takes
                it (set_attention(B): B = 3), and the second element
                answers the receive as above.
  alternatively reply_with_attention([next_attention(A)], B, C, D)
                and [reset(A)], C and D unbound: the clauses before
                `alternatively` note C, the fourth clause is taken all
                the same; then reply_with_attention([], A, C, D)
                notes D and C and, after read_eagerly, reaches
                `suspend` with them still noted: it SUSPENDS (were
                they forgotten it would fail), and goes on when D is
                [].
  vector 4      scsi:request_manager/3, the info vector {D, E, F, G}
                read by wait_vector_4: [get_info(A)] gives A =
                normal(8, 16000) for F = 0 and normal(2048, 16000) for
                F = 4; [processor(normal, 1, C)] gives C =
                abnormal(illegal_input(normal, 1)); the message
                {normal, _, _, B} (wait_vector_4 on the message, after
                `otherwise`) gives B = abnormal(not_implemented); the
                stream is closed each time.  An info vector of three:
                no clause applies, the reduction fails.
  vector 6      scsi:command_executer/2, [{X, 1, 2, 3, 4, 5}]: with X
                unbound wait_vector_6 passes, read_atom notes X and
                the goal suspends; X = normal then fails it.  A
                message of three elements fails at once.
  vector 1      p({X}, Y) :- true | Y = X, six cells of OURS made by
                the bench in the heap (try_me_else, wait_vector_1 0,
                read_variable 2, get_value 1 2, proceed, suspend):
                {5} gives 5; a variable waits and {7} gives 7; a
                vector of two fails.
  vector 0      wait_vector_0, 23:A8, the same way (2026-11-24; a stop
                of pim:go/4 with the device, scsi_fep:receive_packet2_1/8
                `receive_packet2_1({}, ..)`, not playable here): five
                cells, p({}, Y) :- true | Y = {} (try_me_else,
                wait_vector_0 0, get_value 1 0, proceed, suspend): {}
                gives {}; a variable waits and {} gives {}; {5} fails.
                Pins 9 parts / 1801 lines -> 10 / 1897: this part's 96
                lines, the other parts unchanged.
  jump          jump, 23:67 (2026-11-24; a stop of pim:go/4 with the
                device, in a module the boot loads; none in the image):
                five cells, OURS: jump @3; @1: get_value 1, 0;
                proceed; @3: put_integer 1, 7; jump @1, a branch forward
                and one back: p(X) gives X = 7.  Pins 10 / 1897 ->
                11 / 1927, this part's 30 lines.
  marked variable  set_marked_variable, 23:15 (2026-11-24; the next
                stop of pim:go/4; none in the image): six cells, OURS,
                p(X) :- true | q(Y), X = Y. q(5).  X = 5, the goal's
                argument and r1 written with the MRB on.  Pins 11 /
                1927 -> 12 / 1972, this part's 45 lines.
  vector 7      wait_vector, 23:AF, the general form for 7 or more
                (2026-11-24; the next stop of pim:go/4; none in the
                image): six cells, OURS, as vector 1's with wait_vector
                0, 7.  The vectors are made of consecutive variables
                laid out as the linker's (pimm.py vsize: {VDESC, the
                first element}, n, n, the elements): a vector of 7
                gives its first element 5; {5} fails; a variable waits
                and the vector of 7 gives 5; a vector of 8 fails.
                Pins 12 / 1972 -> 13 / 2121, this part's 149 lines.
  constant      get_constant, 23:B8 r_c40 (2026-11-24; the next stop of
                pim:go/4; none in the image): three cells, OURS,
                get_constant 0, 100000 (more than 16 bits, so the next
                cell); proceed.  X unbound: 100000; X = 100000:
                succeeds; X = 7: fails.  Pins 13 / 2121 -> 14 / 2173,
                this part's 52 lines.
  body vector   body vector/3, 22:CA (2026-11-24; the next stop of
                pim:go/4), at its stub: {1, 2, 3} gives 3 and itself,
                {} gives 0, the vector of 8 (part vector 7's layout) 8,
                an unbound X waits, then {4, 5} gives 2.  Pins 14 /
                2173 -> 15 / 2349, this part's 176 lines.
  code to predicate  code_to_predicate, 22:F4 r5 (2026-11-24; the next
                stop), at its stub: scsi_fep_util:set_attention/1 gives
                its module, set_attention, 1 and Info 0; an unbound
                Code waits, then close_device/2 gives close_device, 2.
  long unify    get_value of two vectors of 8 (2026-11-24; the next
                stop): {5, ..} and {_, _, 9, ..} both become {5, _, 9,
                ..}; 5 against 6 fails; sizes 8 and 9 fail.  With part
                code to predicate, pins 15 / 2349 -> 17 / 2697 (139 and
                209 lines).
  search        search_character, 22:D9 r6 (2026-11-24; the stop of
                pim:go/4 reading pimos.conf), at its stub: in the 8-bit
                {1, 2, 3, 1, 2}, 1 from 1 to 4 at 3; 2 from 4 back to 0
                at 4; 9 from 0 to 2 nowhere, -1, NewString the string;
                3 from 4 back to 0 at 2 (two steps back); in the 16-bit
                {2164h, 2127h, 2164h}, 2127h from 0 to 2 at 1, 2164h
                from 2 back to 0 at 2; Start unbound waits, then 0
                gives 1.  Pins 17 / 2697 -> 18 / 3006, this part's 309
                lines.

Observed fault injections into the Bluespec (bsv/PimmStages.bsv),
2026-11-23, each restored from a copy:
  read_eagerly forgets the noted variables   alternatively, line 66
                                             (E fail for the suspension)
  not_equal as equal                         not equal, line 88
  not_equal always succeeds                  equal, line 102
  wait_vector_4 takes a vector of three      vector 4 of three, line 45
  wait_vector_6 always fails                 vector 6, line 36
  wait_vector_1 takes any vector             vector 1, line 105
  wait_vector_4 leaves the structure pointer vector 4, line 48
  wait_vector_0 takes any vector             vector 0, line 93 (2026-11-24:
                                             get_value for the suspend)
  (2026-11-24) jump falls through            jump, line 21 (get_value
                                             for put_integer)
  (2026-11-24) jump to the label + 1         jump, line 21 (the second
                                             jump for put_integer)
  (2026-11-24) set_marked_variable unmarked  marked variable, line 24:
                                             A 1 06.. for 07..
  (2026-11-24) wait_vector ignores the length  vector 7, line 146 (the
                                             vector of 8 read)
  (2026-11-24) wait_vector's elements at the descriptor  vector 7,
                                             line 42: R 2 0d.. for 5
  (2026-11-24) wait_vector notes no variable  vector 7, line 86: E fail
  (2026-11-24) get_constant goes on one cell  constant, line 18: the
                                             constant's cell for proceed
  (2026-11-24) get_constant takes the 16-bit field  constant, line 17:
                                             M .. 0 for 186a0
  (2026-11-24) b_vector's NewVector not written  body vector, line 25:
                                             R 4 0 for the vector
  (2026-11-24) b_vector sizes a long vector by its tag  body vector,
                                             line 99: R 3 7 for 8
  (2026-11-24) a long vector's size one too many  body vector, line 99:
                                             R 3 9 for 8
  (2026-11-24) code_to_predicate's name from Code - 3  code to
                                             predicate, line 29: E unimp
  (2026-11-24) code_to_predicate's Info from the head  code to
                                             predicate, line 31: R 8
                                             2401000085 for 0
  (2026-11-24) long unify, the sizes not compared  long unify, line
                                             208: R 2 1 for E fail
  (2026-11-24) long unify, elements from the descriptor cell  long
                                             unify, line 63
  (2026-11-24) long unify, two long vectors not a goal  long unify,
                                             line 47: E unimp
  (2026-11-24, bsv/PimmSBox.bsv and PimmStages.bsv) search_character
    always forward                           search, line 144: R 6 b for 2
    a miss gives 0                           search, line 106: R 6 0 for -1
    NewString to the wrong register          search, line 33: R 0 for R 7
    (always forward PASSED until the case 3 from 4 back to 0 was
    added: the other backward searches find at their first element)
Not tried: the MRB of what read_variable takes after wait_vector_4 or
_6 (the rule is wait_vector_2's, one code path for every N;
lockstep_mrb.py and lockstep_repl.py run it).

Not run:
  command_executer's first clause past read_atom (it is scsi_command,
  which neither lockstep model has); not_equal on an unbound or a
  non-integer operand (its only site in the image, 4782, follows
  wait and integer on one operand and put_integer on the other);
  wait_vector_1 on a real predicate.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'asm'))
import driver  # noqa: E402
import pimm  # noqa: E402

# U3e fifteenth step (2026-12-03): pimm.py's write_variable in the firmware's
# layout (a separate variable cell, its M line, per element written), 3006 -> 3008 trace
# lines in both models; every trace identical
PINNED = dict(parts=18, lines=3008)
I = lambda v: (pimm.INT, v)                        # noqa: E731
NIL = (pimm.ATOM, 0)
KLB = 0x23


def script():
    im = pimm.kbndis.Image()
    names = {name: n for n, name in im.sym.items()}
    A = lambda n: (pimm.ATOM, names[n])            # noqa: E731
    P = lambda mod, pred: pimm.predicate(im, mod, pred)   # noqa: E731
    s = driver.Script()
    want = []      # (part, [expected terms of its outs]; None = unbound)

    def part(name, exp):
        want.append((name, exp))

    # 1. `alternatively` between two clauses
    s.label('attention')
    for pred, arity in (('set_attention/1', 1), ('close_attention/1', 1), ('close_device/2', 2)):
        for first in (I(3), None):
            if first is None:
                s.newvar(0)
                s.arg(1, 0)
            else:
                s.setslot(0, first)
                s.argc(1, first)
            if arity == 2:
                s.newvar(1)
                s.arg(2, 1)
            s.spawn(P('scsi_fep_util', pred), arity)
            s.run()
            s.out(0)
            if arity == 2:
                s.out(1)
    part('attention', [3, 3, 3, 0, 3, [], 0, []])

    # 2. the second clause's body fails: 5 = 3
    s.label('taken twice')
    s.argc(1, I(5))
    s.spawn(P('scsi_fep_util', 'set_attention/1'), 1)
    s.run()
    part('taken twice', [])

    def reply(hs, receive=True):
        """reply_with_attention([], B, [normal({7, h, 9}) for h in hs],
        [receive({7, X, Y}, F)]); E in slot 3, F in 4, B in 7."""
        tail = NIL
        for k, h in enumerate(reversed(hs)):
            here = 2 if (len(hs) - k) % 2 else 12  # the last made is in 2
            s.vector(0, 8, [I(7), I(h), I(9)])
            s.vector(1, 8, [A('normal'), ('slot', 0)])
            s.cons(here, 8, ('slot', 1), tail)
            tail = ('slot', here)
        s.vector(3, 8, [I(7), None, None])
        s.newvar(4)
        s.vector(5, 8, [A('receive'), ('slot', 3), ('slot', 4)])
        s.cons(6, 8, ('slot', 5), NIL)
        s.newvar(7)
        s.argc(1, NIL)
        s.arg(2, 7)
        s.arg(3, 2)
        s.arg(4, 6)
        s.spawn(P('scsi_fep_file', 'reply_with_attention/4'), 4)
        s.run()
        s.out(3)
        s.out(4)
        s.out(7)

    # 3. not_equal succeeds
    s.label('not equal')
    reply([1])
    reply([2])
    part('not equal', [(7, 1, 9), 'normal', None, (7, 2, 0), 'normal', None])

    # 4. not_equal fails: the next clause
    s.label('equal')
    reply([3, 1])
    part('equal', [(7, 1, 9), 'normal', 3])

    # 5. the clauses after `alternatively`, and a suspension past it
    s.label('alternatively')
    for msg in ('next_attention', 'reset'):
        s.newvar(0)                                # A
        s.vector(1, 8, [A(msg), ('slot', 0)])
        s.cons(2, 8, ('slot', 1), NIL)
        s.newvar(3)                                # B
        s.newvar(4)                                # C
        s.newvar(5)                                # D
        s.arg(1, 2)
        s.arg(2, 3)
        s.arg(3, 4)
        s.arg(4, 5)
        s.spawn(P('scsi_fep_file', 'reply_with_attention/4'), 4)
        s.run()
        s.out(5)
        s.unifyc(5, NIL)
        s.run()
        s.out(0)
        s.out(3)
        s.out(4)
    part('alternatively', [None, None, None, None] * 2)

    def manager(msg, info):
        """request_manager([msg], E, info); E in slot 6."""
        s.vector(1, 8, msg)
        s.cons(2, 8, ('slot', 1), NIL)
        s.vector(3, 8, [I(v) for v in info])
        s.newvar(6)
        s.arg(1, 2)
        s.arg(2, 6)
        s.arg(3, 3)
        s.spawn(P('scsi', 'request_manager/3'), 3)
        s.run()

    # 6. wait_vector_4
    s.label('vector 4')
    for f, in ((0,), (4,)):
        s.newvar(0)
        manager([A('get_info'), ('slot', 0)], [16000, 8, f, 0])
        s.out(0)
        s.out(6)
    s.newvar(0)
    manager([A('processor'), A('normal'), I(1), ('slot', 0)], [16000, 8, 4, 0])
    s.out(0)
    s.out(6)
    s.newvar(0)
    manager([A('normal'), None, None, ('slot', 0)], [16000, 8, 4, 0])
    s.out(0)
    s.out(6)
    part('vector 4', [('normal', 8, 16000), [], ('normal', 2048, 16000), [],
                      ('abnormal', ('illegal_input', 'normal', 1)), [],
                      ('abnormal', 'not_implemented'), []])

    s.label('vector 4 of three')
    s.newvar(0)
    manager([A('get_info'), ('slot', 0)], [16000, 8, 4])
    s.out(0)
    part('vector 4 of three', [None])

    # 7. wait_vector_6
    s.label('vector 6')
    s.vector(1, 8, [None, I(1), I(2), I(3), I(4), I(5)])
    s.setslot(0, (0, 0))
    s.newvar(0)
    s.unify(0, 8)                                  # keeps X
    s.cons(2, 8, ('slot', 1), NIL)
    s.arg(1, 2)
    s.argc(2, I(1))
    s.spawn(P('scsi', 'command_executer/2'), 2)
    s.run()
    s.out(0)
    s.unifyc(0, A('normal'))
    s.run()
    s.vector(1, 8, [A('command'), I(1), I(2)])
    s.cons(2, 8, ('slot', 1), NIL)
    s.arg(1, 2)
    s.argc(2, I(1))
    s.spawn(P('scsi', 'command_executer/2'), 2)
    s.run()
    part('vector 6', [None])

    # 8. wait_vector_1: no site in the image.  p({X}, Y) :- true | Y = X,
    #    OURS, six cells the bench puts in the heap (a vector's cells)
    s.label('vector 1')
    code = [(KLB, 0x68 << 24 | 3),                 # try_me_else @5
            (KLB, 0xa9 << 24 | 0 << 16),           # wait_vector_1 0
            (KLB, 0xb4 << 24 | 2 << 16),           # read_variable 2
            (KLB, 0xbc << 24 | 1 << 16 | 2 << 8),  # get_value 1, 2
            (KLB, 0x60 << 24),                     # proceed
            (KLB, 0x69 << 24 | 2 << 16 | 0xfff9)]  # suspend 2, @0
    s.vector(15, 8, code)
    m = s.live()
    at = s.live_slot[15][1] - m.load
    assert [m.opname(at + i) for i in range(6)] == [
        'try_me_else', 'wait_vector_1', 'read_variable', 'get_value', 'proceed', 'suspend']
    s.vector(0, 8, [I(5)])
    s.newvar(1)
    s.arg(1, 0)
    s.arg(2, 1)
    s.spawn(at, 2)
    s.run()
    s.out(1)
    s.newvar(0)
    s.newvar(1)
    s.arg(1, 0)
    s.arg(2, 1)
    s.spawn(at, 2)
    s.run()
    s.out(1)
    s.vector(2, 8, [I(7)])
    s.unify(0, 2)
    s.run()
    s.out(1)
    s.vector(0, 8, [I(5), I(6)])
    s.newvar(1)
    s.arg(1, 0)
    s.arg(2, 1)
    s.spawn(at, 2)
    s.run()
    s.out(1)
    part('vector 1', [5, None, 7, None])

    # 9. wait_vector_0: no site in the image either (scsi_fep's
    #    receive_packet2_1/8 and receive_packet3/8, `({}, ...)`, are in
    #    the bios and patch files and go on into builtin#substring, a
    #    module those files do not hold).  p({}, Y) :- true | Y = 0,
    #    OURS, five cells the bench puts in the heap
    s.label('vector 0')
    code = [(KLB, 0x68 << 24 | 2),                 # try_me_else @4
            (KLB, 0xa8 << 24 | 0 << 16),           # wait_vector_0 0
            (KLB, 0xbc << 24 | 1 << 16 | 0 << 8),  # get_value 1, 0
            (KLB, 0x60 << 24),                     # proceed
            (KLB, 0x69 << 24 | 2 << 16 | 0xfffa)]  # suspend 2, @0
    s.vector(15, 8, code)
    m = s.live()
    at = s.live_slot[15][1] - m.load
    assert [m.opname(at + i) for i in range(5)] == [
        'try_me_else', 'wait_vector_0', 'get_value', 'proceed', 'suspend']
    EMPTY = (pimm.VECT0, 0)
    s.argc(1, EMPTY)
    s.newvar(1)
    s.arg(2, 1)
    s.spawn(at, 2)
    s.run()
    s.out(1)
    s.newvar(0)
    s.newvar(1)
    s.arg(1, 0)
    s.arg(2, 1)
    s.spawn(at, 2)
    s.run()
    s.out(1)
    s.unifyc(0, EMPTY)
    s.run()
    s.out(1)
    s.vector(0, 8, [I(5)])
    s.newvar(1)
    s.arg(1, 0)
    s.arg(2, 1)
    s.spawn(at, 2)
    s.run()
    s.out(1)
    part('vector 0', [(), None, (), None])
    # 10. jump (2026-11-24, met in pim:go/4 in a module the boot
    #    loads; no site in the image): forward, then back.  OURS, five
    #    cells: jump @3; @1: get_value 1, 0; proceed; @3: put_integer
    #    1, 7; jump @1.  p(X) gives X = 7
    s.label('jump')
    code = [(KLB, 0x67 << 24 | 1),                 # jump @3
            (KLB, 0xbc << 24 | 1 << 16 | 0 << 8),  # @1: get_value 1, 0
            (KLB, 0x60 << 24),                     # proceed
            (KLB, 0x31 << 24 | 1 << 16 | 7),       # @3: put_integer 1, 7
            (KLB, 0x67 << 24 | 0xfffb)]            # jump @1
    s.vector(15, 8, code)
    m = s.live()
    at = s.live_slot[15][1] - m.load
    assert [m.opname(at + i) for i in range(5)] == [
        'jump', 'get_value', 'proceed', 'put_integer', 'jump']
    s.newvar(0)
    s.arg(1, 0)
    s.spawn(at, 1)
    s.run()
    s.out(0)
    part('jump', [7])
    # 11. set_marked_variable (2026-11-24, met in pim:go/4 after jump;
    #    none in the image).  OURS, six cells: p(X) :- true | q(Y),
    #    X = Y. q(5).  set_marked_variable 1, 1; enqueue_goal 1, @4;
    #    get_value 0, 1; proceed; @4: get_integer 0, 5; proceed.  The
    #    argument and r1 are written with the MRB on (the A and R lines)
    s.label('marked variable')
    code = [(KLB, 0x15 << 24 | 1 << 16 | 1 << 8),  # set_marked_variable 1, 1
            (KLB, 0x63 << 24 | 1 << 16 | 1),       # enqueue_goal 1, @4
            (KLB, 0xbc << 24 | 0 << 16 | 1 << 8),  # get_value 0, 1
            (KLB, 0x60 << 24),                     # proceed
            (KLB, 0xb9 << 24 | 0 << 16 | 5),       # @4: get_integer 0, 5
            (KLB, 0x60 << 24)]                     # proceed
    s.vector(15, 8, code)
    m = s.live()
    at = s.live_slot[15][1] - m.load
    assert [m.opname(at + i) for i in range(6)] == [
        'set_marked_variable', 'enqueue_goal', 'get_value', 'proceed', 'get_integer', 'proceed']
    s.newvar(0)
    s.arg(1, 0)
    s.spawn(at, 1)
    s.run()
    s.out(0)
    part('marked variable', [5])
    # 12. wait_vector, the general form (2026-11-24, met in pim:go/4;
    #    none in the image).  OURS, six cells: p(V, Y) :- V = {E, ..}
    #    of 7 | Y = E.  try_me_else @5; wait_vector 0, 7; read_variable
    #    2; get_value 1, 2; proceed; suspend 2, @0.  The vector of 7 is
    #    made from ten consecutive variables, as the linker lays one
    #    out (pimm.py vsize): {VDESC, first element}, 7, 7, then E = 5
    #    and six unbound.  {5} fails; a variable waits and the vector
    #    gives 5
    s.label('vector 7')
    code = [(KLB, 0x68 << 24 | 3),                 # try_me_else @5
            (KLB, 0xaf << 24 | 0 << 16 | 7),       # wait_vector 0, 7
            (KLB, 0xb4 << 24 | 2 << 16),           # read_variable 2
            (KLB, 0xbc << 24 | 1 << 16 | 2 << 8),  # get_value 1, 2
            (KLB, 0x60 << 24),                     # proceed
            (KLB, 0x69 << 24 | 2 << 16 | 0xfff9)]  # suspend 2, @0
    s.vector(15, 8, code)
    m = s.live()
    at = s.live_slot[15][1] - m.load
    assert [m.opname(at + i) for i in range(6)] == [
        'try_me_else', 'wait_vector', 'read_variable', 'get_value', 'proceed', 'suspend']
    for k in range(10):
        s.newvar(k)
    m = s.live()
    a0 = s.live_slot[0][1]
    assert [s.live_slot[k][1] for k in range(10)] == list(range(a0, a0 + 10))
    s.unifyc(0, (pimm.VDESC, a0 + 3))
    s.unifyc(1, I(7))
    s.unifyc(2, I(7))
    s.unifyc(3, I(5))
    s._op(driver.PTR, 10, 0, (pimm.VECT0 + 15, 0))
    m = s.live()
    assert m.vsize(m.deref(s.live_slot[10])) == 7
    s.newvar(11)
    s.arg(1, 10)
    s.arg(2, 11)
    s.spawn(at, 2)
    s.run()
    s.out(11)
    s.vector(12, 13, [I(5)])
    s.newvar(11)
    s.arg(1, 12)
    s.arg(2, 11)
    s.spawn(at, 2)
    s.run()
    s.out(11)
    s.newvar(12)
    s.newvar(11)
    s.arg(1, 12)
    s.arg(2, 11)
    s.spawn(at, 2)
    s.run()
    s.out(11)
    s.unify(12, 10)
    s.run()
    s.out(11)
    # a vector of 8, its first element 5: the length differs, it fails
    for k in range(11):
        s.newvar(k)
    m = s.live()
    a0 = s.live_slot[0][1]
    assert [s.live_slot[k][1] for k in range(11)] == list(range(a0, a0 + 11))
    s.unifyc(0, (pimm.VDESC, a0 + 3))
    s.unifyc(1, I(8))
    s.unifyc(2, I(8))
    s.unifyc(3, I(5))
    s._op(driver.PTR, 13, 0, (pimm.VECT0 + 15, 0))
    s.newvar(11)
    s.arg(1, 13)
    s.arg(2, 11)
    s.spawn(at, 2)
    s.run()
    s.out(11)
    part('vector 7', [5, None, None, 5, None])
    # 13. get_constant (2026-11-24, met in pim:go/4; none in the image):
    #    three cells, OURS: get_constant 0, 100000; proceed.  p(X) gives
    #    X = 100000 (more than 16 bits: the constant is the next cell);
    #    X = 100000 already succeeds; X = 7 fails
    s.label('constant')
    code = [(KLB, 0xb8 << 24 | 0 << 16),           # get_constant 0, ..
            I(100000),                              # .. the constant
            (KLB, 0x60 << 24)]                      # proceed
    s.vector(15, 8, code)
    m = s.live()
    at = s.live_slot[15][1] - m.load
    assert [m.opname(at), m.opname(at + 2)] == ['get_constant', 'proceed']
    for given in (None, 100000, 7):
        s.newvar(0)
        if given is not None:
            s.unifyc(0, I(given))
        s.arg(1, 0)
        s.spawn(at, 1)
        s.run()
        s.out(0)
    part('constant', [100000, 100000, 7])
    # 14. body vector(X, ^Size, ^NewVector), 22:CA (2026-11-24, met in
    #    pim:go/4), at its stub: {1, 2, 3} gives 3 and itself; {} gives
    #    0; the vector of 8 (as part 12 lays it out) gives 8; X unbound
    #    waits (Size still unbound), then {4, 5} gives 2 (the stub taken
    #    five times).  Outs: Size, then NewVector as a term
    s.label('body vector')
    stub = m.stubs['b_vector']['addr']

    def bvec(slot, out=True):
        s.newvar(13)
        s.newvar(14)
        s.arg(1, slot)
        s.arg(2, 13)
        s.arg(3, 14)
        s.spawn(stub, 3)
        s.run()
        if out:
            s.out(13)
            s.out(14)
    s.vector(10, 0, [I(1), I(2), I(3)])
    bvec(10)
    s.newvar(10)
    s.unifyc(10, (pimm.VECT0, 0))
    bvec(10)
    for k in range(11):
        s.newvar(k)
    m = s.live()
    a0 = s.live_slot[0][1]
    assert [s.live_slot[k][1] for k in range(11)] == list(range(a0, a0 + 11))
    s.unifyc(0, (pimm.VDESC, a0 + 3))
    s.unifyc(1, I(8))
    s.unifyc(2, I(8))
    s.unifyc(3, I(5))
    s._op(driver.PTR, 12, 0, (pimm.VECT0 + 15, 0))
    bvec(12)
    s.newvar(12)
    bvec(12, out=False)
    s.out(13)
    s.vector(10, 0, [I(4), I(5)])
    s.unify(12, 10)
    s.run()
    s.out(13)
    s.out(14)
    part('body vector', [3, (1, 2, 3), 0, (), 8, (5,) + (None,) * 7, None, 2, (4, 5)])
    # 15. code_to_predicate (2026-11-24, met in pim:go/4), at its stub:
    #    the code of scsi_fep_util:set_attention/1 gives its module, the
    #    atom set_attention, 1 and Info, the word at Code - 3 (0, as the
    #    assembler writes it); an unbound Code waits, then the code of
    #    close_device/2 gives close_device, 2
    s.label('code to predicate')
    stub = m.stubs['code_to_predicate']['addr']

    def c2p(slot):
        for k in range(4):
            s.newvar(11 + k)
        s.arg(1, slot)
        for k in range(4):
            s.arg(2 + k, 11 + k)
        s.spawn(stub, 5)
        s.run()
    m = s.live()
    s.newvar(10)
    s.unifyc(10, (pimm.COD, m.load + P('scsi_fep_util', 'set_attention/1')))
    c2p(10)
    for k in range(4):
        s.out(11 + k)
    s.newvar(10)
    c2p(10)
    s.out(12)
    s.newvar(9)
    s.unifyc(9, (pimm.COD, m.load + P('scsi_fep_util', 'close_device/2')))
    s.unify(10, 9)
    s.run()
    for k in range(4):
        s.out(11 + k)
    mod = ('MOD', 174)          # scsi_fep_util, as the guard code finds it
    part('code to predicate', [mod, 'set_attention', 1, 0, None, mod, 'close_device', 2, 0])
    # 16. unify of two vectors of seven or more (2026-11-24, met in
    #    pim:go/4): three cells, OURS: get_value 0, 1; proceed.  Vectors
    #    of 8 laid out as part 12's: {5, _, _, ..} and {_, _, 9, ..}
    #    unify, both then {5, _, 9, ..}; {5, ..} and {6, ..} fail at the
    #    first element; vectors of 8 and 9 fail at the first step
    s.label('long unify')
    code = [(KLB, 0xbc << 24 | 0 << 16 | 1 << 8),   # get_value 0, 1
            (KLB, 0x60 << 24)]                      # proceed
    s.vector(15, 8, code)
    m = s.live()
    at = s.live_slot[15][1] - m.load
    assert [m.opname(at), m.opname(at + 1)] == ['get_value', 'proceed']

    def long_vec(slot, n, elems):
        for k in range(n + 3):
            s.newvar(k)
        m = s.live()
        a0 = s.live_slot[0][1]
        assert [s.live_slot[k][1] for k in range(n + 3)] == list(range(a0, a0 + n + 3))
        s.unifyc(0, (pimm.VDESC, a0 + 3))
        s.unifyc(1, I(n))
        s.unifyc(2, I(n))
        for i, e in elems.items():
            s.unifyc(3 + i, I(e))
        s._op(driver.PTR, slot, 0, (pimm.VECT0 + 15, 0))

    def unify_long():
        s.arg(1, 12)
        s.arg(2, 13)
        s.spawn(at, 2)
        s.run()
    long_vec(12, 8, {0: 5})
    long_vec(13, 8, {2: 9})
    unify_long()
    s.out(12)
    s.out(13)
    long_vec(12, 8, {0: 5})
    long_vec(13, 8, {0: 6})
    unify_long()
    long_vec(12, 8, {})
    long_vec(13, 9, {})
    unify_long()
    v = (5, None, 9) + (None,) * 5
    part('long unify', [v, v])
    # 17. search_character (2026-11-24, met in pim:go/4 reading
    #    pimos.conf), at its stub: in the 8-bit {1, 2, 3, 1, 2}, 1 from
    #    1 to 4 is at 3, 2 from 4 back to 0 at 4 (End < Start: from the
    #    rear), 9 from 0 to 2 nowhere, -1, and NewString is the string;
    #    in the 16-bit {2164h, 2127h, 2164h}, 2127h from 0 to 2 at 1,
    #    2164h from 2 back to 0 at 2; an unbound Start waits, then 0
    #    gives 2127h at 1 again
    s.label('search')
    stub = m.stubs['search_character']['addr']

    def search(slot, a, b, c):
        s.newvar(11)
        s.newvar(12)
        s.arg(1, slot)
        for k, v in enumerate((a, b, c)):
            if isinstance(v, int):
                s.argc(2 + k, I(v & 0xffffffff))
            else:
                s.arg(2 + k, v[1])
        s.arg(5, 11)
        s.arg(6, 12)
        s.spawn(stub, 6)
        s.run()
    s.string(10, 8, [1, 2, 3, 1, 2])
    search(10, 1, 4, 1)
    s.out(11)
    search(10, 4, 0, 2)
    s.out(11)
    search(10, 0, 2, 9)
    s.out(11)
    s.out(12)
    search(10, 4, 0, 3)
    s.out(11)
    s.string(9, 16, [0x2164, 0x2127, 0x2164])
    search(9, 0, 2, 0x2127)
    s.out(11)
    search(9, 2, 0, 0x2164)
    s.out(11)
    s.newvar(8)
    search(9, ('slot', 8), 2, 0x2127)
    s.out(11)
    s.unifyc(8, I(0))
    s.run()
    s.out(11)
    part('search', [3, 4, -1, (8, [1, 2, 3, 1, 2]), 2, 1, 2, None, 1])
    return s, want


# part: (reductions that end in a failure, in a suspension)
ENDS = {'attention': (0, 0), 'taken twice': (1, 0), 'not equal': (0, 0), 'equal': (0, 0),
        'alternatively': (0, 2), 'vector 4': (0, 0), 'vector 4 of three': (1, 0),
        'vector 6': (2, 1), 'vector 1': (1, 1), 'vector 0': (1, 1), 'jump': (0, 0),
        'marked variable': (0, 0), 'vector 7': (2, 1),
        'constant': (1, 0), 'body vector': (0, 0), 'code to predicate': (0, 0),
        'long unify': (2, 0), 'search': (0, 0)}
# part: (the instruction that must be taken, how often at least)
TAKEN = {'attention': ('read_eagerly', 3), 'taken twice': ('read_eagerly', 1),
         'not equal': ('not_equal', 2), 'equal': ('not_equal', 2),
         'alternatively': ('read_eagerly', 4), 'vector 4': ('wait_vector_4', 4),
         'vector 4 of three': ('wait_vector_4', 1), 'vector 6': ('wait_vector_6', 3),
         'vector 1': ('wait_vector_1', 4), 'vector 0': ('wait_vector_0', 4),
         'jump': ('jump', 2), 'marked variable': ('set_marked_variable', 1),
         'vector 7': ('wait_vector', 5), 'constant': ('get_constant', 3),
         'body vector': ('b_vector', 5), 'code to predicate': ('code_to_predicate', 3),
         'long unify': ('get_value', 3), 'search': ('search_character', 8)}
OPCODE = {'search_character': '22d9', 'code_to_predicate': '22f4', 'b_vector': '22ca', 'get_value': '23bc', 'get_constant': '23b8', 'wait_vector': '23af', 'jump': '2367', 'set_marked_variable': '2315', 'wait_vector_0': '23a8', 'read_eagerly': '236b', 'not_equal': '23f3', 'wait_vector_1': '23a9',
          'wait_vector_4': '23ac', 'wait_vector_6': '23ae'}


def check(s, m, want, parts):
    """parts: {label: trace lines}."""
    bad = []
    outs = {}
    for label, w in s.outs:
        outs.setdefault(label, []).append(w)
    for name, exp in want:
        got = [None if m.unbound(w) else m.term(w) for w in outs.get(name, [])]
        if got != exp:
            bad.append((name, got, exp))
        lines = parts.get(name, [])
        ends = (lines.count('E fail'), lines.count('E susp'))
        if ends != ENDS[name]:
            bad.append((name, 'fails, suspensions', ends, ENDS[name]))
        op, least = TAKEN[name]
        n = sum(1 for ln in lines if ln.startswith('I ') and ln.split()[2].startswith(OPCODE[op]))
        if n < least:
            bad.append((name, op, 'taken %d times' % n))
    if m.nsusp:
        bad.append(('%d goals left waiting' % m.nsusp,))
    return bad


def main(argv):
    s, want = script()
    if '--script' in argv:
        s.write(argv[argv.index('--script') + 1])
        return 0
    if '--reference' in argv:
        parts = dict(s.play())
        print(check(s, s.machine, want, parts), len(parts), sum(len(v) for v in parts.values()))
        return 0
    kept = {}
    play = s.play

    def keeping():
        for what, lines in play():
            kept[what] = lines
            yield what, lines
    s.play = keeping
    ok, m = driver.compare(s, sys.stdin, 'pimm lockstep alt',
                           dict(parts=PINNED['parts'], lines=PINNED['lines']))
    if not ok:
        return 1
    bad = check(s, m, want, kept)
    if bad:
        print('pimm lockstep alt: FAIL %r' % (bad[:3],))
        return 1
    print('pimm lockstep alt: PASS (read_eagerly, not_equal and wait_vector_0, _1, _4, _6 on the '
          'Bluespec core: %d parts, %d trace lines identical to the reference model; '
          '`alternatively` in scsi_fep_util and scsi_fep_file:reply_with_attention/4, a goal '
          'suspending past it, scsi:request_manager/3 on its info vector, '
          'scsi:command_executer/2 up to scsi_command; wait_vector_1 on code of the bench)'
          % (s.counts['parts'], s.counts['lines']))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
