output "name" {
  description = "Name of the created gate (carries the dependency)."
  value       = sonarqube_qualitygate.this.name
}
