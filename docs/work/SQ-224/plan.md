# SQ-224: work plan

Made on 2026-12-23 from the next steps in [handoff.md](handoff.md). The owner added on that day: reviewers for code quality, maintainability, elegance and the official
documentation, and an agent that proposes better solutions. The code of `brief-layout` does not change without the owner's word.

| # | Task | Who | Done when |
|---|---|---|---|
| 1 | The weightiest claims of both reviews on a real SonarQube | Main session | Each claim has a result of a run, or says that it was not tried |
| 2 | The cause of the slow plan | Main session: one change per variant, CPU time, stack samples | One variant removes the slowness, another without that change does not |
| 3 | Four reviews of both layouts: quality, maintainability, elegance, documentation | Four separate processes without the context of the session; labels swapped | Four reports; the main session checked their weightiest claims |
| 4 | Better solutions for the same problem | A designer in a process of its own, with the requirements, the results of 1 and 2 and the reports of 3 | A proposal, or the reason why today's is best |
| 5 | Try the best proposal | A worker on `hcl-example` or in the scratch folder, then a separate reviewer | First apply, second plan without changes, import, move, 2,040 projects |
| 6 | The comparison for the owner | Main session | Pros, cons, conditions, a recommendation in the chat |
| 7 | Clean up: scratch folders, test instances, this folder with SQ-224 | Main session; asks before a worktree or a branch goes | `git status` clean, no container or process of ours left |
