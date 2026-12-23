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
    error_message = "Every project is private and has the tag of its team."
  }
  assert {
    condition     = { for key, gate in sonarqube_qualitygate_project_association.this : key => gate.gatename } == { "alpha:own" = "Strict", "alpha:plain" = "Standard" }
    error_message = "The gate of a project comes before that of its team."
  }
  assert {
    condition     = { for key, profile in sonarqube_qualityprofile_project_association.this : key => profile.quality_profile } == { "alpha:own/java" = "Alpha Java", "alpha:own/py" = "Company Python", "alpha:plain/java" = "Company Java", "alpha:plain/py" = "Company Python" }
    error_message = "A project that names a profile for one language keeps those of its team for the others."
  }
  assert {
    condition = jsonencode({ for key, grant in sonarqube_permissions.this : key => grant.permissions }) == jsonencode({
      "alpha:own/alpha-ci"           = ["scan"]
      "alpha:own/alpha-developers"   = ["codeviewer", "issueadmin", "user"]
      "alpha:own/auditors"           = ["user"]
      "alpha:plain/alpha-ci"         = ["scan"]
      "alpha:plain/alpha-developers" = ["codeviewer", "issueadmin", "user"]
    })
    error_message = "Another group comes on top of the groups of the team."
  }
  assert {
    condition     = alltrue([for project in sonarqube_project.this : contains(project.tags, one(sonarqube_portfolio.this.tags))])
    error_message = "The portfolio selects by a tag that every project of the team has."
  }
}

run "a_team_may_have_no_project" {
  command = plan

  variables {
    projects = {}
  }

  assert {
    condition     = sonarqube_portfolio.this.selection_mode == "TAGS"
    error_message = "The provider refuses a manual portfolio without a project, and with it every plan of the environment."
  }
}

run "a_project_cannot_weaken_the_groups_of_its_team" {
  command = plan

  variables {
    projects = { "alpha:plain" = { name = "Plain", access = { alpha-developers = "viewers" } } }
  }

  assert {
    condition     = contains(sonarqube_permissions.this["alpha:plain/alpha-developers"].permissions, "issueadmin")
    error_message = "The developers of the team lost their tier."
  }
}

run "a_public_project_lists_no_permission_that_everyone_has" {
  command = plan

  variables {
    projects = { "alpha:open" = { name = "Open", public = true, tags = ["web", "api"], access = { auditors = "viewers", leads = "security" } } }
  }

  assert {
    condition     = sonarqube_project.this["alpha:open"].visibility == "public" && sonarqube_project.this["alpha:open"].tags == tolist(["api", "team-alpha", "web"])
    error_message = "The project is public, and its tags come on top of that of the team, sorted."
  }
  assert {
    condition = jsonencode({ for key, grant in sonarqube_permissions.this : key => grant.permissions }) == jsonencode({
      "alpha:open/alpha-ci/public"         = ["scan"]
      "alpha:open/alpha-developers/public" = ["issueadmin"]
      "alpha:open/leads/public"            = ["securityhotspotadmin"]
    })
    error_message = "Without codeviewer and user, without a group that has nothing else, and with a key that changes with the visibility."
  }
}

run "rejects_a_group_that_the_provider_cannot_look_up" {
  command = plan

  variables {
    projects = { "alpha:plain" = { name = "Plain", access = { qa = "viewers" } } }
  }

  expect_failures = [var.projects]
}

run "rejects_an_upper_case_tag" {
  command = plan

  variables {
    projects = { "alpha:plain" = { name = "Plain", tags = ["Web"] } }
  }

  expect_failures = [var.projects]
}

run "rejects_admin" {
  command = plan

  variables {
    projects = { "alpha:plain" = { name = "Plain", access = { leads = "admin" } } }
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
