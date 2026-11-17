# Edition gating for applications / portfolios (modules/views) - no SonarQube needed.
mock_provider "sonarqube" {}

variables {
  projects     = { "PAY:a" = "PAY:a", "PAY:b" = "PAY:b" }
  applications = { acme-pay = { name = "Pay", projects = ["PAY:a", "PAY:b"] } }
  portfolios   = { acme-all = { name = "All", description = "d", applications = ["acme-pay"], projects = ["PAY:a"] } }
}

run "community_creates_nothing" {
  command = plan
  variables {
    enabled = { applications = false, portfolios = false }
  }

  assert {
    condition     = length(sonarqube_application.this) == 0 && length(sonarqube_portfolio.this) == 0
    error_message = "Community Build: no applications, no portfolios."
  }
}

run "enterprise_creates_both" {
  command = plan
  variables {
    enabled = { applications = true, portfolios = true }
  }

  assert {
    condition     = sonarqube_application.this["acme-pay"].projects == toset(["PAY:a", "PAY:b"])
    error_message = "Application must list its projects."
  }
  assert {
    condition     = length(sonarqube_portfolio.this["acme-all"].selected_projects) == 1
    error_message = "Portfolio must carry its selected projects."
  }
}
