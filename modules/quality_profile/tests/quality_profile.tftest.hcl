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

run "rejects_a_parent_for_another_language" {
  command = plan

  variables {
    parent = { name = "Company Python", language = "py" }
  }

  expect_failures = [var.parent]
}
