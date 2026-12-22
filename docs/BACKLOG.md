# Backlog

Open work only. Items sort by priority, then by position: within a priority, the top is done first. IDs
(`SQ-n`) are never reused.

| Status | Meaning |
|---|---|
| ![open](badges/open.svg) | ready to do |
| ![decision](badges/decision.svg) | needs a decision from the user |
| ![blocked](badges/blocked.svg) | waits on another item (named in **Notes**) |
| ![waiting](badges/waiting.svg) | waits on a date or an outside event (named in **Notes**) |
| ![security](badges/security.svg) | security issue |
| ![deferred](badges/deferred.svg) | parked; kept for the record |

| Priority | Meaning |
|---|---|
| ![P0](badges/p0.svg) | the user asked for it: do it before anything else. **Only the user assigns P0** |
| ![P1](badges/p1.svg) | high: a security exposure, lost or leaked data, or something that breaks |
| ![P2](badges/p2.svg) | normal |
| ![P3](badges/p3.svg) | low: when convenient |

| Size | Agent time (active work, not waiting on the user) |
|---|---|
| ![XS](badges/size-xs.svg) | under 15 min: one edit, or only a check left |
| ![S](badges/size-s.svg) | 15–60 min: one area and its checks |
| ![M](badges/size-m.svg) | 1–3 h: several areas, or a measurement before the fix |
| ![L](badges/size-l.svg) | over 3 h, likely several sessions: design work or many parts |

A size is a fast first guess.

Rules:
- Every item is a box with the same five rows: Status, What, Why, Notes, Done when. The Status row has three badges:
  status, priority, size.
  - Keep each cell to one or two lines.
  - **Notes** holds only what an agent can't rediscover from the project: decisions, constraints, findings. Write "—" if there are none.
- Agents file at P1–P3; P0 is set only on the user's instruction.
- Keep the summary table in the same order as the items.
- File every gap or open question found during work before the task ends.
- Done: delete the item and its summary row, and put `SQ-n` in the commit message (`git log --grep SQ-n` is the history).

## Summary

