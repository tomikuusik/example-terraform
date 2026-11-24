# For modules/stack: permission_template and alm_keys carry the dependency - what uses them waits for
# the template and the integrations. The platform data itself: modules/defaults outputs.
output "permission_template" {
  description = "Name of the default project permission template, once it and its grants exist."
  value       = sonarqube_permission_template.default.name
  depends_on  = [sonarqube_permissions.template, sonarqube_permission_template_default.projects]
}

output "alm_keys" {
  description = "Keys bindings may name: the managed GitHub integrations (once created), then the unmanaged ones."
  value       = concat(keys(sonarqube_alm_github.this), sort([for k, v in var.alm : k if !v.managed]))
}
