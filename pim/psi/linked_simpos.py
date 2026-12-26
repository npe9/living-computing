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
