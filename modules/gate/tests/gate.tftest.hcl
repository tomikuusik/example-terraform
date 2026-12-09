mock_provider "sonarqube" {}

variables {
  name = "Strict"
  conditions = {
    new_coverage   = { op = "LT", threshold = "80" }
    new_violations = { op = "GT", threshold = "0" }
  }
}

run "gate" {
  command = plan
  assert {
    condition     = output.name == "Strict" && !sonarqube_qualitygate.this.is_default && !output.is_default
    error_message = "the gate, not the default"
  }
  assert {
    condition     = jsonencode([for c in sonarqube_qualitygate.this.condition : [c.metric, c.op, c.threshold]]) == jsonencode([["new_coverage", "LT", "80"], ["new_violations", "GT", "0"]])
    error_message = "one condition per metric, in metric order: ${jsonencode(sonarqube_qualitygate.this.condition)}"
  }
}

run "conditions_reordered" {
  command = plan
  variables {
    conditions = {
      new_violations = { op = "GT", threshold = "0" }
      new_coverage   = { op = "LT", threshold = "80" }
    }
  }
  assert {
    condition     = jsonencode([for c in sonarqube_qualitygate.this.condition : [c.metric, c.op, c.threshold]]) == jsonencode([["new_coverage", "LT", "80"], ["new_violations", "GT", "0"]])
    error_message = "the file's order does not change the conditions: ${jsonencode(sonarqube_qualitygate.this.condition)}"
  }
}

run "default" {
  command = plan
  variables {
    is_default = true
  }
  assert {
    condition     = sonarqube_qualitygate.this.is_default && output.is_default
    error_message = "is_default set and output"
  }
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
    cleanup_exempt = "audit until 2026-02-30"
  }
  expect_failures = [var.cleanup_exempt]
}

run "cleanup_exempt_valid" {
  command = plan
  variables {
    cleanup_exempt = "audit until 2026-02-28"
  }
}

run "name_empty" {
  command = plan
  variables {
    name = " "
  }
  expect_failures = [var.name]
}

run "name_too_long" {
  command = plan
  variables {
    name = join("", [for i in range(101) : "x"])
  }
  expect_failures = [var.name]
}


run "name_builtin" {
  command = plan
  variables {
    name = "Sonar way"
  }
  expect_failures = [var.name]
}

run "op" {
  command = plan
  variables {
    conditions = { new_coverage = { op = "EQ", threshold = "80" } }
  }
  expect_failures = [var.conditions]
}

run "metric_empty" {
  command = plan
  variables {
    conditions = { "" = { op = "LT", threshold = "80" } }
  }
  expect_failures = [var.conditions]
}
