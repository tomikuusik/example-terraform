# Bootstrap

One-time tools that fill this repository's data files from an existing SonarQube instance, plus GitHub
repository custom properties, and adopt the existing objects into OpenTofu with `import` and `moved` blocks.

The tools only read SonarQube and GitHub (GET requests only), and write local files. Nothing day to day depends
on them: the package `sonar_iac` never imports `sonar_iac_bootstrap` (ruff enforces it). The code is in
`bootstrap/`; when the bootstrap is done, you [delete it](operations.md#decommission-the-bootstrap).

| You want to | Read |
|---|---|
| Bootstrap a repository for the first time | [Tutorial: bootstrap from an existing instance](tutorial.md) |
| Take over the platform first, then team by team | [Onboard step by step](onboarding.md#onboard-step-by-step) |
| Adopt a second instance that runs the same data | [Bootstrap another environment](onboarding.md#bootstrap-another-environment) |
| Onboard on `test` first, then promote team by team to prod | [Onboard through test, then prod](onboarding.md#onboard-through-test-then-prod) |
| Bootstrap the platform from `test`, then onboard prod | [Bootstrap from test first](onboarding.md#bootstrap-from-test-first) |
| Throw the generated files away and start again | [Start again: reset an environment](onboarding.md#start-again-reset-an-environment) |
| Take over a state that older code already manages | [Take over an existing state](existing-state.md) |
| Manage the GitHub integration and bindings | [GitHub integration and bindings](github.md) |
| Run against the testbed, rerun a step, retire the bootstrap | [Run, check and retire the bootstrap](operations.md) |
| Fix an error | [Troubleshooting](../troubleshooting.md#bootstrap-errors) |
| Look up a setting, report or rule | [Bootstrap reference](../../reference/bootstrap.md) |
| Understand why it works this way | [How the bootstrap works](../../explanation/bootstrap.md) |
