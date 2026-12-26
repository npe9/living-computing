#!/bin/sh
# sweep.sh -- every run_program.sh section of tests/run_tests.sh on the
# functional emulator.  See sweep.py.
cd "$(dirname "$0")" && exec nice -n 15 python3 sweep.py "$@"
