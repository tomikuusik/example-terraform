output "key" {
  description = "Application key, known once the application exists."
  value       = sonarqube_application.this.key
}
