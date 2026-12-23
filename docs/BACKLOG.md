# Backlog

Open work only. IDs (`SQ-n`) are never reused. Legend and rules: the `backlog-format` skill.

## Summary

| ID | Item | Status | Priority | Size |
|---|---|---|---|---|
| [SQ-126](#sq-126-state-encryption) | State encryption | ![deferred](badges/deferred.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| [SQ-98](#sq-98-integrate-the-branches-into-main-keep-the-testbed-on-experiment-retire-the-old-branches-history-kept) | Integrate the branches into main, keep the testbed on experiment, retire the old branches (history kept) | ![deferred](badges/deferred.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |
| [SQ-221](#sq-221-a-group-name-of-two-characters-in-one-project-file-stops-every-plan) | A group name of two characters in one project file stops every plan | ![decision](badges/decision.svg) | ![P2](badges/p2.svg) | ![XS](badges/size-xs.svg) |
| [SQ-222](#sq-222-access-in-tiers-set-by-the-team-and-changed-only-in-the-code) | Access in tiers, set by the team and changed only in the code | ![open](badges/open.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |

Items that span repositories, or that the `backlog` tool filed, are `WS-n` in `~/ws/docs/BACKLOG.md`.

## Items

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

### SQ-222 Access in tiers, set by the team and changed only in the code

| Status | <div align="right"><img src="badges/open.svg" alt="open"> <img src="badges/p2.svg" alt="P2"> <img src="badges/size-m.svg" alt="M"></div> |
|---|---|
| **What** | A team can name groups in `permissions` only, right by right, and a group that leaves the file keeps its access. `modules/project` accepts `admin`, which `teams/_schema` refuses. |
| **Why** | The owner wants access standardized in tiers that every change follows, and nobody but OpenTofu's account changing a project in the UI (owner, 2026-12-23). |
| **Links** | `working: acda16cb, 2026-12-23T09:28Z` |
| **Notes** | Owner, 2026-12-23: tiers viewers, developers, security, ci; `permissions` adds to them; a group that leaves the data loses its access, which replaces the decision of SQ-214 for permissions. Tried on the testbed: no tier can change a gate, tags, a setting, permissions or webhooks; a changed tier reaches every project; a permission template reaches none that exists. |
| **Done when** | `access` works in a project file, `defaults.json` and a call of `modules/project`; `scripts/check` and `scripts/test` pass; `README.md` has a guide. |
| **Created** | 2026-12-23 |
| **Type** | feature |

#### Approach
`modules/project/access.tf` holds the tiers and adds up `access` and `permissions`. On a public project it leaves out `user` and `codeviewer`, which everyone has.
