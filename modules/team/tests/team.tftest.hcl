mock_provider "sonarqube" {}

variables {
  name     = "alpha"
  gate     = { name = "Standard" }
  profiles = [{ language = "java", name = "Company Java" }, { language = "py", name = "Company Python" }]

  projects = {
    "alpha:plain" = { name = "Plain" }
    "alpha:own" = {
      name     = "Own"
      gate     = { name = "Strict" }
      profiles = [{ language = "java", name = "Alpha Java" }]
      access   = { auditors = "viewers" }
    }
  }
}

run "a_project_has_what_the_team_has_unless_it_says_otherwise" {
  command = plan

  assert {
    condition     = alltrue([for project in sonarqube_project.this : project.visibility == "private" && project.tags == tolist(["team-alpha"])])
    error_message = "private, with the tag of the team"
  }
  assert {
    condition     = output.gates == { "alpha:own" = "Strict", "alpha:plain" = "Standard" }
    error_message = "gates: ${jsonencode(output.gates)}"
  }
  assert {
    condition     = output.profiles == { "alpha:own/java" = "Alpha Java", "alpha:own/py" = "Company Python", "alpha:plain/java" = "Company Java", "alpha:plain/py" = "Company Python" }
    error_message = "profiles, per language: ${jsonencode(output.profiles)}"
  }
  assert {
    condition = jsonencode(output.access) == jsonencode({
      "alpha:own/alpha-ci"           = ["scan"]
      "alpha:own/alpha-developers"   = ["codeviewer", "issueadmin", "user"]
      "alpha:own/auditors"           = ["user"]
      "alpha:plain/alpha-ci"         = ["scan"]
      "alpha:plain/alpha-developers" = ["codeviewer", "issueadmin", "user"]
    })
    error_message = "access: ${jsonencode(output.access)}"
  }
  assert {
    condition     = output.portfolio.key == "team-alpha" && toset(output.portfolio.selected_projects[*].project_key) == toset(["alpha:own", "alpha:plain"])
    error_message = "the portfolio has every project"
  }
}

run "rejects_admin" {
  command = plan

  variables {
    projects = { "alpha:plain" = { name = "Plain", access = { alpha-developers = "admin" } } }
  }

  expect_failures = [var.projects]
}

run "rejects_an_upper_case_team" {
  command = plan

  variables {
    name = "Alpha"
  }

  expect_failures = [var.name]
}
