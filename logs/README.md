# Session logs — machine-local, never committed

One directory per experiment: `logs/001/`, `logs/002/`, … each holding the raw
`~/.claude/projects/<slug>/<session-id>.jsonl` for that experiment's runs, copied verbatim.

`.gitignore` excludes everything here except this file. Create the per-experiment directory yourself;
empty directories are not tracked, so a fresh clone has only this README.

## Why they stay local

A session transcript is a complete record of everything the agent saw, which for runs against a real
codebase includes production identifiers. The 002 log contains **1,848 unique ThingsBoard entity UUIDs**
and the contents of production query results the operator pasted in. No credentials, keys, or real user
emails were found in it — but "no credentials this time" is a property of one run, not of session logs in
general, and the check does not scale to every future run. So the rule is categorical rather than
case-by-case: **logs are never committed, and nothing that must be reviewable is left only inside one.**

001's log *was* committed before this rule existed, and the repository was public for a time with that
log in its history. On 2026-12-30 its history was rewritten to remove the log from every commit, and the
repository was recreated from the rewritten history, because GitHub's read-only pull-request refs still
held the old commits. So every commit id changed: an id recorded before that date no longer resolves, and
pull requests #1–#3 of the earlier repository exist only as merge commits here.

## What this means for a write-up

`results.md` cites log entries by index — `[2317]`, `[1150]`. Those indices are unresolvable to anyone
without the log, which is the accepted cost. So **anything load-bearing gets extracted into a committed
file next to the results**, quoted, with its entry index for provenance. The pattern to follow is
`experiments/002/system-prompt-as-loaded.md`.

## Two traps, both hit while writing up 002

**Archive only after the session has ended.** The 002 log was archived twice while its session was still
running — at 2,307 entries, then 2,326 — and finished at 2,334. Both times the omitted tail held the run's
most important entries, and both times the copy looked complete.

**Re-derive every count after re-copying.** The same figures were computed three times and moved every
time: assistant messages 611 → 615 → 617, human messages 53 → 53 → 54. A count is only valid at the width
of the artifact it came from. Verify prefix-exactness against the live file, re-copy, *then* count.
