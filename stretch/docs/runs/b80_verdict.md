# Suite b80: PARTIAL RECORD, the run is not finished

- Under test: `cloud/stretch-b80` at 84c7b1177d31b07eb7459fcf6e0d95c832bc00cd. `tests/suite_parallel.sh`, 3 parts, start 2026-12-28 11:34:38 UTC.
- 2026-12-28 15:52:54 UTC: 1332 sections finished, none failed, no out-of-memory kill. Still running:
  -  MCP runs GO,FORTRAN from the post-IPL image: job control, resume load, BSS prints p.17's map, leaves by EOJ; the GO phase loads the program, and after the operator readies the OUTPT reel MCP writes the listing and reaches the next job card; a second job card is read, announced and its TYPE card decoded 
  -  JA BM6A unique address: one whole pass (PASS) 
  -  JA BB6B worst pattern: one whole pass (PASS) 
- `b80_haltreports.txt` holds the finished sections only.
