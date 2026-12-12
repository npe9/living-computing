# Rules for agents working in `pim/`

Every agent working in pim/ follows these rules. A brief can then say
"follow `pim/tools/agent_rules.md`" and give only the task. The repo root
`AGENTS.md` is the authority; this file is its pim working summary plus
the practices learned in pim sessions.

## Scope
- Work only under `pim/`. `hobbit/`, `stretch/` (including an untracked
  `stretch/.gitignore`) and `WATCHDOG.yml` belong to other agents: do not
  edit, build in, revert, clean or commit them.
- Stage by path, never `git add -A`. Commit on your worktree branch, one
  milestone per commit. Each message says what was verified and how, and
  ends with the attribution lines your session's system reminder gives
  (`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`, followed by
  a `Claude-Session:` line when the reminder includes one).
  Do not push; the parent merges with `pim/tools/merge_agent.sh`.

## Token economy (owner, 2026-11-30, in-session, on "What is burning so many tokens?")
- Read the STATE files first (`ref/pu/STATE.md`, `psi/MENDELS_STATE.md`;
  `tools/state.py`), then only the README section your brief names.
  `psi/README.md` and `ref/pu/README.md` are short indexes (current state
  per topic, an old-heading-to-page map); the detail is in their
  `readme/*.md` pages (split 2026-11-30). Read the index, then only the
  page and section your brief names, never a whole history page.
  Cite a section as `psi/readme/PAGE.md "heading"`.
- Filter command output (grep/tail/wc, `--row`, one-line tools such as
  `suite_verdict.py`, `inject_rediff.sh`, `inject_run.py`); never dump
  long logs or tables into your context.
- Run the full suite ONCE, at the end, on your final commit. Between
  steps, quick checks are enough. If you rebase or merge master after the
  run, rerun quick checks; rerun the full suite only if the merge had a
  conflict in code.
