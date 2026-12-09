# Environment variables

Connection details and secrets, set in `.mise.local.toml` on a machine, `.env` for Docker, GitHub Environments in CI.

Connection details and secrets are environment variables in `.mise.local.toml`. That file is git-ignored,
and mise loads it for every `mise run` and `mise exec`. The template is `.mise.local.toml.example`, with the
required variables; add the optional ones from this table where you need them.

| Variable | Required | Value |
|---|---|---|
| `SONAR_HOST` | Yes | URL of the SonarQube instance, for the bootstrap fetch. The bootstrap writes it to `sonar_host` in the source environment's `terraform.auto.tfvars.json` (`environments/prod/` by default), where OpenTofu reads it. |
| `SONAR_TOKEN` | Yes | For the bootstrap fetch and OpenTofu (the provider reads it from the environment). User token of an admin, not an analysis token: *Administer System*, plus *Browse* on every project, including new ones. The default template must grant *Browse* to a group of the token's user, and no other template's key pattern may match. |
| `SONAR_HOST_<ENV>`, `SONAR_TOKEN_<ENV>` | No | The same two for one environment, the name in upper case with `-` as `_` (`SONAR_TOKEN_TEST`): they win over the plain ones in `bin/tofu-* <env>`, `bin/sonar-usage <env>` and `mise run bootstrap -- <step> <env>`. |
| `GH_TOKEN` | No | Read access to the orgs' custom properties, for the bootstrap fetch. Default: your `gh auth login`. For GitHub Enterprise Server, use `GH_ENTERPRISE_TOKEN`. |
| `TF_VAR_secured_settings` | Once the environment's `secured_setting_keys` lists keys | JSON map `{"<key>.secured": "<value>"}`. The API never returns these values. |
| `TF_VAR_alm_secrets` | Once the environment's `alm` has managed integrations | JSON `{"<alm key>": {"client_secret": "…", "private_key": "…", "webhook_secret": "…"}}`. `webhook_secret` is optional. |

After a bootstrap, `.bootstrap/prod/reports/config.md` lists exactly which secret keys the generated data needs.
The checks need none of them: `check`, `validate` and `tools:test` run without SonarQube. CI's plan and apply
take them from each environment's GitHub Environments ([Run OpenTofu in CI](../maintainer-guide/ci.md#run-opentofu-in-ci)).
