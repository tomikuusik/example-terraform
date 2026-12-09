# SonarQube configuration as code

This repository manages a SonarQube instance with OpenTofu and the
[`jdamata/sonarqube`](https://registry.terraform.io/providers/jdamata/sonarqube) provider. Every project, quality
gate, quality profile, application and portfolio is a data file; a pull request plans the change on `test` and
prod (`main`), and a merge applies the reviewed plan.

The documentation is in [`docs/`](docs/index.md), published as a Backstage TechDocs site (`mkdocs.yml`,
`catalog-info.yaml`).

| You are | Start here |
|---|---|
| A team changing its project | [Quick start: teams](docs/getting-started/teams.md) |
| A team whose project is not code yet | [Onboarding and promotion](docs/user-guide/onboarding-and-promotion.md) |
| A maintainer | [Quick start: maintainers](docs/getting-started/maintainers.md), then the [maintainer guide](docs/maintainer-guide/index.md) |
| Bootstrapping from an existing instance | [Bootstrap](docs/maintainer-guide/bootstrap/index.md) |
| Looking something up | [Reference](docs/reference/layout.md) |

```bash
mise install                    # OpenTofu, Python, uv and the linters
mise run check                  # every check, the docs site included
mise run tools:test             # the tests of the tools
mise run tofu:plan -- test      # plan one environment (needs SONAR_TOKEN)
mise run docs:serve             # the docs site on http://127.0.0.1:8000
```