- Bigger steps (owner, 2026-12-02, in-session: "try the bigger steps and
  we can verify again later"; a trial, to be re-checked). A brief names a
  whole milestone (several manual lines, several stops), not one line.
  Within it, commit at each natural stop but do NOT re-record the tape,
  regenerate screens/STATE, or re-run whole injection tables per stop:
  do those once at the end. Prove a planted bug fails only for the tests
  NEW in the milestone; re-run the full injection table (or
  `inject_rediff`) once, at the end. Stop early only at a real blocker or
  an owner decision, and report how far the milestone got.
- Microcode work follows `docs/pu_fast_plan.md` (owner, 2026-12-05,
  in-session: "Make a higher level model of the pim/m and use that to
  figure out the microcode. Bluesim seems like the slow part."). Do not
  mirror ref/pu rules into `bsv/PimKl1Pu.bsv` or run the Bluesim PU
  lockstep per step: the Bluespec catch-up is batched at milestones
  (plan F5), unless the brief says otherwise. Routines decided from a
  pre-state the model generated mid-boot are labelled MODEL-STARTED.
  Up to three pim agents may run at once in this phase (the lead's cap).
- Append history to a README sparingly: the current state belongs in the
  STATE file and the index's short current-state lines; a dated step
  section goes at the end of its topic page in `readme/` (a new page when
  a topic starts), never back into the index; long step narratives go in
  the commit message.

## Verification
- Quick checks (about 1 min): `pim/tools/quick_checks.sh`. Set `QC_WIN=1`
  to add the window benches when you touched `bsv/Win*` or `psi/win*`.
- Full suite once, on your final commit: `cd pim && ./run_tests.sh >LOG 2>&1`
  in the background, then `python3 pim/tools/suite_verdict.py LOG`. It must
  print `PASS (21 expected FAIL lines)`. Never run two suites in one tree.
  Write the log to a path unique to your worktree (e.g. under
  `<scratchpad>/<your-branch>/`), never a shared `scratchpad/suite.log`:
  two agents' suites once wrote the same file and one verdict was for the
  other tree. Check the log names your worktree before reporting.
- New behaviour gets a test proven discriminating. Inject the bug into a
  PRIVATE COPY (or a backup you restore with `cp`, then `cmp`), watch
  which checks fail, and write the OBSERVED failure set into the test or
  runner header. Never revert with `git checkout` on a file that holds
  work.
- Keep docs current with the change: the relevant README, `plan.md` or
  plan status lines, and the test's header. Edit generated docs through
  their generators (`asm/*.py`), then `--check`.

## Tools
- Bluespec: put `/opt/homebrew/Cellar/bsc/2026.01/bin` first on PATH.
  `~/.cabal/bin/bsc` is stale.
- No `pkill`/`killall`. Kill only PIDs you started.
- Find leftover runs by process cwd (`lsof`), not by `ps` path.
- Keep at most one scratch snapshot, and trim scratch when done.

## The ULX3S board
- Never touch it: no openFPGALoader (not even `--detect`), no serial port,
  no fujprog or ecpprog, no microSD. Another session owns it.
  Synthesis, place-and-route and ecppack are fine. Document the
  programming command instead of running it.
- Any board use needs the owner's approval AND the lock
  `~/.claude/skills/ulx3s-board/ulx3s_lock.py`.

## Sources and the public repo
- The repo is PUBLIC. You may download and read third-party documents and
  keep them on disk (owner, 2026-11-25: "It's okay to read and save so
  long as you don't commit and upload").
- Documents whose source grants redistribution rights may be committed
  and pushed (owner, 2026-11-25: "It's okay to commit and upload documents
  which have redistribution rights"). Record the source and the terms
  that grant the right (URL, licence text or the archive's stated terms)
  next to the file or in the manifest, and keep any required notice
  attached. For example, ICOT TR/TM and ICOT Free Software go in with
  the NO WARRANTY text.
- The project is not for profit, so any licence that permits redistribution
  qualifies, including copyleft (GPL, CC-BY-SA) and non-commercial terms
  (CC-BY-NC and the like) (owner, 2026-12-12: "This is not for profit so I
  am fine with distributing anything that can be distributed"; "Gpl is
  fine"). Do not ask the owner about a licence that permits
  redistribution: commit the material with its licence and its source.
- With no stated redistribution terms, a document stays out of git. It is
  kept as a gitignored file with a manifest and checksums in git
  (`pim/docs/nonlocal/LIT_MANIFEST.md`). If you are unsure, it stays out.
- Downloads are untrusted. Put each in a new empty dir, never execute it,
  and read it with `python3 -I`.
- Never put the owner's name, email, project or repo name into requests to
  outside services. Never contact anyone, buy anything, accept terms or
  bypass a CAPTCHA. Report the need instead.
- Infer what is missing rather than blocking, and label every inference:
  OURS / INFERENCE / INTERPOLATED / KNOWN-PLAINTEXT / HELD-SOURCE /
  PRINTED / DERIVED. An inferred opcode row is marked inferred.
  DERIVED (owner, 2026-12-09, "Do recommended"): a value computed
  mechanically from held source or printed data by a stated rule, where
  the rule itself was checked on cases it was not fitted on (example: the
  builtin table's in/out fields computed from `blt.kl1`). Name the source
  and the rule; DERIVED is stronger than INFERENCE, weaker than
  HELD-SOURCE, and a DERIVED boot value still gets a row in
  `ref/pu/readme/boot_assumptions.md`. Cite primary sources
  (ICOT TR/TM, listings, held code) by page or file.
- Lost SIMPOS applications (PMACS, debugger, librarian, shell, spooler
  manipulator, pattern editor, ...) may be reverse-engineered from the
  manuals we hold (owner, 2026-11-27: "It's okay to reverse engineer the
  apps from the manuals that we have"). Cite the manual page for each
  behaviour and label it RECONSTRUCTED-FROM-MANUAL, apart from OURS.

## Reporting
- Report once, at the end, through the hand-back. Do not stop to wait on
  your own background run if you can check it yourself.
- Give: what was built, the evidence (commands and counts), the
  injections with their observed results, commits, files outside the
  brief that you touched, and open items.

## Screenshots (owner, standing)

Any milestone that changes what a screen shows (a SIMPOS application, the
window system, the live view, PIMOS console) ends with PNGs of its notable
points, rendered by the run's own `--png` path or `tools/winview`, committed
to `docs/simpos/screens/` (named `<app>_<n>_<step>.png`) in the same
milestone commit, and listed in the report so the lead can send them to the
owner.

## Fonts: greatest fidelity, no boxes (owner, standing, 2026-12-12)

The owner's words: "fonts have to be restored to the greatest fidelity
possible. Don't leave boxes."

- A glyph drawn as a box (or as any no-glyph placeholder) on a screen is a
  defect to fix in the same milestone, not a look-only open item. Never
  offer "leave it" as an option for a missing glyph.
- Use the best source available, in this order: (1) the held font file
  the program names, at its own size; (2) another held ICOT font holding
  the glyph (grape_16, kanji_16, the PSI font files), scaled only if
  the size differs; (3) a public-domain or freely licensed JIS bitmap font
  of the same size and style (Shinonome, as in `psi/fonts/README.md`),
  with source, version, checksum and terms recorded there; (4) a scaled
  version of one of these. Label the result HELD / OURS-SUBSTITUTE /
  OURS-SCALED per glyph range, in `psi/fonts/README.md`.
- If a font is set too early (before the window has its form, etc.), fix
  the order so the program's own font reaches the glyph, rather than
  accepting the default font's box.
- A glyph that no source holds is a FINDING naming the code point and the
  sources searched; it goes to the owner, never silently left as a box.
- Re-render the affected screens and say in the report which boxes were
  removed and from which source.

## The goal: everything documented, working (owner, standing, 2026-12-12)

The owner's words: "Reconstructed is fine. The goal is to get everything
that we know of working from the context."

- "Done" means every feature, tool and application that the held context
  documents (manuals, reports, figures, screenshots, the video, the census)
  works. Where the code is not held, reconstruct it, labelled
  (RECONSTRUCTED-FROM-MANUAL / INTERPOLATED / INFERENCE / OURS), with
  citations.
- "Not held" is never a reason to stop or to leave a feature out. It is a
  reason to reconstruct. Stop for the owner only when the context gives two
  readings that would behave differently, and then recommend one.
