mock_provider "sonarqube" {}

variables {
  key          = "pf"
  name         = "PF"
  description  = "All of it"
  projects     = ["acme:a"]
  applications = ["app"]
}

run "portfolio" {
  command = plan
  assert {
    condition     = output.key == "pf" && sonarqube_portfolio.this.selection_mode == "MANUAL" && length(sonarqube_portfolio.this.selected_projects) == 1
    error_message = "a manual portfolio with its project"
  }
}
