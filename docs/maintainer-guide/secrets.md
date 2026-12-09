# Secrets

Secrets come from environment variables or a SOPS-encrypted file per environment; never from a committed plain file. Variables: [Environment variables](../reference/environment-variables.md).

## Keep secrets encrypted in the repository

Instead of `TF_VAR_secured_settings` and `TF_VAR_alm_secrets`, an environment can commit its secrets in
`environments/<env>/secrets.enc.json`, encrypted with [SOPS](https://getsops.io) and an
[age](https://age-encryption.org) key. `bin/tofu-check` and `bin/tofu-plan` decrypt it to `secrets.auto.tfvars.json` (git-ignored),
which OpenTofu reads like any `*.auto.tfvars.json`, and delete it when they end (only a file they decrypted; a hand-made one stays). The values in it win over
the `TF_VAR_*` variables. `terraform.auto.tfvars.json` stays plain: OpenTofu can't read encrypted values,
and the bootstrap rewrites that file.

1. Create a key per environment and keep it out of the repository (`*.agekey` is git-ignored):

   ```bash
   age-keygen -o main.agekey
   ```

2. Write the secrets as plain JSON, encrypt them, and delete the plain file:

   ```json
   {
     "secured_settings": {},
     "alm_secrets": { "GitHub": { "client_secret": "…", "private_key": "-----BEGIN RSA PRIVATE KEY-----\n…", "webhook_secret": "…" } }
   }
   ```

   ```bash
   sops encrypt --age "$(age-keygen -y main.agekey)" secrets.json > environments/main/secrets.enc.json
   rm secrets.json
   ```

   To change a value later: `SOPS_AGE_KEY_FILE=main.agekey sops edit environments/main/secrets.enc.json`.

3. Give the key to whoever plans: `SOPS_AGE_KEY_FILE=<path>` in `.mise.local.toml`, `SOPS_AGE_KEY=<the
   AGE-SECRET-KEY-… line>` in `.env` for Docker, and the secret `SOPS_AGE_KEY` of both GitHub
   Environments for CI.

The key decrypts every past version of the file: if it leaks, rotate the secrets themselves, not only the
key. The state still holds the values in plain text, as with `TF_VAR_*`.