| ID | Item | Status | Priority | Size |
|---|---|---|---|---|
| [SQ-220](#sq-220-write-down-why-the-repository-is-built-as-it-is-and-bring-every-doc-up-to-date) | Write down why the repository is built as it is, and bring every doc up to date | ![open](badges/open.svg) | ![P1](badges/p1.svg) | ![L](badges/size-l.svg) |
| [SQ-126](#sq-126-state-encryption) | State encryption | ![deferred](badges/deferred.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| [SQ-98](#sq-98-integrate-the-branches-into-main-keep-the-testbed-on-experiment-retire-the-old-branches-history-kept) | Integrate the branches into main, keep the testbed on experiment, retire the old branches (history kept) | ![deferred](badges/deferred.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |

Items that span repositories, or that the `backlog` tool filed, are `WS-n` in `~/ws/docs/BACKLOG.md`.

## Items

### SQ-220 Write down why the repository is built as it is, and bring every doc up to date

| Status | <div align="right"><img src="badges/open.svg" alt="open"> <img src="badges/p1.svg" alt="P1"> <img src="badges/size-l.svg" alt="L"></div> |
|---|---|
| **What** | The reasons for the design are spread over `docs/DECISIONS.md` (956 lines, mostly about layouts that are gone), the section Explanation of `README.md` and comments. After SQ-201 to SQ-218 no one has compared the docs with the code as a whole. |
| **Why** | The owner asked for one write-up of why each part is as it is, with a guide, and for docs that are complete, correct and lean. |
| **Links** | `working: acda16cb, 2026-12-22T22:26Z` |
| **Notes** | Owner, 2026-12-23: autonomous, with as many reasoning and verification subagents as needed, exact terminology and references, then commit and push. |
| **Done when** | `DESIGN.md` gives the reason, the rejected option and the reference for each design choice and is checked against the code by an agent that did not write it; every guide was followed by one that did not know it; `scripts/check` and `scripts/test` pass. |
| **Created** | 2026-12-23 |
| **Type** | docs |

#### Approach
1. One agent per area compares the docs with the code and collects the reasons with their evidence; one checks the official references online.
2. One writer, so that the text has one voice and one home per fact.
3. Verification by agents that have only the files: facts, guides, terminology.

### SQ-126 State encryption

| Status | <div align="right"><img src="badges/deferred.svg" alt="deferred"> <img src="badges/p2.svg" alt="P2"> <img src="badges/size-s.svg" alt="S"></div> |
|---|---|
| **What** | The backend state holds the secured settings and the GitHub integration secrets in plain text. OpenTofu's `encryption` block can encrypt state. Options: (a, recommended) encrypt state with the same key provider, keeping a documented recovery path for the key; (b) keep plaintext and rely on backend access control. |
| **Why** | Anyone with read access to the backend reads every secret. |
| **Notes** | Owner, 2026-12-23: no encryption for now. Sceptical review 2026-12-08 (#10): a lost key makes the state unreadable. Tried 2026-12-22: `show` and `apply` work with an encrypted plan file; whether Artifactory takes an encrypted state is not tried. |
| **Done when** | The owner picks; with (a) a test plans against an encrypted local state. |

### SQ-98 Integrate the branches into main, keep the testbed on experiment, retire the old branches (history kept)

| Status | <div align="right"><img src="badges/deferred.svg" alt="deferred"> <img src="badges/p2.svg" alt="P2"> <img src="badges/size-m.svg" alt="M"></div> |
|---|---|
| **What** | One commit S on a branch off `brief-layout` (the layout of WS-177, which descends from `refactor`) removes the testbed layer: `bootstrap/testbed.sh`, the AGENTS.md testbed paragraph, the README section "Bootstrap against the testbed", and the testbed references in DECISIONS, BACKLOG and tests. Then `main` merges it with `--no-ff`; `experiment` fast-forwards to `main` and reverts S. Old branches get `archive/<branch>` tags before they are deleted. |
| **Why** | The history is one line (`main` ⊂ `experiment` ⊂ `linear` ⊂ `platform-tfvars` ⊂ `stack-inputs` ⊂ `hcl-data` ⊂ `refactor`), with no conflicts. The only obstacle is that `experiment`'s testbed layer would reach `main`'s tree. This keeps the per-item history (`git log --grep SQ-n`), needs no force-push, and keeps later main → experiment merges clean. |
| **Notes** | Owner, 2026-12-22: the layout is reviewed and approved; `brief-layout` stays a standalone branch for now. Prepare commit S, merge nothing. It is the branch `brief-layout-main` = `brief-layout` + S, with this item removed there and both checks passing. It lacks the commits made on `brief-layout` after 7ea8e98: merge `brief-layout` into it first. Left, each on the owner's direction: the merge into `main`, the removal of the worktree `../iac-live` (all testbed data, uncommitted, and the applied state), the fast-forward and revert on `experiment`, the archive tags and the branch deletes. Proposed by a branch analysis on 2026-12-08. Rejected options: cherry-picking the general commits (the mixed commits 405cbbe, 6e4b12e, c30e104 and SQ-94's c5d12f9 need splitting, and the branches diverge) and a squash merge (loses the SQ-n history). It needs the AGENTS.md rule "Never merge `experiment` into `main`" reworded to "main's tree never refers to the testbed; general work merges main → experiment" (the owner decides). Tag first: `archive/read-only-bootstrap` (an unrelated root, remote only), `archive/testbed-setup`, and `archive/sq21-live-wip` = 161637a (held by the local branch `sq21-live-wip` since SQ-188 removed the `../sq21-live` worktree). Every push and every branch, tag or worktree delete needs the owner's permission. Optional before the merge: move the testbed guide on experiment into its own file so the revert never conflicts. |
| **Done when** | `git grep -nE '9110\|testbed\|seed/out' -- ':!uv.lock'` on `main` prints nothing; `experiment` = `main` + one testbed commit; the old branches are deleted with archive tags pushed; both checks pass on `main` and `experiment`. |
