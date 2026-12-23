# The plan of this environment against REQUIREMENTS.md. What a team or the platform holds is tested in environments/test.

mock_provider "sonarqube" {}

variables {
  sonarqube_token = "unused"

  # Always empty here: OpenTofu crashes when it imports with a mock provider.
  existing = {}
}

run "payments_and_shop" {
  command = plan

  assert {
    condition = merge(module.payments.team.gates, module.shop.team.gates) == {
      "payments:api"     = "Standard"
      "payments:ledger"  = "Strict"
      "payments:reports" = "Standard"
      "shop:cart"        = "Shop"
      "shop:web"         = "Shop"
    }
    error_message = "5 projects"
  }
  assert {
    condition     = [for team in [module.payments.team, module.shop.team] : [team.portfolio.key, length(team.portfolio.selected_projects)]] == [["team-payments", 3], ["team-shop", 2]]
    error_message = "2 portfolios"
  }
}
