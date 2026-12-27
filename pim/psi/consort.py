#!/usr/bin/env python3
"""CONSORT, the combined constraint solver for nonlinear inequalities (IFS
No.63, ICOT 1992), on PIMOS and SIMPOS together.  OURS; the harness is
psi/app_link.py, its commands there.

    python3 psi/consort.py live SNAP --record psi/app_tapes/consort.json
    python3 psi/consort.py replay psi/app_tapes/consort.json

Archive: docs/nonlocal/ifs/exper-apps/pimos/consort.tar.Z, in memory only.
Its KL1 files are the ones desq.tar.Z holds, byte for byte, so psi/desq.py's
session runs it whole, 510 questions and answers.  This is its other entry,
main.kl1's start(FileName,new,Time): the questions read from a file by the
class user##data_get, which only desq's archive has
(esp/long/data_get_iso.esp).  INSTALL says how to compile it (comp_4p.com;
here its lines as desq.py types them) and no document says how to run it.

The questions, OURS (no data file is held): x + y = 10, p = x y, x >= 1,
p >= 21.  The exact ranges are x, y in [3, 7] and p in [21, 25].  An
equation is given solved for each of its variables, as desq gives them; a
line with a term to be read ends with a full stop (data_get reads it with
gett/2)."""
import sys

import app_link as A
import desq

FILE = 'rect.dat'


def equation(name, *forms):
    return 'enter_relation([((%s,1,0),exp,[%s])]).' % (
        name, ','.join('(%s=%s,[%s,%s])' % (v, e, v, others) for v, e, others in forms))


def inequality(name, text, var):
    return 'enter_relation([((%s,1,0),ineq,[(%s,[%s])])]).' % (name, text, var)


QUESTIONS = [
    'all_reset', 'reset', 'set_loop_number(3)',
    equation('sum', ('x', '10+(-y)', 'y'), ('y', '10+(-x)', 'x')),
    equation('area', ('p', 'x*y', 'x,y'), ('x', 'p/y', 'p,y'), ('y', 'p/x', 'p,x')),
    inequality('low', 'x>=1', 'x'), 'get_alldics',
    inequality('large', 'p>=21', 'p'), 'get_alldics',
    'evaluate({(>=),p,0}).', 'evaluate({(>=),x,8}).', 'evaluate({(>=),x,5}).']


class DataGet(A.App):
    archive = desq.Desq.archive
    esp = r'^desq/src/esp/long/data_get_iso\.esp$'


class Consort(desq.Desq):
    name = 'consort'
    archive = 'exper-apps/pimos/consort.tar.Z'
    serve = [(r'^consort/src/kl1_source/', 'consort/src/')]
    psi_files = [('>sys>user>pmpsi>' + FILE, '\n'.join(QUESTIONS + ['']).encode('ascii'))]
    screens = dict(return_key='consort_1_answers.png')
    lines = property(lambda self: desq.APP.lines)

    def esp_sources(self):
        return {**desq.APP.esp_sources(), **DataGet().esp_sources()}

    def compile_esp(self):
        return A.App.compile_esp(self)

    def actions(self):
        return [(['listener', 'kl1_start:start("me:%s",new,T).' % FILE], None, 'start', 'main.kl1:29'),
                (['type', 700, 240, ''], A.waits_in('user##data_get', 'simpos##pmacs_window'), 'return_key',
                 'data_get_iso.esp:69, getl/2 at the end of the file')]


APP = Consort()
if __name__ == '__main__':
    sys.exit(APP.main(sys.argv))
