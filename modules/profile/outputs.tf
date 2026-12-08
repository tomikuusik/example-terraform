output "name" {
  description = "Name of the created profile (carries the dependency)."
  value       = sonarqube_qualityprofile.this.name
}
