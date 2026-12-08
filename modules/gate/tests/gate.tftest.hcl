mock_provider "sonarqube" {}

variables {
  name       = "Strict"
  conditions = [{ metric = "new_coverage", op = "LT", threshold = "80" }]
}

run "gate" {
  command = plan
  assert {
    condition     = output.name == "Strict" && !sonarqube_qualitygate.this.is_default && length(sonarqube_qualitygate.this.condition) == 1
    error_message = "the gate with its condition, not the default"
  }
}

run "cleanup_exempt" {
  command = plan
  variables {
    cleanup_exempt = "audit"
  }
  expect_failures = [var.cleanup_exempt]
}
