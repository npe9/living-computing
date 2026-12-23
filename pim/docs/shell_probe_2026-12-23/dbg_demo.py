# Runs ref/native/demo.py's main with stop_of wrapped to print, per typed
# line, the messages sent between PEs, goals suspended per PE and stop.
import sys, os
P = '<repo>/pim/ref/native'
sys.path.insert(0, P)
sys.argv[0] = os.path.join(P, 'demo.py')
import demo
orig = demo.stop_of
def stop_of(r):
    sys.stderr.write('    {dbg sent %r nsusp %r red/PE %r}\n' % (r.get('d_sent'), r.get('nsusp'), r.get('d_reductions')))
    return orig(r)
demo.stop_of = stop_of
sys.exit(demo.main(sys.argv))
