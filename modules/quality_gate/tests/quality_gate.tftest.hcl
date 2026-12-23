mock_provider "sonarqube" {}

variables {
  name = "Shop"
}

run "rejects_a_gate_without_a_condition" {
  command = plan

  variables {
    conditions = {}
  }

  expect_failures = [var.conditions]
}

run "rejects_an_unknown_op" {
  command = plan

  variables {
    conditions = { new_coverage = { op = "EQ", threshold = 80 } }
  }

  expect_failures = [var.conditions]
}
