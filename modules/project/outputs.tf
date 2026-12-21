output "key" {
  description = "Project key, known once the project exists."
  value       = sonarqube_project.this.project
}
