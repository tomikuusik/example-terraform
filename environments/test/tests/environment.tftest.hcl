# The plan of this environment against REQUIREMENTS.md.

mock_provider "sonarqube" {}

variables {
  sonarqube_token          = "unused"
  mobile_ci_webhook_secret = "s3cret"

  # Always empty here: OpenTofu crashes when it imports with a mock provider.
  existing = {}

  # For the runs of a single team.
  platform = {
    quality_gates    = { standard = { name = "Standard" }, strict = { name = "Strict" } }
    quality_profiles = { company_java = { name = "Company Java", language = "java", revision = "1" } }
  }
  ci_webhook_secret = "s3cret"
}

run "every_team" {
  command = plan

  assert {
    condition = {
      for key, project in merge([for team in [module.identity.team, module.mobile.team, module.payments.team, module.shop.team] : team.projects]...) : key => project.name
      } == {
      "identity:login"   = "Login"
      "identity:tokens"  = "Tokens"
      "mobile:app"       = "Mobile app"
      "payments:api"     = "Payments API"
      "payments:ledger"  = "Ledger"
      "payments:reports" = "Reports"
      "shop:cart"        = "Cart"
      "shop:web"         = "Web shop"
    }
    error_message = "8 projects"
  }
  assert {
    condition = merge([for team in [module.identity.team, module.mobile.team, module.payments.team, module.shop.team] : team.gates]...) == {
      "identity:login"   = "Strict"
      "identity:tokens"  = "Strict"
      "mobile:app"       = "Standard"
      "payments:api"     = "Standard"
      "payments:ledger"  = "Strict"
      "payments:reports" = "Standard"
      "shop:cart"        = "Shop"
      "shop:web"         = "Shop"
    }
    error_message = "the gate of each project"
  }
  assert {
    condition = merge([for team in [module.identity.team, module.mobile.team, module.payments.team, module.shop.team] : team.profiles]...) == {
      "identity:login/java"   = "Identity Java"
      "identity:tokens/java"  = "Identity Java"
      "payments:api/java"     = "Company Java"
      "payments:ledger/java"  = "Company Java"
      "payments:reports/java" = "Company Java"
    }
    error_message = "the profiles of each project"
  }
  assert {
    condition     = length(merge([for team in [module.identity.team, module.mobile.team, module.payments.team, module.shop.team] : team.access]...)) == 8 * 2 + 1 && module.payments.team.access["payments:ledger/auditors"] == toset(["user"])
    error_message = "two groups for each project, and the auditors of the ledger"
  }
  assert {
    condition = {
      for team in [module.identity.team, module.mobile.team, module.payments.team, module.shop.team] : team.portfolio.key => length(team.portfolio.selected_projects)
    } == { team-identity = 2, team-mobile = 1, team-payments = 3, team-shop = 2 }
    error_message = "4 portfolios"
  }
}

run "platform" {
  command = plan

  module {
    source = "../../platform"
  }

  assert {
    condition = {
      for gate in [sonarqube_qualitygate.standard, sonarqube_qualitygate.strict] : gate.name => [for condition in gate.condition : "${condition.metric} ${condition.op} ${condition.threshold}"]
      } == {
      Standard = ["new_violations GT 0", "new_coverage LT 80"]
      Strict   = ["new_violations GT 0", "new_coverage LT 90"]
    }
    error_message = "the gates"
  }
  assert {
    condition     = sonarqube_qualitygate.standard.is_default
    error_message = "the default gate"
  }
  assert {
    condition     = module.company_java.name == "Company Java"
    error_message = "the profile"
  }
  assert {
    condition     = sonarqube_permission_template_default.projects.qualifier == "TRK" && length(sonarqube_permissions.administrators.permissions) == 6
    error_message = "the default template, with every permission for sonar-administrators"
  }
  assert {
    condition     = sonarqube_setting.days_before_deleting_closed_issues.value == "45" && sonarqube_new_code_periods.default.value == "30"
    error_message = "the setting and the new code definition"
  }
}

run "payments" {
  command = plan

  module {
    source = "../../teams/payments"
  }

  assert {
    condition = { for link in sonarqube_project_links.repository : link.project_key => "${link.name} ${link.url}" } == {
      "payments:api"     = "Repository https://github.com/acme/api"
      "payments:ledger"  = "Repository https://github.com/acme/ledger"
      "payments:reports" = "Repository https://github.com/acme/reports"
    }
    error_message = "a link to each repository"
  }
}

run "mobile" {
  command = plan

  module {
    source = "../../teams/mobile"
  }

  assert {
    condition     = sonarqube_webhook.ci.project == "mobile:app" && sonarqube_webhook.ci.name == "CI" && sonarqube_webhook.ci.url == "https://ci.example.com/hook" && sonarqube_webhook.ci.secret == "s3cret"
    error_message = "the webhook, with its secret"
  }
}

run "a_team_writes_only_these_resources" {
  command = plan

  assert {
    condition = length(setsubtract(
      flatten([for file in fileset("${path.root}/../../teams", "**/*.{tf,tofu}") : regexall("(?m)^\\s*resource\\s+\"?(\\w+)", file("${path.root}/../../teams/${file}"))]),
      ["sonarqube_project_links", "sonarqube_webhook"],
    )) == 0
    error_message = "A team gives access through modules/team, which has no tier with admin. For another type of resource, the platform team adds it here."
  }
}
