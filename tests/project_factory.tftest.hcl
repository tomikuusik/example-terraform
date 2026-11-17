# Runs without SonarQube: `mise run test`.
mock_provider "sonarqube" {}

variables {
  conventions = {
    permission_sets = {
      admin     = ["admin", "codeviewer", "issueadmin", "scan", "securityhotspotadmin", "user"]
      developer = ["codeviewer", "issueadmin", "scan", "securityhotspotadmin", "user"]
      reader    = ["codeviewer", "user"]
      scanner   = ["codeviewer", "scan", "user"]
    }
    standard_groups = {
      "ACME.SonarQube Admin"     = "admin"
      "ACME.SonarQube Developer" = "developer"
      "ACME.SonarQube Service"   = "admin"
    }
    standard_tags = ["managed-by-opentofu"]
  }
  data_path     = "../../projects"
  data_defaults = { quality_gate = "acme-default" }
  data_merges = {
    tags = ["managed-by-opentofu"]
    group_roles = {
      "ACME.SonarQube Admin"     = "admin"
      "ACME.SonarQube Developer" = "developer"
      "ACME.SonarQube Service"   = "admin"
    }
  }
  data_overrides     = { visibility = "private" }
  quality_gate_names = { acme-default = "ACME Default", acme-strict = "ACME Strict", legacy-relaxed = "Legacy Relaxed" }
  quality_profile_names = {
    java = { acme-java = "ACME Java" }
    js   = { acme-javascript = "ACME JavaScript" }
  }
}

run "standard_groups_on_every_project" {
  command = plan

  assert {
    condition = alltrue([
      for k, p in output.resolved : alltrue([
        for g in keys(var.conventions.standard_groups) : contains(keys(p.group_roles), g)
      ])
    ])
    error_message = "Every project must carry all standard groups."
  }
  assert {
    condition     = length(output.group_permissions["SRCH:indexer"]) == 4
    error_message = "SRCH:indexer: 3 standard groups + its team group expected."
  }
}

run "exclude_standard_groups" {
  command = plan

  assert {
    condition     = !contains(keys(output.group_permissions["PAY:billing"]), "ACME.SonarQube Developer")
    error_message = "PAY:billing excludes ACME.SonarQube Developer - no permission resource expected."
  }
  assert {
    condition     = contains(keys(output.group_permissions["PAY:checkout"]), "ACME.SonarQube Developer")
    error_message = "PAY:checkout keeps ACME.SonarQube Developer."
  }
}

run "team_defaults_merged" {
  command = plan

  assert {
    condition     = output.resolved["PAY:checkout"].quality_gate == "acme-strict"
    error_message = "_team.yml quality_gate must beat data_defaults."
  }
  assert {
    condition     = output.resolved["PAY:billing"].quality_gate == "acme-default"
    error_message = "Project file quality_gate must beat _team.yml."
  }
  assert {
    condition     = output.resolved["PAY:checkout"].group_roles["ACME.Team Payments"] == "developer"
    error_message = "Team group from _team.yml must be merged in."
  }
  assert {
    condition     = output.resolved["PAY:billing"].group_roles["ACME.Team Search"] == "reader"
    error_message = "Project group_roles must be merged with team group_roles."
  }
}

run "overrides_win" {
  command = plan

  assert {
    condition     = output.resolved["PAY:billing"].visibility == "private"
    error_message = "data_overrides.visibility must beat visibility: public in PAY_billing.yaml."
  }
}

run "tags_normalised" {
  command = plan

  assert {
    # PAY_billing.yaml has [PCI, billing, team-payments]; _team.yml adds team-payments again.
    condition     = output.resolved["PAY:billing"].tags == tolist(["billing", "managed-by-opentofu", "pci", "team-payments"])
    error_message = "Tags must be lower-case, de-duplicated and sorted: ${jsonencode(output.resolved["PAY:billing"].tags)}"
  }
}

run "duplicate_key_fails" {
  command = plan
  variables {
    data_path = "../../tests/fixtures/projects_dup"
  }

  expect_failures = [output.projects]
}
