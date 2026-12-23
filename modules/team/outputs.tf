output "access" {
  description = "<project key>/<group> => its permissions."
  value       = { for key, grant in sonarqube_permissions.this : key => grant.permissions }
}

output "gates" {
  description = "Project key => the name of its quality gate."
  value       = { for key, association in sonarqube_qualitygate_project_association.this : key => association.gatename }
}

output "portfolio" {
  description = "The portfolio, a sonarqube_portfolio."
  value       = sonarqube_portfolio.this
}

output "profiles" {
  description = "<project key>/<language> => the name of its quality profile."
  value       = { for key, association in sonarqube_qualityprofile_project_association.this : key => association.quality_profile }
}

output "projects" {
  description = "Project key => the project, a sonarqube_project: link a resource of the team to it."
  value       = sonarqube_project.this
}
