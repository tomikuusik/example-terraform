output "key" {
  description = "Project key - reference this (not the literal string) from custom_*.tf files."
  value       = sonarqube_project.this.project
}
