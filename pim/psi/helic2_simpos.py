"""SIMPOS pieces HELIC-II's displays call (IFS No.54, IF>PROGRAM) that the
stand-ins lacked.  App-local: helic2.Helic2 adds them to its own PSI only."""
import kl0 as K
import kwic_esp

# LABELS.
# standard_temporary_scrolling_menu: the shared stand-in since 2026-12-27
#   (standin/standard_temporary_scrolling_menu.esp, sme); PRINTED name only (docs/simpos/subsystems/
#   window.md §4); HELD USAGE CBR/ESP/objMenu.esp:14-19 and LEGAL/ESP/
#   LSimMenu.esp:15-20: options, clear_items, add_items, activate, read (the id
#   or `abort`), deactivate, all temporary_menu's.  OURS: that class, as the
#   stand-in temporary_single_scrolling_menu is: the whole list in sight, so
#   nothing scrolls.
# with_mouse_scroll: window.md's row (a mix-in, `scroll_request(Offset)` read,
#   1985); HELD USAGE LEGAL/ESP/scview.esp:10, whose program reads no such
#   request.  OURS: empty.
STANDIN = """
class with_mouse_scroll has
instance
end.
"""


def quote_atom(m):
    """:quote_atom(Buffer) on a standard_io_buffer: HELD USAGE 9 calls, each
    before :putt/2 of a term another :gett/2 reads.  INFERENCE: atoms are
    written quoted where a reader needs it, which is what the stand-in's
    putt/2 does already (as unquote_atom/1's opposite, standin/
    pmacs_window.esp).  Body OURS."""
    return m.proceed()


def glyph_set(m, f, what):
    """the display's font F (a font instance) stands for, as linked_simpos"""
    import windev
    import winfb
    fid = K.deref(m.get_slot(f, 'id'))
    font = winfb.test_11() if fid == 0 else windev.device(m).frame.fonts.get(fid)
    if font is None:
        raise K.Refusal('simpos', 'font %s: no font %r in the display' % (what, fid))
    return font


def font_get_size(m):
    """:get_size(Font, Char, ^Width, ^Height, ^Base): HELD USAGE LEGAL/ESP/
    grmenu.esp:173 and astree.esp:135 (PIMOS's own menus have the same code),
    `:get_size(Font, #" ", X, _, _)`, X the width of a character's place.
    INFERENCE: the height and base after it, a glyph record's order.
    OURS: a code the font lacks has the size of its first glyph."""
    code, f = K.deref(m.x[0]), K.deref(m.x[4])
    font = glyph_set(m, f, 'get_size/5')
    r = font.records.get(code) or next(r for c, r in sorted(font.records.items()) if c != 0xffff)
    return m.proceed() if m.unify(m.x[1], r[2]) and m.unify(m.x[2], r[3]) and m.unify(m.x[3], r[4]) else m.fail()


def get_character_font(m):
    """:get_character_font(#with_character, ^Font): HELD USAGE LEGAL/ESP/
    grmenu.esp:132, the font of a menu given none.  INFERENCE: a window's
    default font; OURS: a font instance of the display's default here, id 0
    (test_11)."""
    f = K.new_instance(m.lib, 'simpos##font', m)
    font = glyph_set(m, f, 'get_character_font/2')
    m.set_slot(f, 'name', K.Str('font:test_11.font'))
    m.set_slot(f, 'width', max(r[2] for r in font.records.values()))
    m.set_slot(f, 'height', max(r[3] for r in font.records.values()))
    return m.proceed() if m.unify(m.x[0], f) else m.fail()


MODELS = {
    ('simpos##standard_io_buffer', 'instance', 'quote_atom', 1): quote_atom,
    ('simpos##directory', 'class', 'retrieve_with_wildcard', 3): kwic_esp.retrieve_with_wildcard3,
    ('simpos##font', 'instance', 'get_size', 5): font_get_size,
    ('simpos##with_character', 'class', 'get_character_font', 2): get_character_font,
}
