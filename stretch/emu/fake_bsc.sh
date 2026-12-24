#!/bin/sh
# fake_bsc.sh -- stands where a runner expects bsc (with_emu.sh puts it
# there).  It compiles nothing: a "bench" is the emulator's input, which
# bench_tb.py wrote to MODULE.bsv, and the "simulator" is a script that runs
# the emulator on it.
#   bsc ... -u MODULE.bsv                 checks that the file is one of ours
#   bsc ... -e mkMODULE -o MODULE_sim     writes the simulator
# -D HOST_TAPE is honoured (host_tape.c's reels and disk).  Any other -D, a
# hand-written Bluespec testbench, and anything else: UNSUPPORTED, exit 3.
top= out= src= host=
no() { echo "UNSUPPORTED $1 (the emulator is not the Bluespec model)"; exit 3; }
while [ $# -gt 0 ]; do
  case "$1" in
    -D) [ "$2" = HOST_TAPE ] || no "a model built with -D $2"; host=1; shift ;;
    -e) top="${2#mk}"; shift ;;
    -o) out="$2"; shift ;;
    -u) src="$2"; shift ;;
    -g|-simdir|-bdir|-info-dir|-p|-vdir) shift ;;
    +RTS) while [ $# -gt 1 ] && [ "$1" != -RTS ]; do shift; done ;;
    -sim|-show-schedule|*.c|*.bsv) ;;
    *) no "bsc $1" ;;
  esac
  shift
done
[ -z "$src" ] || src="${src%.bsv}"
f="${src:-$top}.bsv"
[ -f "$f" ] || { echo "bsc (emulator): no $f" >&2; exit 1; }
case "$(head -c 12 "$f")" in
  "log
"*) ;;
  "unsupported "*) no "$(cut -c13- "$f")" ;;
  *) no "$f, a Bluespec testbench not made by gen_tb.py" ;;
esac
[ -n "$top" ] || exit 0
[ -n "$out" ] || { echo "bsc (emulator): -e without -o" >&2; exit 1; }
here="$(pwd)"
{ [ -z "$host" ] || echo host; cat "$f"; } > "$out.bench"
# A bench ends in $finish: its status is 0 whether its checks pass or not.
cat > "$out" <<SIM
#!/bin/sh
"\${STRETCH_EMU:-$STRETCH_EMU_BINARY}" "$here/$out.bench"
s=\$?
[ \$s -eq 1 ] && exit 0
exit \$s
SIM
chmod +x "$out"
