# For environment resources. The platform data itself: modules/defaults outputs.
output "alm_keys" {
  description = "Keys bindings may name: the managed GitHub integrations, then the unmanaged ones."
  value       = concat(keys(sonarqube_alm_github.this), sort([for k, v in var.alm : k if !v.managed]))
}
