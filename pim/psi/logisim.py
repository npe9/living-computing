#!/usr/bin/env python3
"""LOGISIM, the parallel logic simulator using Time Warp (IFS No.59, ICOT
1992), on PIMOS and SIMPOS together: the simulator, KL1, on PIMOS; its
display, the ESP class simulation##simulation, on the PSI, linked by the
FEP's string I/O.  OURS; the harness is psi/app_link.py, its commands
there.

    python3 psi/logisim.py live SNAP --record psi/app_tapes/logisim.json
    python3 psi/logisim.py replay psi/app_tapes/logisim.json

Archive: docs/nonlocal/ifs/exper-apps/pimos/logisim.tar.Z, in memory only.
The README's session: simulation.esp catalogued in the package
`simulation` (INSTALL 2); `take("compile.com").`; `main:simulation.`; the
parameters; then the buttons of the display's MOUSE SELECT to the end.

- The circuit: s13207.256d12, one of the README's "prepared circuits",
  sent byte for byte (INSTALL: "transferred by Image mode").  The Node and
  the Def_dir are answered with the return key alone (the README's current
  FEP).
- The parameters (`n` at "all parameters are OK", then one line each):
  TMax 400 and StkLmt 20000, the monitors PrfmMon, Memrep and Histgram on;
  the rest the defaults.  OURS: the default TMax 20000 on one PE does not
  fit the emulator's heap (the archive's machine had 256 PEs).  With StkLmt
  5000 the run never ends: more than 5000 messages lie at one virtual time,
  so each GVT operation frees nothing and asks for the next (MEASURED, 800
  of them, the same three output packets over and over): the program's own
  behaviour, README "StkLmt".
- simulation.esp's nature line is switched as its own comment says ("To be
  used for pimos string device"; as shipped it is as_program, "To be used
  for test").

No printed result: docE.tex reports speedups on 1 to 256 PEs."""
import sys

import app_link as A
import fep_bridge as FB

# the display's buttons (simulation.esp mouse_ctrl_multi/4): 50 dots apart
BUTTON = (1122, 327)
MOUSE = A.waits_in('simulation##mouse_window')
CIRCUIT = 's13207.256d12'
# the answers to expand.kl1's parameter questions, in its order; '' keeps
# the default
PARAMETERS = ['n', '', '', '400', '', '20000', '', '', '', '', '', '', '', '', '', '', '', '', 'on', 'on', 'on']


def button(n):
    return ['click', 'l', BUTTON[0], BUTTON[1] + 50 * n]


class Logisim(A.App):
    name = 'logisim'
    package = 'simulation'
    archive = 'exper-apps/pimos/logisim.tar.Z'
    esp = r'^logisim/simulation\.esp$'
    serve = [(r'^logisim/[^/]+\.(kl1|com)$', None)]
    serve_raw = [('logisim/' + CIRCUIT, CIRCUIT)]
    lines = ['setenv task:package=work', 'listener', 'take("compile.com").']
    mends = {'logisim/simulation.esp': [
        (b'    %  pimfep##as_pimos_string_io_device;', b'       pimfep##as_pimos_string_io_device;'),
        (b'       as_program;                         %%% To be used for test.', b'       %%% To be used for test.')]}
    screens = dict(expand='logisim_1_window.png', amtc='logisim_2_results.png', right='logisim_3_scrolled.png')

    def actions(self):
        def b(n, label, why):
            return (button(n), MOUSE, label, why)
        run, end, scroll = 'README 5, simulation', 'demo_io.kl1 retry_ask', 'simulation.esp io 600'
        return [
            (['listener', 'main:simulation.'], None, 'go', run),
            (['pimos', CIRCUIT], None, 'file', 'README 5, Filename'),
            (['pimos', ''], None, 'node', 'README 5, Node name'),
            (['pimos', ''], None, 'dir', 'README 5, Dir name'),
            (['pimos'] + PARAMETERS, None, 'change', 'README 5, use pe to Histgram'),
            b(0, 'expand', 'the button "expand start"'),
            b(0, 'start', 'the button "simulation start"'),
            b(1, 'amtc', scroll), b(0, 'left', scroll), b(1, 'right', scroll), b(2, 'amtc_done', scroll),
            b(2, 'percent', scroll), b(1, 'down', scroll), b(0, 'up', scroll), b(2, 'percent_done', scroll),
            b(0, 'outputs', scroll), b(1, 'later', scroll), b(0, 'earlier', scroll), b(2, 'outputs_done', scroll),
            b(3, 'results_done', scroll),
            b(1, 'quit', end), b(1, 'yes', end)]


def figures(tape):
    """the result packet (FEP code 100, demo_io.kl1 result_out), seven
    32-bit numbers, low half first: AllM, TruM, RbkM, KilM, MSec, Prfm
    and RCnt"""
    for e in tape['exchanges']:
        for raw in e['to_psi']:
            p = FB.show(bytes.fromhex(raw))
            if list(p[2:4]) == [620, 100]:
                b = p[4]
                h = [b[k] << 8 | b[k + 1] for k in range(0, len(b), 2)]
                return [h[k] | h[k + 1] << 16 for k in range(0, 14, 2)]
    return None


def outputs(tape):
    """{output gate: [(time, value)]} from the output packets (FEP code 10,
    demo_io.kl1 string_pack output_monitor: the length, the gate, then
    time low, time high, value of each change); only changes
    kept, a value 0, x or 1 as value_trans gives it (0, 1, 2)"""
    out = {}
    for e in tape['exchanges']:
        for raw in e['to_psi']:
            p = FB.show(bytes.fromhex(raw))
            if list(p[2:4]) == [620, 10]:
                b = p[4]
                h = [b[k] << 8 | b[k + 1] for k in range(0, len(b), 2)]
                seq = out.setdefault(h[1], [])
                for k in range(2, h[0], 3):
                    v = '0x1'[h[k + 2]]
                    if not seq or seq[-1][1] != v:
                        seq.append((h[k] | h[k + 1] << 16, v))
    return out


APP = Logisim()
if __name__ == '__main__':
    sys.exit(APP.main(sys.argv))
