# The plan itself is a test too: every gate, profile and project that a team refers to exists.

mock_provider "sonarqube" {}

variables {
  sonarqube_token          = "unused"
  mobile_ci_webhook_secret = "unused"
}

run "the_folders_in_teams" {
  command = plan

  assert {
    condition = (
      sort(flatten(regexall("(?m)^  source += \"../../teams/([^\"]+)\"", file("${path.root}/main.tf")))) ==
      sort([for file in fileset("${path.root}/../../teams", "*/main.tf") : dirname(file)])
    )
    error_message = "environments/test/main.tf calls every folder of teams/ once: a folder that nothing calls is not managed, and a second call creates its projects again."
  }
  assert {
    condition     = !anytrue([for file in fileset("${path.root}/../../teams", "**/*.{tf,tf.json,tofu,tofu.json}") : strcontains(file("${path.root}/../../teams/${file}"), "sonarqube_permission")])
    error_message = "A team gives access through modules/team only, which has no tier with admin."
  }
}
