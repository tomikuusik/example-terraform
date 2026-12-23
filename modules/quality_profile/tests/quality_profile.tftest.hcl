mock_provider "sonarqube" {}

variables {
  name     = "Team Java"
  language = "java"
  parent   = { name = "Company Java", language = "java", revision = "1" }
  activate = { "java:S2068" = "BLOCKER" }
}

run "rules_follow_those_of_the_parent" {
  command = plan

  assert {
    condition     = sonarqube_qualityprofile.this.parent == "Company Java" && sonarqube_qualityprofile_activate_rule.this["java:S2068"].severity == "BLOCKER"
    error_message = "the parent and the rules"
  }
  assert {
    condition     = terraform_data.ancestors.input == "1" && output.revision == sha1(jsonencode(["1", var.activate]))
    error_message = "a rule change of the parent applies the rules of this profile again, and those of its children"
  }
}

run "parameters_and_deactivated_rules" {
  command = plan

  variables {
    activate   = { "java:S107" = "MAJOR", "java:S2068" = "BLOCKER" }
    deactivate = ["java:S100"]
    params     = { "java:S107" = { max = "8", constructorMax = "9" } }
  }

  assert {
    condition     = sonarqube_qualityprofile_activate_rule.this["java:S107"].params == "constructorMax=9;max=8" && sonarqube_qualityprofile_deactivate_rule.this["java:S100"].rule == "java:S100"
    error_message = "the parameters as one string, and the deactivated rule"
  }
  assert {
    condition     = output.revision == sha1(jsonencode(["1", var.activate, var.params, var.deactivate]))
    error_message = "a change of a parameter or of a deactivated rule applies the rules of the children again"
  }
}

run "rejects_a_separator_in_a_parameter" {
  command = plan

  variables {
    params = { "java:S2068" = { credentialWords = "a;b" } }
  }

  expect_failures = [var.params]
}

run "rejects_a_rule_that_is_both_on_and_off" {
  command = plan

  variables {
    deactivate = ["java:S2068"]
  }

  expect_failures = [var.deactivate]
}

run "rejects_a_parent_for_another_language" {
  command = plan

  variables {
    parent = { name = "Company Python", language = "py" }
  }

  expect_failures = [var.parent]
}
