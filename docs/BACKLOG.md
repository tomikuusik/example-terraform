# Backlog

Open work only. IDs (`SQ-n`) are never reused. Legend and rules: the `backlog-format` skill.

## Summary

| ID | Item | Status | Priority | Size |
|---|---|---|---|---|
| [SQ-126](#sq-126-state-encryption) | State encryption | ![deferred](badges/deferred.svg) | ![P2](badges/p2.svg) | ![S](badges/size-s.svg) |
| [SQ-98](#sq-98-integrate-the-branches-into-main-keep-the-testbed-on-experiment-retire-the-old-branches-history-kept) | Integrate the branches into main, keep the testbed on experiment, retire the old branches (history kept) | ![deferred](badges/deferred.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |
| [SQ-224](#sq-224-try-a-layout-in-which-the-platform-and-the-teams-are-hcl-modules) | Try a layout in which the platform and the teams are HCL modules | ![decision](badges/decision.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |
| [SQ-225](#sq-225-a-tier-for-the-administrators-group-locks-every-plan-out) | A tier for the administrators' group locks every plan out | ![blocked](badges/blocked.svg) | ![P2](badges/p2.svg) | ![XS](badges/size-xs.svg) |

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

### SQ-224 Try a layout in which the platform and the teams are HCL modules

| Status | <div align="right"><img src="badges/decision.svg" alt="decision"> <img src="badges/p2.svg" alt="P2"> <img src="badges/size-m.svg" alt="M"></div> |
|---|---|
| **What** | Every project is a value in `teams/<team>/data/` today, and only a project folder can link resources. The owner asked on 2026-12-23 for an analysis of a layout with HCL modules throughout, and for an example of it. |
| **Why** | Linked resources give the teams more freedom. Whether that is worth its price is not known until both are built from the same requirements and compared. |
| **Notes** | An experiment on the local branch `hcl-example`, worktree `../iac-hcl`. Nothing of it reaches `brief-layout` without the owner's word. |
| **Done when** | The example passes `tofu validate` and `tofu test`, was applied to the testbed and removed again, and the owner has the comparison in the chat. |
| **Created** | 2026-12-23 |
| **Type** | proposal |

#### Approach
One agent builds the example from neutral requirements, without the docs of today's layout. Separate agents compare the two without knowing which is which.

#### Decision: Which layout shall this repository have?
- [ ] `hcl` The HCL layout of `hcl-example`: teams as modules, projects in HCL or JSON, a check of the plan in CI. Today's extra features are written again, one after the other. **Then:** open
- [ ] `today` Today's layout, with its gaps closed: one module call per team, `access` merged per group, imports for links and webhooks, team gates in the team's folder. **Then:** open
- [ ] `none` Neither for now: everything stays as it is. **Then:** closed
- **Recommended:** `hcl` (agent, 2026-12-23): the platform team approves every change, everything is imported into an empty state anyway, and the plan grows in step with the projects. Details: `docs/work/SQ-224/handoff.md`.
- **Answer:** —

#### Log
- 2026-12-23 agent: Example built and live-tested on `hcl-example`; first review in; state and next steps in `docs/work/SQ-224/handoff.md`
- 2026-12-23 agent: Second review in: both reviewers prefer the HCL layout with checks added. Next: verify their main claims, then the comparison for the owner
- 2026-12-23 agent: Claims of the reviewers tried live; cause of the slow plan proven (projects behind one module call, not JSON or HCL); four blind reviews in; two designers at work
- 2026-12-23 agent: asked Q1
- 2026-12-24 agent: Three agents and a reviewer looked for a better design: the structure stays, small faults fixed on `hcl-example` (`91b749b`). The question on the layout is still open

### SQ-225 A tier for the administrators' group locks every plan out

| Status | <div align="right"><img src="badges/blocked.svg" alt="blocked"> <img src="badges/p2.svg" alt="P2"> <img src="badges/size-xs.svg" alt="XS"></div> |
|---|---|
| **What** | A project file, or `modules/project`, takes a group of the default permission template in `access`, such as `"access": {"viewers": ["sonar-administrators"]}`. The next plan takes `admin` and four more permissions away from the group. When the entry leaves the data again, the apply takes the last ones too. |
| **Why** | The user of OpenTofu gets its rights through that group. After that every plan of the environment fails with `resourceSonarqubeProjectRead: Insufficient privileges`, for all teams, until somebody gives the group its six permissions back in SonarQube. |
| **Links** | `blocked-by: SQ-224` |
| **Notes** | Tried on 2026-12-24 with this layout on an empty SonarQube Community Build 26.11. `hcl-example` refuses it since `91b749b`. Not needed if SQ-224 is answered with `hcl`. |
| **Done when** | `teams/_schema/variables.tf` and `modules/project` refuse a group in `access` that a permission template of `platform/` gives `admin`, with a run in `scripts/check tofu-test` for each. |
| **Created** | 2026-12-24 |
| **Type** | bug |

#### Evidence
1. First apply, then `access` as above for `shop:web`, apply: 1 added.
2. Plan: 1 to change (`admin`, `codeviewer`, `issueadmin`, `scan`, `securityhotspotadmin` leave).
3. The entry deleted, apply, plan: `Error: ... resourceSonarqubeProjectRead: Insufficient privileges`.

#### Log
- 2026-12-24 agent: set status=blocked: Waits for the layout: SQ-224
