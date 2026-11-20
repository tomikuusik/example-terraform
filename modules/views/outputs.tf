output "applications" {
  description = "Application keys that exist (empty when the edition has no applications)."
  value       = keys(sonarqube_application.this)
}

output "portfolios" {
  description = "Portfolio keys that exist (empty when the edition has no portfolios)."
  value       = keys(sonarqube_portfolio.this)
}
