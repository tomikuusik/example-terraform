output "name" {
  description = "Name of the created gate (carries the dependency)."
  value       = sonarqube_qualitygate.this.name
}

output "is_default" {
  description = "Whether the gate is the instance's default (each root checks that at most one is)."
  value       = var.is_default
}
