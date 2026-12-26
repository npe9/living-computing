#!/bin/sh
# check_tutorial.sh -- run what docs/tutorial.md tells a reader to run, and
# check what it says they will see.  From the emulator's emu folder.
# EMULATOR ONLY: not in tests/run_tests.sh.  The Bluespec example is not run.
T=$(cd "$(dirname "$0")" && pwd)
[ -x run_job.py ] || { echo "run this from the emulator's emu folder"; exit 2; }
W=$(mktemp -d "${TMPDIR:-/tmp}/tutorial.XXXXXX") || exit 2
trap 'rm -rf "$W"' EXIT
fail=0

# The readers' variants, made from the finished copies.
F=$T/hello_fortran.cards; A=$T/hello_asm.strap
sed 's/12H HELLO WORLD/11HHELLO WORLD/' "$F" > "$W/noblank.cards"
sed 's/PRINT 10/PRNT 10/' "$F" > "$W/prnt.cards"
awk '/PRINT 10/{print "      DO 20 I=1,5"; print "   20 PRINT 10,I"; next}
     {sub(/WORLD\)/,"WORLD,I3)"); print}' "$F" > "$W/five.cards"
grep -v ',        \*$' "$A" > "$W/short.strap"
sed 's/,LINE$/,LINNE/' "$A" > "$W/linne.strap"
awk '/^START/{print "START   LCI,$1,5"; print "AGAIN   B,$MCP"; next}
     {print} /^ *,1\.0$/{print "        CB,$1,AGAIN"}' "$A" > "$W/five.strap"

./run_job.py --boot > "$W/boot" 2>&1       # once, so that the jobs can share it
job() { n=$1; shift; ./run_job.py "$@" > "$W/$n" 2>&1; }
# The two long ones start first; everything here runs side by side.
./with_emu.sh check_strap2_7030_disk.py SELF > "$W/self" 2>&1 &
./check_fortran_jobs.py > "$W/reports" 2>&1 &
job f1 "$F" & job f2 "$W/noblank.cards" & job f3 "$W/prnt.cards" & job f4 "$W/five.cards" &
job a1 --job HELLO "$A" & job a2 --job SHORT "$W/short.strap" &
job a3 --job LINNE "$W/linne.strap" & job a4 --job FIVE "$W/five.strap" &
job shield "$T/shield.cards" & job crash --job CRASH "$T/crash.strap" & job day "$T/day.cards" &
job chitran --reel PUL=PUL04156 \
  --tape-text 04156=../decks/fortran/ad0646577_chitran.tape4156 jobs/chitran.cards &
./run_deck.py ../decks/fp_load_f200.strap FPLOAD PC=8621 > "$W/diag" 2>&1 &
python3 "$T/show.py" "$F" > "$W/s1" 2>&1 & python3 "$T/show.py" "$A" > "$W/s2" 2>&1 &
python3 "$T/show.py" "$W/linne.strap" > "$W/s3" 2>&1 & wait

see() {   # see LESSON OUTPUT COUNT PATTERN
  n=$(grep -c -e "$4" "$W/$2")
  if [ "$n" = "$3" ]; then echo "PASS $1"; else echo "FAIL $1: $n lines of '$4', want $3"; fail=1; fi
}
see "1 hello in FORTRAN" f1 1 '^PRINTER  -HELLO WORLD$'
see "1 the blank taken out" f2 1 '^PRINTER  HELLO WORLD$'
see "1 PRNT" f3 1 "card 1: not a statement of C22-6751: 'PRNT10'"
see "1 five times" f4 5 '^PRINTER  -HELLO WORLD  [1-5]$'
see "2 phase 3" s1 2 '^(STMT 4 0 (PRINT (SYS) (FMT 10) ()))'
see "2 listing" s1 1 '32- 000037.40    000002.10 00  *B, IOWS0TV'
see "2 storage map" f1 1 '\*MAIN\*  *000041  *000026.0  *000050'
see "3 hello in assembly" a1 1 '^PRINTER  -HELLO WORLD$'
see "3 no blank cards" a2 1 'JOB TERMINATED - ERROR IN OUTPUT CALLING SEQUENCE'
see "3 five times" a4 5 '^PRINTER  -HELLO WORLD$'
see "4 listing" s2 1 '4- 200001.00    200003.00 80  *,LINE'
see "4 LINNE flagged" s3 1 '^ *UNDEF$'
see "4 LINNE listed" s3 1 '^LINNE  200024.00'
see "4 LINE not used" s3 1 'DEFINED BUT NOT USED'
see "4 LINNE rejected" a3 1 'GO rejected, symbols in error: LINNE (undefined)'
see "4 dump is the listing" a2 1 '200000  000040.10 00    000103.40 80    200003.00 80    000001.00 80'
see "5 shield" shield 3 'THROUGH'
python3 "$T/check_shield.py" "$W/shield" || fail=1
see "6 crash" crash 1 'DS  INTERRUPT AT LOCATION 200000.4'
see "6 day: jobs" day 4 '^CONSOLE  [A-Z]*  *00:00:[0-9][0-9]$'
see "6 day: hello" day 1 '^PRINTER  -HELLO WORLD$'
see "6 day: rejected" day 1 'TYPE CARD ERROR'
see "6 CHITRAN" chitran 2 'CHI SQUARE TEST   1 WITH   150 OBSERVATIONS AND   20'
see "6 reports" reports 3 'ALL CHECKS PASSED'
see "6 diagnostic" diag 1 'ALL TESTS PASSED'
see "6 assembler assembles itself" self 1 'ALL CHECKS PASSED'
[ $fail = 0 ] && echo "THE TUTORIAL WORKS" || echo "SOMETHING CHANGED"
exit $fail
