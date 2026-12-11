#!/usr/bin/env python3
"""Recreation plan S9 / C4 (2026-12-10): the SIMPOS file-system classes of
TR-524 Appendix A, stood in from their printed form.

TR-524 (K. Yoshida, "The SIMPOS Distributed File System", ICOT, 1989)
App. A, PDF pp37-38, prints nine class definitions, transcribed in
docs/simpos/printed/listings/tr0524_p37.esp and tr0524_p38.esp:
binary_file, local_binary_file, logical_file, local_logical_file,
logical_object, binary_file_accessor, file_accessor, remote_binary_file,
buffer.  psi/standin/ has a stand-in for each (labels PRINTED /
HELD-SOURCE (CESP port) / INFERENCE / OURS per method).

- test_names: the nine class names, read from the two listing pages,
  are the stand-ins' and the TR-524 PRINTED rows of
  docs/simpos/printed/classes.tsv; each stand-in's natures are the
  printed ones, in order; every printed method (class or instance part,
  name and arity counted with the receiver) is in its stand-in, in the
  same part; the label audit counts PRINTED exactly those
  (test_audit_printed).  The one printed head this reads differently is listed in
  DEVIATIONS (local_logical_file's class l_call, printed with a lost
  brace).
- test_printed_examples: TR-524's own in-text examples, PDF p12-p14
  (listings tr0524_p12/p13/p14.esp, the local ones), run on kl0 over a
  mounted tree through the printed chain (external method, g_call,
  l_call, send_receive, do_*, interface, the OURS physical file): the
  file ends "To be, or not to be.That is the question! " (the strings of
  the three examples in the order they are added; submit/wait run at
  once, OURS, so ID1's add lands before ID2's).
- test_read_data: binary_file_accessor's printed read_data/2 reads a
  mounted file back.
- test_fep_write_chain: the held pimfep##pimos_file's write path
  (make_only/3, open(File, shared, suppress), accessor/2,
  request_data_size/2, write_data/2, write_next/1, close/1) on the
  printed classes, as FepStore in test_mendels.py drives it.
- test_remote_refused: TR-524 p18's remote example refuses loud (ROAM is
  not modelled).

- test_put_data_sets_size: buffer put_data/2 sets the size to the
  string's (INFERENCE; the CESP port keeps an earlier size).

Injections, OBSERVED 2026-12-10 (tools/injections/simpos_fs_classes.json,
tools/inject_run.py; tests this file and test_mendels.py FepStore; each
restored by the tool, `git diff` clean after), 9/9 caught:
  accessor_as_printed_File (the printed unbound File): test_fep_write_chain,
      test_printed_examples, test_write_then_read
  natures_reordered (binary_file): test_natures
  l_call_add_reads (local_binary_file): test_printed_examples, test_read_data
  g_call_no_local (logical_object): test_delete_and_expunge,
      test_fep_write_chain, test_printed_examples, test_read_data,
      test_write_then_read
  write_next_no_increment (accessor): test_fep_write_chain
  put_data_keeps_size (buffer, the CESP port's rule): test_put_data_sets_size
      (not caught until that test was added)
  physical_add_prepends (simpos_files.py): test_printed_examples
  remote_or_local_unwrapped: test_models_labelled, test_printed_examples,
      test_read_data
  physical_open_not_marked: test_fep_write_chain, test_printed_examples,
      test_read_data, test_write_then_read
"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
PIM = os.path.join(HERE, '..')
LISTINGS = os.path.join(PIM, 'docs', 'simpos', 'printed', 'listings')
CLASSES_TSV = os.path.join(PIM, 'docs', 'simpos', 'printed', 'classes.tsv')

NINE = ['binary_file', 'local_binary_file', 'logical_file', 'local_logical_file',
        'logical_object', 'binary_file_accessor', 'file_accessor',
        'remote_binary_file', 'buffer']

# (class, part, name, printed arity) -> the stand-in's arity, and why
DEVIATIONS = {
    ('local_logical_file', 'class', 'l_call', 6): 3,   # lost brace: {Lfile, Pathname, OpenMode, RequestMode}
}


def split_args(s):
    """Top-level arguments of a head's text (after the opening paren)."""
    depth, args, cur = 0, [], ''
    for ch in s:
        if ch in '({[':
            depth += 1
        elif ch in ')}]':
            if depth == 0:
                if ch == ')':
                    args.append(cur)
                    return args
                continue          # a stray closing brace (as printed)
            depth -= 1
        if ch == ',' and depth == 0:
            args.append(cur)
            cur = ''
        else:
            cur += ch
    raise ValueError('unterminated head %r' % s[:60])


