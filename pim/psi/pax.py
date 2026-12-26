#!/usr/bin/env python3
"""PAX, the parallel parser and its DCG-to-KL1 translator (IFS No.39, ICOT
1992), on PIMOS and SIMPOS together: the translator, ESP, run in the
SIMPOS debugger; the KL1 it writes compiled and run by PIMOS from the same
files.  OURS; the harness is psi/app_link.py, its commands there.

    python3 psi/pax.py live SNAP --record psi/app_tapes/pax.json
    python3 psi/pax.py replay psi/app_tapes/pax.json

Archive: docs/nonlocal/ifs/natural-lang/pimos/pax.tar.Z, in memory only.
No string I/O links the halves (docs/apps_plan.md section 3): what does is
the file store.  README's four steps, as it types them:

1. the eight TRANS classes catalogued (package `user`, OURS: INSTALL names
   none); `:new(#new_pax_trans,T).`, `:trans(T,"me:PAX>SF15>sf15",2,_X).`
   The grammar is the archive's SAMPLE/pax.dcg under the README's name,
   sf15.dcg (exc.kl1's module is already sf15_exc and pax_start.kl1 already
   calls sf15_t, the names step 2 asks for).  It writes ten KL1 files on
   the PSI, of which PIMOS reads every byte through the held
   pimfep##pimos_file (App.codes: 201-205 are the PSI's).
2. in the Listener, `cd "me:PAX>SF15".` and `compile([...]).`  The README's
   list is of another grammar (sf15_0 to sf15_16); here the ten files made,
   exc, pax_start, and util, which exc.kl1 calls (oxford_util) and the
   README's list leaves out.
3. `pax_start:go(In, N, ^Out).` with N = 1, one PE.

The oracle, PRINTED: doc.tex's table of the 11 test sentences (its
appendix), the words of each and the number of its parses.  COUNT_KL1
(OURS) counts the elements of Out."""
import re
import sys

import app_link as A

DIR = '>sys>user>pmpsi>PAX>SF15>'       # me: is the user's home
MADE = ['sf15_%d' % i for i in range(9)] + ['sf15_t']
MODULES = MADE + ['exc', 'util', 'pax_start', 'count']

COUNT_KL1 = b""":- module count.
:- public go/3.
go(In, N, C) :- true | pax_start:go(In, N, Out), count(Out, 0, C).
count([_|T], K, C) :- K1 := K + 1 | count(T, K1, C).
count([], K, C) :- true | C = K.
"""
# doc.tex "\\subsection{test sentences}" (the appendix, 1 to 11), as
# SAMPLE/sample.txt writes them, a comma the grammar's word `comma`
SENTENCES = [
    'i open the window',
    'diagram is an augmented grammar',
    'the structural relations are holding among constituents',
    'it is not tied to a particular domain of applications',
    'diagram analyzes all of the basic kinds of phrases and sentences',
    'this paper presents an explanatory overview of a large and complex grammar that is used in a sentence',
    'the annotations provide important information for other parts of the system that interpret the '
    'expression in the context of a dialogue',
    'for every expression it analyzes, diagram provides an annotated description of the structural '
    'relations holding among its constituents',
    'procedures can also assign scores to an analysis, rating some applications of a rule as probable or '
    'as unlikely',
    'this paper provides an explanatory overview of a large and complex grammar that is used in a sentence, '
    'important information for other parts of the system that interpret the expression in the context of a '
    'dialogue and diagram which provides an annotated description of the structural relations holding among '
    'its constituents for every expression and analyzes all of the basic kinds of phrases and sentences and '
    'procedures that assign scores to an analysis and rating some applications of a rule as probable or as '
    'unlikely',
    'the pax is a very fast natural language processing system divided into three parts which are the input '
    'part of sentences, the output part of results which are parse trees and the analysis part which '
    'analyzes natural language sentences using a bottom up breadth first algorithm that is called left '
    'corner parsing and the layered stream method that is a broadly applicable paradigm for all solution '
    'search problems, and the input program and the output program run on the front end processor that is '
    'psi ii machine and the parser is the main part of this system which runs on the multi psi in parallel',
]
# doc.tex's table: words, parses
WORDS = [4, 5, 7, 10, 11, 18, 21, 19, 20, 86, 107]
PARSES = [1, 1, 2, 1, 2, 1, 5, 1, 6, 460, 402]


def words(i):
    """sentence I's (from 0) word list"""
    return SENTENCES[i].replace(',', ' comma').split()


class Pax(A.App):
    name = 'pax'
    archive = 'natural-lang/pimos/pax.tar.Z'
    esp = r'^TRANS/.*\.esp\.\d$'
    lines = ['setenv task:package=work', 'listener']
    psi_dirs = ['>sys>user>pmpsi>PAX', DIR[:-1]]
    psi_files = [(DIR + 'sf15.dcg', 'SAMPLE/pax.dcg'), (DIR + 'exc.kl1', 'SAMPLE/exc.kl1'),
                 (DIR + 'util.kl1', 'SAMPLE/util.kl1'), (DIR + 'pax_start.kl1', 'TRANS/pax_start.kl1.1'),
                 (DIR + 'count.kl1', COUNT_KL1)]
    screens = dict(end='pax_1_trans.png')
    codes = (601, 201, 202, 203, 204, 205)

    def actions(self):
        a = [
            (A.DEBUGGER, None, 'debugger', 'README 1'),
            (['keys', ':new(#new_pax_trans,T).'], None, 'new', 'README 1'),
            (['keys', ':trans(T,"me:PAX>SF15>sf15",2,_X).'], None, 'trans', 'README 1'),
            (['listener', 'cd "me:PAX>SF15".'], None, 'cd', 'README 3'),
            (['listener', 'compile([%s]).' % ','.join('"%s"' % n for n in MODULES)], None, 'compile', 'README 3'),
            (['listener', 'pax_start:go([%s],1,Out).' % ','.join(words(0))], None, 'go', 'README 4')]
        a += [(['listener', 'count:go([%s],1,C%d).' % (','.join(words(i)), i + 1)], None, 's%d' % (i + 1),
               'doc.tex, the test sentences') for i in range(len(SENTENCES))]
        return a


def counts(window):
    """{sentence: parses} from the Listener's bindings `Cn = K`"""
    return {int(n): int(k) for n, k in re.findall(r'\bC(\d+) = (\d+)', window)}


APP = Pax()
if __name__ == '__main__':
    sys.exit(APP.main(sys.argv))
