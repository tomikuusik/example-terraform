# Review from the platform team's point of view (agent, 2026-12-23)

Nine tasks and eight mistakes on both layouts, offline: mock plans, and plans of the real provider against a state built from planned values. Nothing was applied. **Today** was its P, **HCL** its Q. Its claims are
not checked by us yet, but for the times, which agree with ours.

**Verdict:** would start from the HCL layout and add a policy on the plan, about 70% sure. Today's guards its data better; the HCL one handles ownership, references and imports better.

| Task: files, lines | Today | HCL |
|---|---|---|
| Add a project | 1, +7; team | 1, +1; team |
| Add a team with 3 projects, test | 8, +48; platform and team | 5, +31; platform and team |
| A gate of a team's own | 2, +13; platform and team | 1, +11; team |
| A second link for every project of a team | 3, +6 | 1, +8 |
| A resource type that the modules lack | 6, +20; platform and team | 1, +7; team |
| Move a project to another team | 1 file moved | 4, +19 with `moved`; platform too |
| Rename a shared gate | 3, 3 lines, and `moved` per environment | 1, 1 line |
| Import 100 projects of 10 teams, by hand | 142, 874 (without the bootstrap, which it did not see) | 43, 900 |

**Mistakes** that differ from the [other review](review-team.md) or add to it: a key in two teams, HCL: the plan passes, the apply fails. A misspelled gate in today's project folder: only the apply. A team without projects, HCL: the
plan fails for everybody, because a manual portfolio needs a project.

**Today, problems**
1. The import is incomplete: links and webhooks have no block and would be created twice; a project folder in the adopt file is ignored and planned as new; gate assignments are written, not imported, so the plan never
   shows which gate a project had.
2. What belongs to a team is with the platform: its gate and profile are in `platform/`, `prod` gets `Identity Java` although `identity` is not there, and a gate that goes is destroyed.
3. Code that rebuilds what references give: five depths of inheritance written out, checks of names by hand, `moved` to rename a gate.

**HCL, problems**
1. HCL of a team can do anything: `admin`, a project of another team, a duplicate key. Without a policy, the platform reviews every change of a team, also the most frequent one.
2. Addresses hold the team: a move without `moved` passes the plan and fails in the apply, perhaps after the old access is gone. Import blocks: about 1,700 lines at 60 teams. Removing a team fails until its blocks go.
3. Fixed conventions: groups `<team>-ci` and `<team>-developers`, tags overwritten.

**Growth:** nothing to change at 2,024 projects, without reading SonarQube: today 104 s, HCL 23 s. It names the cause: one module instance per project; the data part alone took 2 s at 512 projects.

**When which:** today's, when teams edit data without a review by the platform, nearly all projects are plain, projects move often, or a script writes the files; fix the import first. HCL, when teams know HCL and want resources of
their own, and somebody maintains a policy in CI.

**To take across.** Into HCL: checks for duplicate keys and unregistered teams, group names as an input, portfolios by tag, warnings that fail CI, import blocks deleted after the import, a policy on the plan's JSON.
[`policy.jq`](policy.jq), 8 lines, caught the duplicate key, the foreign project and `admin` without a false alarm. Into today's: import blocks for links, webhooks, gate and profile assignments; gates and profiles in the team's
folder, team gates with `destroy = false`; the same policy for project folders.
