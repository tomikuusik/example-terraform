# Backlog

Open work only. IDs (`SQ-n`) are never reused. Legend and rules: the `backlog-format` skill.

## Summary

| ID | Item | Status | Priority | Size |
|---|---|---|---|---|
| [SQ-220](#sq-220-write-down-why-the-repository-is-built-as-it-is-and-bring-every-doc-up-to-date) | Write down why the repository is built as it is, and bring every doc up to date | ![open](badges/open.svg) | ![P1](badges/p1.svg) | ![L](badges/size-l.svg) |
| [SQ-126](#sq-126-state-encryption) | State encryption | ![deferred](badges/deferred.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| [SQ-98](#sq-98-integrate-the-branches-into-main-keep-the-testbed-on-experiment-retire-the-old-branches-history-kept) | Integrate the branches into main, keep the testbed on experiment, retire the old branches (history kept) | ![deferred](badges/deferred.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |
| [SQ-221](#sq-221-a-group-name-of-two-characters-in-one-project-file-stops-every-plan) | A group name of two characters in one project file stops every plan | ![decision](badges/decision.svg) | ![P2](badges/p2.svg) | ![XS](badges/size-xs.svg) |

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
| **What** | The state in the backend holds the secured settings and the GitHub secrets in plain text. The `encryption` block of OpenTofu can encrypt it: with a key provider, and a documented way to recover the key. The alternative is what is there today: plain text, and access control of the backend. |
| **Why** | Anyone with read access to the backend reads every secret. |
| **Notes** | Owner, 2026-12-23: no encryption for now. Sceptical review 2026-12-08 (#10): a lost key makes the state unreadable. Tried 2026-12-22: `show` and `apply` work with an encrypted plan file; whether Artifactory takes an encrypted state is not tried. |
| **Done when** | The owner picks. With encryption: a test plans against an encrypted local state, and `README.md` says how to recover the key. |

#### Log
- 2026-12-23 agent: edited what
- 2026-12-23 agent: edited done-when

### SQ-98 Integrate the branches into main, keep the testbed on experiment, retire the old branches (history kept)

| Status | <div align="right"><img src="badges/deferred.svg" alt="deferred"> <img src="badges/p2.svg" alt="P2"> <img src="badges/size-m.svg" alt="M"></div> |
|---|---|
| **What** | One commit S on a branch off `brief-layout` (the layout of WS-177, which descends from `refactor`) removes the testbed layer: `bootstrap/testbed.sh`, the AGENTS.md testbed paragraph, what `bootstrap/README.md` and `DESIGN.md` say about the testbed, and the references in DECISIONS, BACKLOG and tests. Then `main` merges it with `--no-ff`; `experiment` fast-forwards to `main` and reverts S. Old branches get `archive/<branch>` tags before they are deleted. |
| **Why** | The history is one line (`main` ⊂ `experiment` ⊂ `linear` ⊂ `platform-tfvars` ⊂ `stack-inputs` ⊂ `refactor`; `hcl-data` has one commit more, 368f167, SQ-179), with no conflicts. The only obstacle is that `experiment`'s testbed layer would reach `main`'s tree. This keeps the per-item history (`git log --grep SQ-n`), needs no force-push, and keeps later main → experiment merges clean. |
| **Notes** | Owner, 2026-12-22: the layout is reviewed and approved; `brief-layout` stays a standalone branch for now. Prepare commit S, merge nothing. It is the branch `brief-layout-main` = `brief-layout` + S, with this item removed there and both checks passing. It lacks the commits made on `brief-layout` after 7ea8e98: merge `brief-layout` into it first. Left, each on the owner's direction: the merge into `main`, the removal of the worktree `../iac-live` (branch `onboarding-example`, with the state of an apply on the testbed), the fast-forward and revert on `experiment`, the archive tags and the branch deletes. Proposed by a branch analysis on 2026-12-08. Rejected options: cherry-picking the general commits (the mixed commits 405cbbe, 6e4b12e, c30e104 and SQ-94's c5d12f9 need splitting, and the branches diverge) and a squash merge (loses the SQ-n history). It needs the AGENTS.md rule "Never merge `experiment` into `main`" reworded to "main's tree never refers to the testbed; general work merges main → experiment" (the owner decides). Tag first: `archive/read-only-bootstrap` (an unrelated root, remote only), `archive/testbed-setup`, and `archive/sq21-live-wip` = 161637a (held by the local branch `sq21-live-wip` since SQ-188 removed the `../sq21-live` worktree). Every push and every branch, tag or worktree delete needs the owner's permission. Optional before the merge: move the testbed guide on experiment into its own file so the revert never conflicts. |
| **Done when** | `git grep -nE '9110\|testbed\|seed/out' -- ':!uv.lock'` on `main` prints nothing; `experiment` = `main` + one testbed commit; the old branches are deleted with archive tags pushed; both checks pass on `main` and `experiment`. |

### SQ-221 A group name of two characters in one project file stops every plan

| Status | <div align="right"><img src="badges/decision.svg" alt="decision"> <img src="badges/p2.svg" alt="P2"> <img src="badges/size-xs.svg" alt="XS"></div> |
|---|---|
| **What** | `permissions` of a project may name a group with one or two characters. The apply grants it and then fails with `'q' length (2) is shorter than the minimum authorized (3)`, because the provider searches SonarQube for the name. Every later plan of the environment fails too, also when the group is taken out of the file. |
| **Why** | Run on the testbed on 2026-12-23. One file of one team stops the whole environment until somebody runs `tofu state rm`. |
| **Notes** | `README.md` names it in Limits and in *Fix a plan that fails*. The owner declined checks for values that cannot be meant (SQ-216); this name is valid in SonarQube, and nobody can see the failure in the plan. |
| **Done when** | Answered; then What and Done when are restated for the chosen option. |
| **Created** | 2026-12-23 |
| **Type** | bug |

#### Decision: Should `teams/_schema` refuse a group name with fewer than 3 characters?
- [ ] `refuse` One more `validation`, one line and one test case. **Then:** open
- [ ] `document` The guide names it, as today. **Then:** closed
- **Recommended:** `refuse` (agent, 2026-12-23): it is the only mistake found so far with which one team stops all others, and the message of SonarQube does not name the cause.
- **Answer:** —
