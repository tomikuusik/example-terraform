output "projects" {
  description = "Project key => the project, a sonarqube_project: link a resource of the team to it."
  value       = sonarqube_project.this
}
