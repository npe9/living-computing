# The SIMPOS file classes of TR-524 App. A (recreation plan S9 / C4, 2026-12-10)

**Source.** K. Yoshida, "The SIMPOS Distributed File System -- Its Design
and Implementation", ICOT TR-524 (1989). Appendix A (PDF pp37-38) prints
nine class definitions; they are transcribed in
`docs/simpos/printed/listings/tr0524_p37.esp` and `tr0524_p38.esp`.
The second source is `morphana/_simpos/bfiles.esp`, held in
`ifs/natural-lang/cesp/morphana.tar.Z` (1992). It is a CESP port of the
binary-file family over UNIX (`finds.md` §5a.3). Here it is labelled
HELD-SOURCE (CESP port), and it is used only where App. A elides a method
a held caller sends. Where the port and TR-524 differ, TR-524 is followed.

**The plan's class list.** The S9 "What" line also names `file`,
`as_file`, `directory_file` and `index`. Those come from TM-065, TR-059
and TR-056, not from App. A. App. A's nine are the ones below. `as_file`
is NAMED only in App. A.

## The classes, PRINTED vs the rest

Label words as `tools/standin_audit.py` counts them. INTERPOLATED (body
INFERENCE) means a selector from a printed or held call, with a body
inferred; INTERPOLATED (body OURS) means local-only glue.

| class | PRINTED | other labels |
|---|---|---|
| `binary_file` | 6 natures in order; external read/4, add/4, accessor/2, submit_add/5, wait/4 (accessor/2 passes Lfile where the print has an unbound `File`, INFERENCE) | write/4, class make/3: INTERPOLATED (body INFERENCE); OURS slots for the on-disk side (name, version, size, full_name, contents, directory, opened); the earlier INTERPOLATED methods kept (is_directory, not_directory, size, full_name, full_pathname, is_fdd, open/1). Class open/4 and open/3 are not stood in: they are not printed, and no route reaches them |
| `local_binary_file` | l_call read/add/submit_add/wait; do_add/3, do_read/3 | l_call write, do_write/3: INTERPOLATED (body INFERENCE) |
| `logical_file` | 8 natures; class open/5 | instance open/3 (the held FEP's `:open(File, shared, suppress)`): INTERPOLATED (body INFERENCE) |
| `local_logical_file` | class l_call open (lost `{` restored, INFERENCE); instance l_call open; do_open/2 | set_full_pathname/2, mode_type/3: INTERPOLATED (body INFERENCE) |
| `logical_object` | 5 natures (body printed "...") | g_call/3,4, send_receive/5, submit/6, wait/3, interface/3: INTERPOLATED (body OURS), local only, no file-manager process |
| `binary_file_accessor` | nature file_accessor; read_data/2-3, read/2, add_data/2-3, add/1-2, submit_add/2-3, wait/2 (read_data/2 passes String where the print has an unbound `Buffer`, INFERENCE) | HELD (`HELD-SOURCE: bfiles.esp:N`, CESP port): file/2, buffer/2, file_marker/2, request_data_size/2, write_data/2, write_next/1, reset/1. INTERPOLATED: write/1-2 (body INFERENCE); go_to_end/1 (the port's end/2 read as size/2) |
| `file_accessor` | class create/3; attributes file, file_marker, buffer; put_data/2, get_data/2 | set_accessor/2: INTERPOLATED (body from the port's create/3) |
| `remote_binary_file` | set/get_parameters, set/get_returns (read), set/get_buffer_marker | none; never sent (no remote files) |
| `buffer` | nature as_remote_object; slot data_size; get/set_attributes (4 clauses) | HELD (CESP port): create/2, get_data/2, request_data_size/2, data_size/2. INTERPOLATED: put_data/2 (the port's, with the size rule changed); get/set_io_buffer, copy_data_buffer (body INFERENCE). OURS slots: data, element_size, byte_size |

There are two more stand-ins:
- `binary_file_marker` is HELD-SOURCE (CESP port). Its name comes from
  held callers: cil ds_bep.esp:2167 and gog-esp MONDAIZU.ESP:22.
- `physical_binary_file` is OURS. It is the object `:interface/3` gives.
  TR-524 names no physical class.

The NAMED-only natures have no stand-in, and espc compiles an unknown
nature to nothing. They are:
- p_binary_file, with_retrieval, p_logical_file;
- as_agent_of_physical_file, as_file, with_file_capability;
- the five natures of logical_object;
- as_remote_object.

## The chain, and where OURS starts

An external method follows this path:
- `:g_call` (OURS: local only);
- the printed `l_call`;
- `:send_receive` / `:submit` (OURS: run at once, so asynchronous adds
  land in submission order);
- the printed `do_*`;
- `:interface` (OURS);
- `physical_binary_file` open/4, read/4, add/4, write/4.

These last four are models in `simpos_files.py`, the on-disk side
(recreation plan §4.4). They keep a file in the binary_file slots that
`simpos_fs.py` mounts and that kl0's `new_version/3` writes. The directory
entry, the logical file and the file's internal accessor are one instance
(OURS).

Before this step, binary_file's accessor/2, open/3, request_data_size/2,
write_data/2 and write_next/1 were Python models. They are now the ESP
methods above:
- the held `pimfep##pimos_file` write path runs through the printed classes;
- FepStore passes;
- `test_fep_write_chain` checks the same path.

## FINDING: remote_or_local/6's fifth argument (for kl0.py's owner)

TR-524's logical_file open/5 reads
`:remote_or_local(#pathname, Pathname, Node, _, FullPathname, _)`.
kl0.py's model binds only the fourth argument, the local part (held
callers cil ds_fep.esp:909 and simpos_user_device @d6). kl0.py is not
edited here. Instead, `simpos_files.py` wraps that model: for a local
pathname it first binds the fifth argument to the pathname itself
(INFERENCE). The recommendation is to fold this into
`kl0.pathname_remote_or_local`.

## Tests

`test_simpos_fs_classes.py`:
- **Names and methods.** The nine names, natures and printed methods are
  compared against the listing pages and the TR-524 rows of
  `classes.tsv`: 33 printed methods, one deviation (the lost brace).
- **TR-524's own examples** (PDF p12-p14) are run on kl0 over the mounted
  tree. The file ends "To be, or not to be.That is the question! ".
- **Other checks:**
  - read_data;
  - the FEP write chain;
  - p18's remote example refuses.

The injections are in `tools/injections/simpos_fs_classes.json`; the
test's header has the observed results.

The held FEP's write path now runs through these classes. The MENDELS tape
was re-recorded live from PROMPT.pkl on 2026-12-10
(`tools/mendels_retape.py`): 251 exchanges, identical to
`psi/mendels_tapes/doc.json` byte for byte.
