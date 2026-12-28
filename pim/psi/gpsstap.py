#!/usr/bin/env python3
"""gpsstap, the Group Problem Solving System for Task Allocation Problems
(IFS No.60, Mitsubishi Electric and ICOT, 1992), on PIMOS and SIMPOS
together.  OURS; the harness is psi/app_link.py, its commands there
(compile, live SNAP, replay TAPE):

    python3 psi/gpsstap.py live SNAP [--drive async|sync] [--record TAPE] [--shots PREFIX]
    python3 psi/gpsstap.py replay psi/app_tapes/gpsstap_async.json [--drive async]

Archive: docs/nonlocal/ifs/exper-apps/pimos/gpsstap.tar.Z, read in memory
only.  The session is its INSTALL's (3) or (4) and its README's part 2, with
the example of 15 trucks, on one PE:

  cd, take            the ten (sync: twelve) modules compiled, relinked,
                      unloaded to async.sav (sync.sav)
  getPlan0(..)        the goal as the README types it; the truck agents
                      read their plans
  do_it               "After a few minutes, you have a new menu, then
                      select "do_it" in the menu": every default kept
  whole, time         two buttons of the result window (pPlanMCM.esp)
  exit, yes           its first button; "output the plans?" (pTop.esp
                      readMenu/3): Yes, and agentN.planS written per truck

  async   ITM-A, the agents asynchronous
  sync    ITM-S, synchronous

The archive prints no result.  live adds to its tape what the written plans
say (`plans`: each truck's lateness and its delivery tasks), and
test_gpsstap.py works the rest out from the example's own files.
"""
import json
import re
import sys

import app_link as A
import esp_c_standins as E

HOME = '>sys>user>pmpsi'
GRAPH = A.waits_in('gpsstap##planTotalEvalWindow')
CHOICE = A.waits_in('simpos##standard_choice_window')
MENU = A.waits_in('gpsstap##planTop', 'simpos##stream')


def points(text):
    """a plan's point(No, Task, Shop, X, Y, Time, Limit, Type), as tuples"""
    return [tuple(map(int, p.split(','))) for p in re.findall(r'point\(([^)]*)\)', text) if p.count(',') == 7]


def summary(text):
    """(lateness, tasks) of a truck's plan: a delivery is a point with a
    task and a shop and Type >= 0 (-1: at the centre), late by Time - Limit
    (planAData.kl1; checked against what the program sends)"""
    ps = [p for p in points(text) if p[2] and p[7] >= 0]
    return sum(max(0, p[5] - p[6]) for p in ps), [p[1] for p in ps]


class Gpsstap(A.App):
    name = 'gpsstap'
    archive = 'exper-apps/pimos/gpsstap.tar.Z'
    esp = r'^gpsstap/esp/[^/]+\.esp$'
    package = 'gpsstap'         # INSTALL (2) [3]
    drive = way = 'async'
    # its goals carry priorities, some not yet computed when the goal is
    # made (planTop.kl1 top_loop: getLastPlan(..)@priority(Pri)); unload's
    # buffer (native_pim, ref/native main.rs --insurance)
    prio, insurance = True, 1_000_000
    standin_files = ('temporary_scrolling_menu',)
    standin_adds = {
        'as_graphics': E.GRAPHICS_FAN + E.GRAPHICS_GRAPH, 'basic_window': E.BASIC_SELECT + E.BASIC_CENTER,
        'labeled_sash': E.SASH_LABEL_FONT, 'mathematical_functions': E.MATH_ASIN,
        'standard_choice_window': E.CHOICE_ITEMS, 'standard_io_window': E.SIO_MAXIMUM + E.SIO_CANVAS,
        'window_without_label': E.FLAGS}
    standin_edits = {
        'as_graphics': E.GRAPHICS_CANVAS + E.GRAPHICS_FAN_SHAPE + E.GRAPHICS_STRING,
        'as_menu': E.MENU_COLUMNS, 'standard_choice_window': E.CHOICE_JOIN}
    # pTotalEW.esp makeString/2 copies six characters of a string of five;
    # the sixth blank added (OURS; kl0 refuses to read past a string's end)
    mends = {'gpsstap/esp/pTotalEW.esp': [(b'set_substring(String,0,6,"     ")', b'set_substring(String,0,6,"      ")')]}
    serve = [(r'^gpsstap/(async|ex15)/', 'gpsstap/')]
    # its last button is on the menu of pTop.esp :io(2) (sync: :io(1)),
    # put in the screen's middle; the place OBSERVED
    DO_IT_AT = (365, 522)
    screens = dict(do_it='gpsstap_1_menu.png', whole='gpsstap_2_result.png', exit='gpsstap_3_time.png')

    @property
    def lines(self):
        return ['setenv task:package=work', 'cd("%s>%s")' % (HOME, self.way), 'take("%s.com")' % self.way, 'listener']

    def actions(self):
        ex = HOME + '>ex15'
        goal = 'planTop:getPlan0("%s>ex15map30.plan","%s>ex15rt25.plan","%s",0,time,1).' % (ex, ex, ex)
        return [
            (['listener', goal], None, 'getPlan0', 'README 2 (1-3) [1]'),
            (['mouse', 'l'] + list(self.DO_IT_AT), CHOICE, 'do_it', 'README 2 (1-3) [2]'),
            (['click', 'l', 600, 281], GRAPH, 'whole', 'pPlanMCM.esp toAll'),
            (['click', 'l', 520, 281], GRAPH, 'time', 'pPlanMCM.esp time'),
            (['click', 'l', 45, 281], GRAPH, 'exit', 'pPlanMCM.esp exit'),
            (['click', 'l', 624, 481], MENU, 'yes', 'pTop.esp readMenu/3 file')]

    def live(self, snap, record=None, actions=None):
        res, psi, pim = A.App.live(self, snap, record=record, actions=actions)
        plans = {}
        for path, raw in getattr(pim.dev, 'written', {}).items():
            m = re.search(r'>agent(\d+)\.plan\d+$', path)
            if m:
                plans[int(m.group(1))] = summary(psi_text(raw))
        res['plans'] = plans
        if record:
            with open(record) as f:
                tape = json.load(f)
            tape['result']['plans'] = plans
            with open(record, 'w') as f:
                json.dump(tape, f, indent=0)
        return res, psi, pim


def psi_text(raw):
    """a file PIMOS wrote, 16-bit JIS or bytes, as text"""
    import struct
    import simpos_fs as FS
    if raw[:1] >= b'!' and raw[:1] <= b'#':
        return FS.text_of(struct.unpack('>%dH' % (len(raw) // 2), raw[:len(raw) // 2 * 2]))
    return raw.decode('latin-1')


class Sync(Gpsstap):
    name = 'gpsstap_sync'
    drive = way = 'sync'
    DO_IT_AT = (355, 498)
    # sync.com names s-agentName.kl1, s-planAData.kl1 and s-planAgent.kl1;
    # the archive has them as .kl
    serve = [(r'^gpsstap/(sync|ex15)/.*(kl1|com|plan|plan0)$', 'gpsstap/')] + [
        (r'^gpsstap/sync/%s\.kl$' % n, 'sync>%s.kl1' % n) for n in ('s-agentName', 's-planAData', 's-planAgent')]
    screens = dict(whole='gpsstap_4_sync.png')


APP = Gpsstap()
DRIVES = {a.drive: a for a in (APP, Sync())}
if __name__ == '__main__':
    sys.exit(DRIVES[sys.argv[sys.argv.index('--drive') + 1] if '--drive' in sys.argv else 'async'].main(sys.argv))
