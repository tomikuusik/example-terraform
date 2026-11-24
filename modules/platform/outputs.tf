# For modules/stack and for environment resources that need the platform data. permission_template and
# alm_keys also carry the dependency: what uses them waits for the template and the integrations.
output "conventions" {
  description = "Permission sets, standard groups and tags, project key pattern."
  value       = var.conventions
}

output "instance" {
  description = "Global settings, secured setting keys and new-code period, after the overlay."
  value       = local.instance
}

output "alm" {
  description = "GitHub integration key => { managed, url, app_id, client_id }, after the overlay."
  value       = local.alm
}

output "permission_template" {
  description = "Name of the default project permission template, once it and its grants exist."
  value       = sonarqube_permission_template.default.name
  depends_on  = [sonarqube_permissions.template, sonarqube_permission_template_default.projects]
}

output "alm_keys" {
  description = "Keys bindings may name: the managed GitHub integrations (once created), then the unmanaged ones."
  value       = concat(keys(sonarqube_alm_github.this), sort([for k, v in local.alm : k if !v.managed]))
}
