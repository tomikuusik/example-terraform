output "keys" {
  description = "Keys of the projects the catch-all holds, sorted."
  value       = sort(keys(sonarqube_project.this))
}
