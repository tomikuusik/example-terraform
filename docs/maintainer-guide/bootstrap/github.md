# GitHub integration and bindings in the bootstrap

How the bootstrap writes the GitHub integration and project bindings, and how to add bindings from the repository match.

## Manage the GitHub integration and bindings

With `manage_alm: false` (the default), `alm` in `environments/base.tfvars.json` holds each GitHub integration key-only
(`managed = false`): OpenTofu never creates, changes or deletes it, and `config.md` lists it under "Not
managed". The bindings are managed anyway: every project bound to GitHub gets a `binding` in its own file
(never in `_team.tf`), imported by `imports.tf`. To manage the integration too:

1. In the settings file (`bootstrap/bootstrap.yaml`, or the file `SETTINGS` points to), set:

   ```yaml
   manage_alm: true
   ```

2. Generate again. You don't need to fetch again: `fetch` always reads the integrations and bindings.

   ```bash
   FORCE=1 mise run bootstrap -- generate
   ```

   `alm` in `environments/base.tfvars.json` now holds each GitHub integration's key with its `url`, `app_id` and
   `client_id`.

3. Expect `generate` to exit with `CONFLICT - exist in SonarQube but cannot be imported`, naming
   `sonarqube_alm_github`. The integration exists and the provider can't import it. The data files,
   issue form and `imports.tf` are already written; only the cleanup CSVs of `generate.cleanup` are skipped.
   Any other address in that list is a real problem.

4. Set the secrets, one entry per key in `alm` in `environments/base.tfvars.json`. The key is case-sensitive. To list the keys, run
   `jq -r '.github[].key' .bootstrap/main/raw/sonarqube/alm.json`.

   ```toml
   TF_VAR_alm_secrets = '{"KEY": {"client_secret": "...", "private_key": "...", "webhook_secret": "..."}}'
   ```

   Without the real credentials, you can use placeholders. The apply then writes them to SonarQube, which
   breaks pull request decoration until you apply the real values. SonarQube may reject a placeholder
   `private_key` that isn't PEM; a throwaway key from `openssl genrsa 2048` (newlines as `\n`) works around
   that.

5. Resolve the conflict, depending on the state:

   - **Older code manages the integration:** move it: follow
     [Take over an existing state](existing-state.md#take-over-an-existing-state). The move needs the old state's
     `client_secret` and `private_key` in `TF_VAR_alm_secrets`: they are force-new, so a difference is
     reported as unmatched.

   - **Empty state:** delete the integration in SonarQube just before the apply, so the apply creates it. If
     SonarQube removes its bindings with it, the same apply recreates the ones in the data: bindings depend
     on the integration.

6. Plan. The integration shows `move, update` (step 5, first case) or a create. If it shows a replace, stop:
   a create of the existing integration fails.

Later, to switch from placeholders to the real credentials, change `TF_VAR_alm_secrets`, then plan and apply.
A change of `client_secret` or `private_key` replaces the integration (force-new in provider 0.16.30); a
change of `webhook_secret` alone updates it. If SonarQube deletes the bindings with the integration, the next
plan creates them again.

Bindings need Developer edition or higher. `fetch` finds none on Community Build, so `generate` writes none.

## Add bindings from the repository match

`transform` gives each project without a binding that cleanly matches one repository a
`suggested_binding` (listed in `match.md`). `generate` can write it as a real binding, which the next plan
creates.

1. In the settings file, set:

   ```yaml
   add_matched_bindings: true
   matched_binding_alm:        # empty: the only GitHub integration in SonarQube; else its key
   ```

2. Generate again:

   ```bash
   FORCE=1 mise run bootstrap -- generate
   ```

3. In `config.md`, check "Bindings added from the match". Projects with a conflict never get one, and an
   existing binding is never replaced.

If SonarQube has no GitHub integration, `alm` in `environments/base.tfvars.json` stays empty and no binding is added. Add the
integration to `alm` there by hand (see
[Add the GitHub integration](../platform.md#add-the-github-integration)), set `matched_binding_alm` to its key, and generate
again.