def printed_classes():
    """{class: {'natures': [...], 'methods': {(part, name, arity)}}} from
    the two App. A listing pages."""
    text = ''
    for f in ('tr0524_p37.esp', 'tr0524_p38.esp'):
        with open(os.path.join(LISTINGS, f), encoding='utf-8') as fh:
            text += '\n'.join(l for l in fh.read().splitlines() if not l.lstrip().startswith('%')) + '\n'
    out = {}
    for m in re.finditer(r'class\s+(\w+)\s+has(.*?)\bend\.', text, re.S):
        name, body = m.group(1), m.group(2)
        nat = re.search(r'\bnature\s+([^;]*);', body)
        natures = [n.strip() for n in nat.group(1).split(',')] if nat else []
        natures = [re.sub(r'%.*', '', n).strip() for n in natures]
        part, methods = 'class', set()
        # a head starts its line (bodies are indented, as printed)
        for mm in re.finditer(r'^\s*instance\b|^:(\w+)\(', body, re.M):
            if mm.group(0).strip() == 'instance':
                part = 'instance'
                continue
            args = split_args(body[mm.end():])
            methods.add((part, mm.group(1), len(args)))
        out[name] = dict(natures=natures, methods=methods)
    return out


def standin_templates():
    import espc
    return {t.id.split('##')[1]: t for t in espc.standins(NINE)}


