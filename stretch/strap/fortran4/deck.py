"""deck.py -- a job deck's FORTRAN subdecks and the chain of phases over each
source program."""
from . import expand, glean, index, smac1, syntax


class Unit:
    """One compiled source program, the text after each phase kept."""

    def __init__(self, first, cards):
        self.first, self.cards = first, cards
        self.ph3 = syntax.run(cards, first)
        self.ph21 = glean.run(self.ph3)
        self.ph22 = expand.run(self.ph21)
        self.ph23 = index.run(self.ph22)
        self.strap = smac1.run(self.ph23, dict(source_lines(cards, first)))
        self.name = smac1.unit_name(self.ph23)


def source_lines(cards, first):
    return [(str(k), c.rstrip()) for k, c in enumerate(cards, first)]


def split_deck(lines):
    """[(control card or None, first card number, cards)] at the T SUBTYPE
    cards (C22-6751 p.28)."""
    out = [[None, 1, []]]
    for k, c in enumerate(lines, 1):
        c = c.rstrip('\n')
        if c[:1] == 'T' and c[1:9].strip() == '' and c[9:].startswith(('SUBTYPE', 'NODE')):
            out.append([c, k + 1, []])
        elif c[:1] == 'B' and c[9:].startswith(('JOB', 'TYPE')):
            continue
        else:
            out[-1][2].append(c)
    return [tuple(x) for x in out if x[2]]


def programs(cards, first):
    """The source programs of a FORTRAN subdeck: each ends at its END card."""
    out, cur, start = [], [], first
    for k, c in enumerate(cards, first):
        if not cur:
            start = k
        cur.append(c)
        if c[:1] != 'C' and c[:72].replace(' ', '') == 'END':
            out.append((start, cur))
            cur = []
    if any(c.strip() and c[:1] != 'C' for c in cur):
        out.append((start, cur))        # no END card: PH2-1 says so
    return out


def compile_cards(cards, first=1):
    return [Unit(k, cs) for k, cs in programs(cards, first)]


def compile_deck(lines):
    """Every FORTRAN subdeck of a job deck (a deck with no control cards is
    one)."""
    out = []
    for ctl, first, cards in split_deck(lines):
        if ctl is None or 'SUBTYPE,FORTRAN' in ctl:
            out += compile_cards(cards, first)
    return out
