mock_provider "sonarqube" {}

variables {
  name       = "My Java"
  language   = "java"
  parent     = "Sonar way"
  editors    = { groups = ["leads"], users = ["bob"] }
  activate   = { "java:S100" = {}, "java:S138" = { severity = "MAJOR", params = { max = "100", format = "x" } } }
  deactivate = ["java:S1186"]
}

run "resources" {
  command = plan

  assert {
    condition     = keys(sonarqube_qualityprofile_usergroup_association.this) == ["group:leads", "user:bob"]
    error_message = "one grant per editor, keyed group:/user:"
  }
  assert {
    condition     = sonarqube_qualityprofile_activate_rule.this["java:S138"].params == "format=x;max=100" && sonarqube_qualityprofile_activate_rule.this["java:S100"].params == null
    error_message = "params as the provider's k=v;k=v string, null when none"
  }
  assert {
    condition     = sonarqube_qualityprofile_activate_rule.this["java:S138"].severity == "MAJOR" && keys(sonarqube_qualityprofile_deactivate_rule.this) == ["java:S1186"]
    error_message = "severity passed through; one deactivation per rule, keyed by the rule"
  }
}

run "rule_both_ways" {
  command = plan
  variables {
    deactivate = ["java:S100"]
  }
  expect_failures = [var.deactivate]
}

run "rule_key" {
  command = plan
  variables {
    activate = { S100 = {} }
  }
  expect_failures = [var.activate]
}

run "severity" {
  command = plan
  variables {
    activate = { "java:S100" = { severity = "HIGH" } }
  }
  expect_failures = [var.activate]
}

run "deactivate_key" {
  command = plan
  variables {
    deactivate = ["S1"]
  }
  expect_failures = [var.deactivate]
}

run "cleanup_exempt" {
  command = plan
  variables {
    cleanup_exempt = "audit"
  }
  expect_failures = [var.cleanup_exempt]
}

run "cleanup_exempt_date" {
  command = plan
  variables {
    cleanup_exempt = "audit until 2026-13-01"
  }
  expect_failures = [var.cleanup_exempt]
}

run "name_empty" {
  command = plan
  variables {
    name = ""
  }
  expect_failures = [var.name]
}

run "name_slash" {
  command = plan
  variables {
    name = "a/b"
  }
  assert {
    condition     = output.name == "a/b"
    error_message = "a name with a slash is accepted"
  }
}

run "language" {
  command = plan
  variables {
    language = "Java 17"
  }
  expect_failures = [var.language]
}

run "param_separator" {
  command = plan
  variables {
    activate = { "java:S138" = { params = { max = "1;format=x" } } }
  }
  expect_failures = [var.activate]
}

run "editor_empty" {
  command = plan
  variables {
    editors = { groups = [""] }
  }
  expect_failures = [var.editors]
}

run "editors_duplicate" {
  command = plan
  variables {
    editors = { groups = ["leads", "leads"], users = ["bob"] }
  }
  assert {
    condition     = keys(sonarqube_qualityprofile_usergroup_association.this) == ["group:leads", "user:bob"]
    error_message = "a duplicate editor is one grant"
  }
}

run "created" {
  variables {
    prevent_destroy = false
  }
}

run "unchanged_after_apply" {
  command = plan
  variables {
    prevent_destroy = false
  }
}

run "parent_changed_after_apply" {
  command = plan
  variables {
    prevent_destroy = false
    parent          = "Other way"
  }
  expect_failures = [check.creation_only_inputs]
}

run "is_default_changed_after_apply" {
  command = plan
  variables {
    prevent_destroy = false
    is_default      = true
  }
  expect_failures = [check.creation_only_inputs]
}
