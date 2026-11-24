# For modules/stack (one input each) and for environment resources that need the platform data.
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
