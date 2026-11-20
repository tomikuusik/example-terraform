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
| SQ-12 | Live-run unknowns: deactivated logins, deprecated rules, MQR mode | ![waiting](badges/waiting.svg) | ![P2](badges/p2.svg) | ![M](badges/size-m.svg) |
| SQ-18 | First-plan updates not explained yet | ![open](badges/open.svg) | ![P3](badges/p3.svg) | ![XS](badges/size-xs.svg) |

## Items

### SQ-12: Live-run unknowns: deactivated logins, deprecated rules, MQR mode

| | |
|---|---|
| **Status** | ![waiting](badges/waiting.svg) ![P2](badges/p2.svg) ![M](badges/size-m.svg) |
| **What** | On the seeded testbed instance: does apply fail for data naming a deactivated login, for activating a DEPRECATED rule, and with MQR-mode severities? |
| **Why** | Each is a likely real-world failure the self-tests cannot show. |
| **Notes** | Waits on a fresh testbed seed, then bootstrap + apply + `--drift` + plan. Found on the way (fixed): setting and mixed-case login imports fail on 26.11; public projects' implicit permissions. |
| **Done when** | Each answered; fixes or guards filed. |

### SQ-18: First-plan updates not explained yet

| | |
|---|---|
| **Status** | ![open](badges/open.svg) ![P3](badges/p3.svg) ![XS](badges/size-xs.svg) |
| **What** | The testbed's first plan wanted 1644 `sonarqube_project` tag updates, 15 rule `prevent_reactivation` and 1 template `description` update: expected, or fixable in generate? |
| **Why** | Every unexplained update in the first plan is an unreviewed change on a real instance. |
| **Notes** | Only ~1400 projects have GitHub properties (derived tags), so not all 1644 tag updates come from those. |
| **Done when** | Each class explained in bootstrap/README.md or removed. |
