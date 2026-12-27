"""SIMPOS methods the PIMOS applications with an ESP front end need
(docs/apps_plan.md section 3 item 3; psi/app_link.py), as kl0 models
(Python): stand-ins, NOT SIMPOS, whose classes are lost.  Each has its
grade in LABELS.  Installed by kl0.py beside psi/apps_simpos.py."""

LABELS = {
    ('simpos##font', 'instance', 'get_max_size', 3):
        'INTERPOLATED (selector and order USAGE: argus_v if_util.esp:672 `:get_max_size(Font,FW,FH)`, each '
        'character then drawn FW apart and each row FH; held paragraph sends it twice); body OURS: the '
        'largest width and height of the font\'s glyphs, the missing-glyph record 0xffff left out',
    ('simpos##font', 'instance', 'standard_line_and_base', 3):
        'RECONSTRUCTED-FROM-MANUAL (TM-115 p16-18, PRINTED `:standard_line_and_base(F,^Line_height,^Base)`); '
        'the values INFERENCE: the line the tallest cell, the base the largest height above a glyph\'s bias '
        '(the f822 record\'s, the dots below the base line)',
}


# Models of app_link's runs only (App machines' own model table), where
# they differ from the shared ones.  FINDING (2026-12-26): kl0's
# get_atom_token/3 answers the atom's interning number (decision F6-9, from
# cal2.12's four uses, which only order by it); every other held program
# that sends it takes a LIST OF CHARACTER CODES: pax trans.esp:138
# `:enter_atom(Class,H1,[#"t",#"_"|Token])`, icotext henkan_dict.esp:156-159
# and node_make.esp:168-175 (`ap_token(Token,[9323],Data), %[9323] = る`),
# kwic fncSPutf.esp:249, cbcdss recovery.esp:603, desq utilit.esp:304,
# examds make_node.esp:242 and k_prolog.esp:242 (Prolog's name/2).
LINKED_LABELS = {
    ('simpos##symbolizer', 'class', 'get_atom_token', 3):
        'HELD-SOURCE (the uses above): the atom\'s characters as a list of 16-bit codes, the converse of '
        'enter_atom/3 on a list',
    ('simpos##symbolizer', 'class', 'get_number_token', 3):
        'INFERENCE (as get_atom_token/3; USAGE examds k_prolog.esp:244, name/2 of a number): the codes of the '
        'number written as get_number_string/3 writes it',
    ('simpos##symbolizer', 'class', 'get_floating_number_string', 4):
        'INFERENCE (`(#symbolizer, Float, Digits, ^String)`: Digits significant digits, a point always written). '
        'USAGE seqanal rulew.esp:92 writes a description length in tenths, 1077.8, with 5; celplace '
        'init_place.esp:452 a percentage below 100 with 3; KWIC systems.esp:108 the version 3.3 with 2 (its own '
        'runner, kwic_esp.py, takes Digits as decimal places; five places of 1077.8 in single precision would '
        'print 1077.80005)',
}


def linked_models(K):
    """LINKED_LABELS' methods"""
    def codes(m, what):
        a = K.deref(m.x[0])
        if what == 'atom' and not isinstance(a, K.Atom) or \
                what == 'number' and (not isinstance(a, int) or isinstance(a, bool)):
            raise K.Refusal('unbound argument' if isinstance(a, K.Var) else 'built-in',
                            'symbolizer get_%s_token/3 on %r' % (what, a))
        out = K.NIL
        for c in reversed(K.Str(a.name if what == 'atom' else str(int(a))).codes()):
            out = K.Cons(c, out)
        return m.proceed() if m.unify(m.x[1], out) else m.fail()
    out = {('simpos##symbolizer', 'class', 'get_%s_token' % w, 3): (lambda m, w=w: codes(m, w))
           for w in ('atom', 'number')}

    def floating_number_string(m):
        v, d = K.deref(m.x[0]), K.deref(m.x[1])
        if not isinstance(v, (K.Flt, int)) or not isinstance(d, int) or not 1 <= d <= 9:
            raise K.Refusal('unbound argument' if isinstance(v, K.Var) or isinstance(d, K.Var) else 'built-in',
                            'symbolizer get_floating_number_string/4 of %r, %r' % (v, d))
        t = '%.*g' % (int(d), v.value if isinstance(v, K.Flt) else float(int(v)))
        if 'e' in t:
            raise K.Refusal('simpos', 'symbolizer get_floating_number_string/4: %s wants an exponent' % t)
        return m.proceed() if m.unify(m.x[2], K.Str(t if '.' in t else t + '.0')) else m.fail()
    out[('simpos##symbolizer', 'class', 'get_floating_number_string', 4)] = floating_number_string
    assert set(out) == set(LINKED_LABELS)
    return out


def install(models, K):
    """Add the methods to kl0's SIMPOS_MODELS."""
    import windev
    import winfb

    def glyphs(m, what):
        f = K.deref(m.x[2])         # the receiver, after the arguments
        fid = K.deref(m.get_slot(f, 'id'))
        font = winfb.test_11() if fid == 0 else windev.device(m).frame.fonts.get(fid)
        if font is None:
            raise K.Refusal('simpos', 'font %s: no font %r in the display' % (what, fid))
        recs = [r for c, r in font.records.items() if c != 0xffff]
        return recs or list(font.records.values())

    def two(m, a, b):
        return m.proceed() if m.unify(m.x[0], a) and m.unify(m.x[1], b) else m.fail()

    def get_max_size(m):
        rs = glyphs(m, 'get_max_size/3')
        return two(m, max(r[2] for r in rs), max(r[3] for r in rs))

    def standard_line_and_base(m):
        rs = glyphs(m, 'standard_line_and_base/3')
        above = max(r[3] - r[4] for r in rs)
        return two(m, above + max(r[4] for r in rs), above)

    models.update({
        ('simpos##font', 'instance', 'get_max_size', 3): get_max_size,
        ('simpos##font', 'instance', 'standard_line_and_base', 3): standard_line_and_base,
    })
    assert set(LABELS) <= set(models)
