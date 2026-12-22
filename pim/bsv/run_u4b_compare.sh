#!/bin/sh
# U4b stage 1 (ref/pu/readme/u4b.md): the PIM/m core with the held WCS
# in place of mkPimmExec's hand-written arms for the stage-1 kinds
# (put_value, put_integer, put_atom, put_nil; ref/pu/u4b.py STAGE1),
# against the core as it is, on every bench of run_pimm_lockstep.sh.
#   1. ref/pu/u4b.py hex: the WCS, the TGT and the stage-1 decode entries
#      from the held archive into the run directory's build/pu/
#      (gitignored; nothing of the held image is committed);
#   2. two builds of mkPimmDriverTb: off (the default, no define) and on
#      (-D PIMM_U4B: PimmStages.bsv sends the stage-1 kinds to
#      PimmUBox.bsv, the Bluespec PU running the held routine), each in
#      its own bdir (bsc -u does not see a define change);
#   3. per bench: the script, both simulators, their stdout compared byte
#      for byte (cmp), the on run's trace checked against the reference
#      model by the bench's own lockstep_*.py, and the on run's stderr
#      counted (one "U4B start words" line per instruction the PU ran);
#      ref/pu/u4b.py compare checks the counts against PINNED.
# Objects and outputs go to build_u4b/ (gitignored).
# Observed 2026-12-09 (fa32f623, all 68 benches, 43 min with both
# builds): PASS, 55 benches run a stage-1 kind on the PU, 4,629,282
# instructions (put_value 2,724,506, put_integer 1,787,747, put_atom
# 116,612, put_nil 417), one held word each; every stdout identical.
# run_tests.sh runs the subset ground merge ptab pool conv (all four
# kinds), on run_pimm_lockstep.sh's default simulator (U4B_OFF_SIM).
# Injections into a private copy (U4B_SRC), that subset, OBSERVED:
#   form_y_is_x  (PimmStages: the box gets A[x] for A[y]) caught by conv,
#                ground (stdout differs, lockstep fails; asf too, run on
#                conv get4 ccode asf repl ground)
#   c16_zext     (PimmUBox: put_integer's c16 zero-extended) caught by
#                ptab only (the subset's one negative constant)
#   a24_tag0     (PimmUBox: put_atom's MDR1 tag 0, not EMO2) caught by
#                merge, ptab, pool
#   define_off   (PimmStages: the decode arm's ifdef renamed) caught by
#                every bench (PU counts against PINNED) and the
#                "no instruction ran on the PU" line
#   refuse_all   (PimmUBox: the decode entry's valid test inverted, every
#                stage-1 instruction refused, why 9; ground merge) both
#                fail: "U4B REFUSED" on stderr, "E error" in the trace
# With arguments: only those benches (a fault injection's quick run).
# U4B_SRC=dir: build from a private copy of bsv/ (fault injections);
# U4B_BUILD=dir: objects and outputs there; U4B_OFF_SIM=file: use that
# default-build simulator instead of building one (an injection touches
# only the on build).
set -eu
cd "$(dirname "$0")"

BSC=${BSC_BIN:-}
if [ -z "$BSC" ]; then
  BSC=$(ls -d /opt/homebrew/Cellar/bsc/*/bin/bsc 2>/dev/null | sort | tail -1)
fi
if [ -z "$BSC" ] || [ ! -x "$BSC" ]; then
  echo "bsc not found; set BSC_BIN to the 2026.01 bsc binary" >&2
  exit 1
fi
BLUESPECDIR=$(cd "$(dirname "$BSC")/../libexec/lib" && pwd)
export BLUESPECDIR
PATH=$(dirname "$BSC"):$PATH
export PATH

B=${U4B_BUILD:-build_u4b}
R=$B/run
SRC=${U4B_SRC:-.}
python3 ../asm/gen_pimm_bsv.py generated
mkdir -p $R/generated $B/out
python3 ../ref/pu/u4b.py hex $R/build/pu > $B/hex.log
for f in generated/*; do
  case $f in */pimm_script.hex|*.bsv) ;; *) ln -sf "$(pwd)/$f" $R/generated/ ;; esac
done

mkdir -p $B/off
if [ -n "${U4B_OFF_SIM:-}" ]; then
  ln -sf "$U4B_OFF_SIM" $B/off/sim
  [ -f "$U4B_OFF_SIM.so" ] && ln -sf "$U4B_OFF_SIM.so" $B/off/sim.so
  VARIANTS=on
else
  VARIANTS="off on"
fi
for v in $VARIANTS; do
  mkdir -p $B/$v
  D=
  [ $v = on ] && D="-D PIMM_U4B"
  "$BSC" +RTS -K2G -RTS -sim $D -p "$SRC":generated:vendor/flute:+ -bdir $B/$v -simdir $B/$v -info-dir $B/$v \
    -g mkPimmDriverTb -u "$SRC/PimmDriverTb.bsv" > $B/$v/compile.log 2>&1 \
    || { cat $B/$v/compile.log; exit 1; }
  "$BSC" -sim -bdir $B/$v -simdir $B/$v -e mkPimmDriverTb \
    -o $B/$v/sim >> $B/$v/compile.log 2>&1 \
    || { cat $B/$v/compile.log; exit 1; }
done

TESTS=${*:-jtoa conv get4 ccode asf repl ground rpos dec0 rss dect deca gca modc lmod ext ptab pack newm melem mklist file file3 pool merge load mrb atab cons run link unif s32 s1 ipll p2c apply hash where shoen shoen2 shoen3 alt body elw reuse prio atom xmod gmul rdvc pvec pstruct tproc timer sord float wint bignum login svex scsi scsi@1 scsi@2 scsi@3 scsi@4 scsi@5 scsi@6}
for t in $TESTS; do
  part=
  name=$t
  case $t in *@*) part="--part ${t#*@}"; name=${t%@*};; esac
  python3 ../ref/pimm/lockstep_$name.py $part --script $R/generated/pimm_script.hex
  (cd $R && ../off/sim) > $B/out/$t.off 2> $B/out/$t.off.err
  (cd $R && ../on/sim) > $B/out/$t.on 2> $B/out/$t.err
  if python3 ../ref/pimm/lockstep_$name.py $part < $B/out/$t.on > $B/out/$t.check 2>&1; then
    echo ok > $B/out/$t.status
  else
    echo bad > $B/out/$t.status
  fi
done
python3 ../ref/pu/u4b.py compare $B/out $TESTS
