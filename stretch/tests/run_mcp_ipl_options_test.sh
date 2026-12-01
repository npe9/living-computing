#!/bin/sh
# run_mcp_ipl_options_test.sh -- MCP's IPL with the operator's options set
# on the 7152 (docs/console.md §1.9; tests/gen_mcp_boot_tb.py's
# McpIplOptionsTb branch for the settings and their sources).
#
# The P1 deck's machine, with the time and date keys, binary key 29 (I/O
# Status Report) and the numerical switches set before IPL, and the
# operator answering MCP's "MAKE YOUR IO STATUS REPORT IF ANY" by
# unlatching key 29 and pressing ENTER.  All operator actions are OURS.
#
# The report marks channel 34 unit 3 not available, a unit the P1 deck
# needs, so MCP stops with its own "IO ASSIGNMENTS CAN NOT BE MADE"
# (printed p.27 lines 12-13; gen_mcp_boot_tb.py has the reasoning).
# Passes when the bench's own checks pass, the operator's ENTER was taken
# at X IO A once, the console shows MCP's request and then the assignment
# error, and the date/time was accepted (no "DATE/TIME INVALID").
#
# INJECTION, OBSERVED 2026-11-30 (reverted by the exact inverse patch,
# sources checked byte for byte): ENTER gives no channel signal
# (StretchIO operatorConsoleKey) -> MCP spins at X IO A (half-word 1243)
# to the 40,000,000-step cap; FAIL step cap, mcp_opts_assign_error_at_xerr24,
# mcp_opts_second_read_keys, mcp_opts_kbd_disabled_after_read,
# mcp_opts_wait_light_off (5 TEST(S) FAILED), and console_types
# 'IO ASSIGNMENTS CAN NOT BE MADE'.
# A DATE MCP REJECTS (OURS, MCP_OPT_DATE=133063, month 13), OBSERVED
# 2026-11-30: MCP types "DATE/TIME INVALID RETRY VIA COMD, CLOCK" (printed
# p.24 line 32, X VT DER) and goes on to the status report; only
# FAIL mcp_opts_date_time_accepted fails.
set -e
TESTS_DIR="$(cd "$(dirname "$0")" && pwd)"
LOG="${TMPDIR:-/tmp}/mcp_iplopts.$$.log"
mkdir -p "$TESTS_DIR/../bsv/build-hosttape"
PROSA_IOD_DECK=P1 STRETCH_TAPE="$TESTS_DIR/../bsv/build-hosttape/mcp.iplopts.tape" \
  "$TESTS_DIR/run_mcp_assign_test.sh" StretchMcpIplOptionsTb > "$LOG" 2>&1 \
  || { cat "$LOG"; rm -f "$LOG"; exit 1; }
grep -v '^CONSOLE ' "$LOG" | grep -v '^CONSOLE_TYPED ' | tail -16
status=0
if grep -q "TEST(S) FAILED" "$LOG"; then status=1; fi
n=$(grep -c "^OPERATOR ACTION (OURS): console operator presses ENTER" "$LOG" || true)
if [ "$n" != 1 ]; then
  echo "FAIL mcp_opts_operator_enter: $n ENTER presses taken, expected 1"
  status=1
fi
TXT="${TMPDIR:-/tmp}/mcp_iplopts.$$.txt"
PYTHONPATH="$TESTS_DIR/../strap" python3 "$TESTS_DIR/check_console_text.py" "$LOG" \
  "MAKE YOUR IO STATUS REPORT IF ANY" "IO ASSIGNMENTS CAN NOT BE MADE" \
  "$@" > "$TXT" || status=$?
cat "$TXT"
if grep "^console:" "$TXT" | grep -q "DATE/TIME INVALID"; then
  echo "FAIL mcp_opts_date_time_accepted: MCP typed DATE/TIME INVALID"
  status=1
fi
rm -f "$LOG" "$TXT"
exit $status
