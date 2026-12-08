locals {
  alm_keys = concat(keys(sonarqube_alm_github.this), sort([for k, v in var.alm : k if !v.managed]))
}

output "alm_keys" {
  description = "Keys bindings may name: the managed GitHub integrations, then the unmanaged ones."
  value       = local.alm_keys
}

output "conventions" {
  description = "What every module.<project> takes as conventions: permission sets, standard groups and tags, key pattern, alm_keys."
  value = {
    permission_sets = var.permission_sets
    standard_groups = var.standard_groups
    standard_tags   = var.standard_tags
    key_pattern     = var.project_key_pattern
    alm_keys        = local.alm_keys
  }
}
