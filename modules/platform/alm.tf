# Platform: GitHub integrations - key => { url, app_id, client_id }; key => { managed = false }: an
# integration OpenTofu leaves alone, bindings may still name it. Secrets: TF_VAR_alm_secrets.
# Environments change it with `overlay` (variables.tf, where it is checked). The bootstrap replaces
# `default` (keep it the last attribute, literal values only: tools/ read it).
variable "alm" {
  description = "GitHub integration key => { managed, url, app_id, client_id }."
  type        = map(object({ managed = optional(bool, true), url = optional(string), app_id = optional(string), client_id = optional(string) }))

  default = {}
}