class Names(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.P = printed_classes()
        cls.T = standin_templates()

    def test_names(self):
        self.assertEqual(sorted(self.P), sorted(NINE))
        self.assertEqual(sorted(self.T), sorted(NINE))
        rows = set()
        with open(CLASSES_TSV, encoding='utf-8') as fh:
            for line in fh:
                f = line.rstrip('\n').split('\t')
                if len(f) > 6 and f[6] == 'TR-524' and f[5] in ('PRINTED-SOURCE', 'PRINTED-INTERFACE') \
                        and f[7].strip() in ('37', '38'):
                    rows.add(f[0])
        self.assertEqual(sorted(rows), sorted(NINE))

    def test_natures(self):
        for c in NINE:
            got = [n.split('##')[1] for n in self.T[c].natures if n != 'simpos##' + c]
            self.assertEqual(got, self.P[c]['natures'], c)

    def test_methods(self):
        missing = []
        for c in NINE:
            t = self.T[c]
            have = {('class', p.name, p.arity) for p in t.class_preds} | \
                   {('instance', p.name, p.arity) for p in t.instance_preds}
            for part, name, n in sorted(self.P[c]['methods']):
                n2 = DEVIATIONS.get((c, part, name, n), n)
                if (part, name, n2) not in have:
                    missing.append((c, part, name, n))
        self.assertEqual(missing, [])

    def test_audit_printed(self):
        # the label audit (tools/standin_audit.py) counts PRINTED exactly
        # the printed methods of the nine, no more and no fewer
        sys.path.insert(0, os.path.join(PIM, 'tools'))
        import standin_audit
        got = set()
        for r in standin_audit.esp_methods():
            c, rest = r['id'].split(':', 1)
            if c in NINE and r['label'] == 'PRINTED' and '(' not in rest:
                part, sel = ('class', rest[6:]) if rest.startswith('class ') else ('instance', rest)
                name, n = sel.rsplit('/', 1)
                got.add((c, part, name, int(n)))
        want = {(c, part, name, DEVIATIONS.get((c, part, name, n), n))
                for c in NINE for part, name, n in self.P[c]['methods']}
        self.assertEqual(sorted(got), sorted(want))
        # file_accessor's printed instance attributes
        self.assertEqual(sorted(s.name for s in self.T['file_accessor'].instance_slots),
                         ['buffer', 'file', 'file_marker'])

    def test_printed_count(self):
        # OBSERVED 2026-12-10: the printed methods, per class ((part, name,
        # arity) once each; the four l_call clauses are one l_call/3): 33
        self.assertEqual({c: len(self.P[c]['methods']) for c in NINE}, {
            'binary_file': 5, 'local_binary_file': 3, 'logical_file': 1,
            'local_logical_file': 3, 'logical_object': 0,
            'binary_file_accessor': 10, 'file_accessor': 3,
            'remote_binary_file': 6, 'buffer': 2})


def machine():
    """A kl0 machine on the six held FEP packages and the SIMPOS
    stand-ins, with psi/simpos_fs.py's tree mounted (test_espc.py
    fs_machine's recipe)."""
    import espc
    import kl0 as K
    import simpos_fs
    lib = K.load_six()
    for t in espc.standins():
        lib.add(t)
    m = K.Machine(lib, max_steps=600000)
    simpos_fs.mount(m)
    return K, m


class Chain(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.K, cls.m = machine()

    def send(self, recv, name, args):
        """:name(recv, args...) run to its first solution (its bindings
        kept): True, or False when it fails.  The receiver goes last."""
        return next(self.m.solve_send(recv, name, list(args) + [recv]), False) is True

    def text(self, f):
        return self.K.deref(self.m.get_slot(f, 'contents')).text

    def test_printed_examples(self):
        K, m = self.K, self.m
        B = K.ClassRef('simpos##binary_file')
        path = '>sys>user>s9_humm.txt'
        # (1) TR-524 PDF p12
        f = K.Var()
        self.assertTrue(self.send(B, 'make', [f, K.Str(path)]))
        self.assertTrue(self.send(K.deref(f), 'add_data', [K.Str('To be, ')]))
        self.assertTrue(self.send(K.deref(f), 'close', []))
        # (2) TR-524 PDF p12-13
        f = K.Var()
        self.assertTrue(self.send(B, 'open', [f, K.Str(path), K.Atom('shared'), K.Atom('immediate')]))
        f = K.deref(f)
        acc, id1, id2 = K.Var(), K.Var(), K.Var()
        self.assertTrue(self.send(f, 'accessor', [acc]))
        self.assertTrue(self.send(f, 'put_data', [K.Str('or ')]))
        self.assertTrue(self.send(f, 'submit_add', [id1, K.Atom('suppress')]))
        self.assertTrue(self.send(K.deref(acc), 'put_data', [K.Str('not to be.')]))
        self.assertTrue(self.send(K.deref(acc), 'submit_add', [id2, K.Atom('suppress')]))
        self.assertTrue(self.send(f, 'wait', [id1]))
        self.assertTrue(self.send(K.deref(acc), 'wait', [id2]))
        self.assertEqual(K.deref(acc).cid, 'simpos##binary_file_accessor')
        # (3) TR-524 PDF p14
        g = K.Var()
        self.assertTrue(self.send(B, 'open', [g, K.Str(path), K.Atom('output'), K.Atom('immediate')]))
        g = K.deref(g)
        self.assertTrue(self.send(g, 'add_data', [K.Str('That is ')]))
        self.assertTrue(self.send(g, 'add_data', [K.Str('the question! ')]))
        self.assertTrue(self.send(g, 'close', []))
        self.assertIs(g, f)            # OURS: one instance per directory entry
        self.assertEqual(self.text(g), 'To be, or not to be.That is the question! ')
        self.assertEqual(m.get_slot(g, 'size'), 2 * len('To be, or not to be.That is the question! '))

    def test_read_data(self):
        K = self.K
        B = K.ClassRef('simpos##binary_file')
        path = '>sys>user>s9_read.txt'
        f = K.Var()
        self.assertTrue(self.send(B, 'make', [f, K.Str(path)]))
        self.assertTrue(self.send(K.deref(f), 'add_data', [K.Str('abc')]))
        self.assertTrue(self.send(K.deref(f), 'close', []))
        g, s = K.Var(), K.Var()
        self.assertTrue(self.send(B, 'open', [g, K.Str(path), K.Atom('input'), K.Atom('immediate')]))
        self.assertTrue(self.send(K.deref(g), 'read_data', [s]))
        self.assertEqual(K.deref(s).text, 'abc')

    def test_fep_write_chain(self):
        K, m = self.K, self.m
        B = K.ClassRef('simpos##binary_file')
        f, acc = K.Var(), K.Var()
        self.assertTrue(self.send(B, 'make_only', [f, K.Str('>sys>user>s9_fep.txt')]))
        f = K.deref(f)
        self.assertTrue(self.send(f, 'open', [K.Atom('shared'), K.Atom('suppress')]))
        self.assertTrue(self.send(f, 'accessor', [acc]))
        acc = K.deref(acc)
        for piece in ('first ', 'second'):
            self.assertTrue(self.send(acc, 'request_data_size', [2 * len(piece)]))
            self.assertTrue(self.send(acc, 'write_data', [K.Str(piece)]))
            self.assertTrue(self.send(acc, 'write_next', []))
        self.assertTrue(self.send(f, 'close', []))
        self.assertEqual(self.text(f), 'first second')
        self.assertEqual(m.get_slot(f, 'size'), 24)
        self.assertEqual(K.deref(m.get_slot(f, 'opened')), 0)

    def test_put_data_sets_size(self):
        # buffer.esp put_data/2: the size becomes the string's (INFERENCE
        # from TR-524 PDF p12; the CESP port keeps an earlier size), so a
        # request_data_size/2 before it does not cut the data
        K = self.K
        B = K.ClassRef('simpos##binary_file_accessor')
        acc, s = K.Var(), K.Var()
        self.assertTrue(self.send(B, 'create', [acc, 0]))
        acc = K.deref(acc)
        self.assertTrue(self.send(acc, 'request_data_size', [2]))
        self.assertTrue(self.send(acc, 'put_data', [K.Str('abcd')]))
        self.assertTrue(self.send(acc, 'get_data', [s]))
        self.assertEqual(K.deref(s).text, 'abcd')

    def test_remote_refused(self):
        K = self.K
        B = K.ClassRef('simpos##binary_file')
        with self.assertRaises(K.Refusal):
            self.send(B, 'open', [K.Var(), K.Str('icpsi200::>sys>user>gee>humm.txt'),
                                  K.Atom('exclusive'), K.Atom('suppress')])


if __name__ == '__main__':
    unittest.main()
