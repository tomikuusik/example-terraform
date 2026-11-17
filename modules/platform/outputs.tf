# depends_on: consumers (the project factory) only get these values once the groups,
# template grants, gates and profiles exist, so associations never race the creation.
output "conventions" {
  description = "Conventions, passed on to the project factory."
  value       = var.conventions
  depends_on  = [sonarqube_group.demo, sonarqube_user.demo, sonarqube_group_member.demo, sonarqube_group_member.demo_service_account, sonarqube_permissions.template, sonarqube_permission_template_default.projects]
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

output "alm_types" {
  description = "DevOps platform integration key => type (github, gitlab, azure, bitbucket)."
  value = merge(
    { for k, a in sonarqube_alm_github.this : k => "github" },
    { for k, a in sonarqube_alm_gitlab.this : k => "gitlab" },
    { for k, a in sonarqube_alm_azure.this : k => "azure" },
    { for k, a in sonarqube_alm_bitbucket.this : k => "bitbucket" },
  )
}

output "user_tokens" {
  description = "DEMO ONLY. \"<login>/<token name>\" => token value (sensitive; `tofu output -json user_tokens`)."
  value       = { for k, t in sonarqube_user_token.demo : k => t.token }
  sensitive   = true
}
