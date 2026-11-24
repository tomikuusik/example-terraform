# The platform data after the overlay: for modules/platform (which checks it), modules/data and
# environment resources.
output "conventions" {
  description = "Permission sets, standard groups and tags, project key pattern."
  value       = local.conventions
}

output "instance" {
  description = "Global settings, secured setting keys and new-code period."
  value       = local.instance
}

output "alm" {
  description = "GitHub integration key => { managed, url, app_id, client_id }."
  value       = local.alm
}
