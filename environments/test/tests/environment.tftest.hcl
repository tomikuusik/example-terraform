# The plan itself is a test too: every gate, profile and project that a team refers to exists.

mock_provider "sonarqube" {}

variables {
  sonarqube_token          = "unused"
  mobile_ci_webhook_secret = "unused"
}

run "the_folders_in_teams" {
  command = plan

  assert {
    condition = length(setsubtract(
      [for file in fileset("${path.root}/../../teams", "*/main.tf") : dirname(file)],
      flatten(regexall("(?m)^module \"([^\"]+)\"", file("${path.root}/main.tf"))),
    )) == 0
    error_message = "A folder in teams/ has no module call of the same name in environments/test/main.tf, so nothing manages it."
  }
  assert {
    condition     = !anytrue([for file in fileset("${path.root}/../../teams", "**/*.{tf,tf.json,tofu,tofu.json}") : strcontains(file("${path.root}/../../teams/${file}"), "sonarqube_permission")])
    error_message = "A team gives access through modules/team only, which has no tier with admin."
  }
}
