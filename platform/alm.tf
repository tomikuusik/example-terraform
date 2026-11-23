# GitHub integrations: key => { url, app_id, client_id }; secrets via TF_VAR_alm_secrets.
# key => { managed = false }: an integration OpenTofu leaves alone; bindings may still name it.
# Literal values only (tools/schemas.py reads the keys). Environments may overlay it.
locals {
  alm = {}
}
