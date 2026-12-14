#!/bin/sh
# SIMPOS live on Linux, in a Docker container, with a JIS keyboard layout
# (OURS, 2026-12-14; owner: "does this work on linux? test in a container
# if necessary").
#
#   pim/tools/linux_container_test.sh [OUTDIR]     (about 1 min after the image)
#
# Builds a Debian image (gcc, libsdl2-dev, python3, Xvfb, xdotool,
# setxkbmap, Xlib/XTest headers), then in it, for each layout (jp, us):
# starts Xvfb, sets the layout with setxkbmap, builds tools/winview from
# the read-only mounted pim/ into /tmp, runs `tools/simpos.sh`
# (the debugger's listener, the default --keys host: winview --text) and
# presses PHYSICAL keys by X keycode through XTest (a small C helper
# below; never xdotool type, which would pick the key for the character):
#   38 (a), 34 (US [ / JIS @), 35 (US ] / JIS [), 48 (US ' / JIS :),
#   21 (US = / JIS ^), Shift+11 (US @ / JIS "), 132 (JIS yen key, AE13),
#   Shift+97 (JIS ro key, AB11: _), Ctrl+38 (C-a), 36 (Return)
# and checks the session's --record: the C (text) and K (key) events, and
# the codes the coordinator gets from them (simpos_live.Input), against
# each layout's expected list.  The viewer's last frame is written as
# OUTDIR/linux_LAYOUT.png.  Exit 0 when both layouts pass.
# Inside the container it is run as `linux_container_test.sh --inside LAYOUT`.
set -eu
if [ "${1:-}" != "--inside" ]; then
    PIM=$(cd "$(dirname "$0")/.." && pwd)
    OUT=${1:-$(mktemp -d "${TMPDIR:-/tmp}/simpos_linux.XXXXXX")}
    mkdir -p "$OUT"
    docker build -q -t pim-winview-linux - >/dev/null <<'EOF'
FROM debian:bookworm-slim
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    gcc libc6-dev pkg-config libsdl2-dev libx11-dev libxtst-dev python3 xvfb xdotool \
    x11-xkb-utils x11-xserver-utils x11-utils xauth locales \
 && sed -i 's/# en_US.UTF-8/en_US.UTF-8/' /etc/locale.gen && locale-gen && rm -rf /var/lib/apt/lists/*
ENV LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8
EOF
    rc=0
    for layout in jp us; do
        docker run --rm -v "$PIM":/pim:ro -v "$OUT":/out pim-winview-linux \
            sh /pim/tools/linux_container_test.sh --inside "$layout" || rc=1
    done
    echo "linux_container_test: $( [ $rc = 0 ] && echo PASS || echo FAIL ) (frames in $OUT)"
    exit $rc
fi

LAYOUT=$2
export PYTHONDONTWRITEBYTECODE=1 DISPLAY=:99
W=/tmp/w
mkdir -p $W
cat >$W/xkey.c <<'EOF'
/* xkey K... : press and release X keycode K; +K holds it, -K lets it go */
#include <X11/Xlib.h>
#include <X11/extensions/XTest.h>
#include <stdlib.h>
#include <unistd.h>
int main(int argc, char **argv)
{
    Display *d = XOpenDisplay(NULL);
    if (!d) return 1;
    for (int i = 1; i < argc; i++) {
        char *a = argv[i];
        int k = atoi(a + (*a == '+' || *a == '-'));
        if (*a != '-') XTestFakeKeyEvent(d, k, True, 0);
        if (*a != '+') { XFlush(d); usleep(60000); XTestFakeKeyEvent(d, k, False, 0); }
        XFlush(d);
        usleep(150000);
    }
    XCloseDisplay(d);
    return 0;
}
EOF
cc -O2 -o $W/xkey $W/xkey.c -lX11 -lXtst
# -noreset: Xvfb resets (and its keymap with it) when its last client
# leaves, so a layout set by setxkbmap would be lost at once
Xvfb :99 -noreset -screen 0 1400x1100x24 >$W/xvfb.log 2>&1 &
for _ in $(seq 50); do xdpyinfo >/dev/null 2>&1 && break; sleep 0.1; done
setxkbmap "$LAYOUT"
echo "== $LAYOUT: $(setxkbmap -query | grep layout)"
xmodmap -pke | grep -E '^keycode +(34|35|48|21|11|132|97) =' | sed 's/^/   /'
/pim/tools/winview/build.sh $W/winview | sed 's/^/   /'
echo '# none' >$W/none.events
# tools/simpos.sh, as a person starts it (the viewer prebuilt: $WINVIEW);
# the session closes itself 8 s after the last frame (winview --linger)
WINVIEW=$W/winview /pim/tools/simpos.sh --record $W/rec.events \
    --viewer-arg --events --viewer-arg $W/none.events --viewer-arg --linger --viewer-arg 8000 \
    --viewer-arg --dump --viewer-arg $W/last.pbm >$W/live.log 2>&1 &
