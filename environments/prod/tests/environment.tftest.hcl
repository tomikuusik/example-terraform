# The plan is the test: every gate, profile and project that a team refers to exists. The rules for the folders in teams/ are tested in
# environments/test, which manages every team.

mock_provider "sonarqube" {}

variables {
  sonarqube_token = "unused"
}

run "every_reference_resolves" {
  command = plan
}
