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

  # params and deactivate count only when they are set: another hash for the same rules would apply those of every child again.
  value = sha1(jsonencode(concat([var.parent.revision, var.activate], [for rules in [var.params, var.deactivate] : rules if length(rules) > 0])))

  # A child applies its rules after its parent.
  depends_on = [sonarqube_qualityprofile_activate_rule.this, sonarqube_qualityprofile_deactivate_rule.this]
}