LIVE=$!
wid=$(xdotool search --sync --name 'SIMPOS \(kl0 stand-ins\)' | head -1)
xdotool windowfocus --sync "$wid"
xdotool mousemove --window "$wid" 400 400
sleep 1
$W/xkey 38 34 35 48 21 +50 11 -50 132 +50 97 -50 +37 38 -37 36
wait $LIVE || { echo "   simpos_live failed:"; tail -20 $W/live.log; exit 1; }
grep -v '^winview: \(a client\|listening\|the frame\|the client\|[0-9]* frames\|[0-9]* events\)' $W/live.log \
    | sed 's/^/   log: /' || true
python3 -I - "$LAYOUT" $W/rec.events $W/last.pbm /out/linux_$LAYOUT.png <<'EOF'
import sys
sys.path[:0] = ['/pim/tools', '/pim/psi']
import simpos_live as L
import windev
import winfb
layout, rec, pbm, png = sys.argv[1:]
J = L.W.jis
evs = L.read_events(rec)
text = ''.join(chr(a[0]) for _t, typ, a in evs if typ == 'C')
keys = [tuple(a) for _t, typ, a in evs if typ == 'K' and a[1] not in (0xe0, 0xe1)]
inp = L.Input()
codes = []
for e in evs:
    if e[1] == 'Q':
        codes += [k[1] for k in inp.quiet(e[0]) if k[0] == 'key']
    elif e[1] in 'KCMB':
        inp.take(e)
codes += [k[1] for k in inp.quiet(10 ** 9) if k[0] == 'key']
# JIS (xkb jp): the yen key AE13 gives a backslash (X's jp keymap), ro _
want_text = {'jp': 'a@[:^"\\_', 'us': "a[]'=@"}[layout]
# us: AE13 and AB11 have no symbol: their K goes out and is dropped
want_keys = [(1, 4), (0, 4), (1, 0x28), (0, 0x28)]
if layout == 'us':
    want_keys = [(1, 0x89), (0, 0x89), (1, 0x87), (0, 0x87)] + want_keys
want_codes = [J(c) for c in want_text] + [1, 13]
print('   text events %r, keys %r' % (text, keys))
print('   coordinator codes %s' % ' '.join('%x' % c for c in codes))
ok = text == want_text and keys == want_keys and codes == want_codes
with open(pbm, 'rb') as f:
    raw = f.read()
peer = L.Peer()
L.replay(evs, peer)
same = raw == peer.pbm()
print('   viewer frame = the record replayed: %s' % same)
fr = winfb.Frame()
fr.rows = list(peer.rows)
with open(png, 'wb') as f:
    f.write(windev.png_bytes(fr))
print('== %s: %s' % (layout, 'PASS' if ok and same else 'FAIL (want text %r keys %r codes %r)'
                     % (want_text, want_keys, want_codes)))
sys.exit(0 if ok and same else 1)
EOF
