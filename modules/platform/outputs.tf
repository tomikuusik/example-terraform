# depends_on: consumers (the project factory) only get these values once the groups,
# template grants, gates and profiles exist, so associations never race the creation.
output "conventions" {
  description = "Conventions, passed on to the project factory."
  value       = var.conventions
  depends_on  = [sonarqube_group.demo, sonarqube_user.demo, sonarqube_group_member.demo_service_account, sonarqube_permissions.template]
}

output "quality_gate_names" {
  description = "Gate slug => gate name."
  value       = { for slug, g in sonarqube_qualitygate.this : slug => g.name }
}

output "quality_profile_names" {
  description = "Language => profile slug => profile name."
  value = {
    for lang, by_slug in var.quality_profiles :
    lang => { for slug, _ in by_slug : slug => sonarqube_qualityprofile.this["${lang}/${slug}"].name }
  }
}
