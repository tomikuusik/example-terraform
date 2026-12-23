output "language" {
  description = "Language key."
  value       = sonarqube_qualityprofile.this.language
}

output "name" {
  description = "Name of the profile."
  value       = sonarqube_qualityprofile.this.name
}

output "revision" {
  description = "Changes with the rules of this profile and of its ancestors."
  value       = sha1(jsonencode([var.parent.revision, var.activate]))

  # A child applies its rules after its parent.
  depends_on = [sonarqube_qualityprofile_activate_rule.this]
}
