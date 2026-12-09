# Maintainer guide

Maintainers run OpenTofu, review plans, own the shared objects and the bootstrap. Every step is a `bin/` script,
run through `mise run` on a machine, in Docker, or by CI.

| Task | Page |
|---|---|
| First plan against an instance | [Quick start: maintainers](../getting-started/maintainers.md) |
| Fill the repository from an existing instance, onboard step by step or through `test` | [Bootstrap](bootstrap/index.md) |
| Add a gate, profile, team folder or the GitHub integration; rename a team folder | [Gates, profiles, teams and the GitHub integration](platform.md) |
| Add or change an environment | [Work with the environments](environments.md) |
| Set up and run CI, Docker; review a plan | [Run OpenTofu](ci.md) |
| Keep secrets | [Secrets](secrets.md) |
| Sort out `_cleanup` and friends, find what could be deleted | [Clean up projects](cleanup.md) |
| A plan or a bootstrap step fails | [Troubleshooting](troubleshooting.md) |

Day to day, check the repository with `mise run check` and `mise run tools:test` ([Scripts and checks](../reference/scripts.md)).
