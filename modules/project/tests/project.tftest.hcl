mock_provider "sonarqube" {}

variables {
  key  = "acme:billing"
  name = "Billing"
}

run "a_project_alone" {
  command = plan

  assert {
    condition     = sonarqube_project.this.project == "acme:billing" && sonarqube_project.this.name == "Billing" && sonarqube_project.this.visibility == "private"
    error_message = "the project, private by default"
  }
  assert {
    condition     = (sonarqube_qualitygate_project_association.this == null ? 0 : 1) + length(sonarqube_qualityprofile_project_association.this) + (sonarqube_github_binding.this == null ? 0 : 1) + length(sonarqube_webhook.this) + length(sonarqube_project_links.this) + length(sonarqube_permissions.this) + (sonarqube_new_code_periods.this == null ? 0 : 1) == 0
    error_message = "nothing else is managed unless the data names it"
  }
}

run "every_attribute_reaches_its_resource" {
  command = plan

  variables {
    visibility              = "public"
    tags                    = ["java", "team-alpha"]
    gate                    = "Strict"
    profiles                = { java = "Team Java", py = "Team" }
    alm                     = "github"
    repo                    = "acme/billing"
    monorepo                = true
    summary_comment_enabled = false
    webhooks                = { CI = "https://ci.example.com/hook" }
    links                   = { Docs = "https://docs.example.com" }
    permissions             = { fraud-analysis = ["user", "codeviewer"] }
    new_code_days           = 30
  }

  assert {
    condition     = sonarqube_webhook.this["CI"].url == "https://ci.example.com/hook" && sonarqube_project_links.this["Docs"].url == "https://docs.example.com"
    error_message = "a webhook and a link by name"
  }
  assert {
    condition     = sonarqube_permissions.this["fraud-analysis"].permissions == toset(["user", "codeviewer"]) && sonarqube_new_code_periods.this.value == "30"
    error_message = "the access of a group and the new code definition"
  }

  assert {
    condition     = sonarqube_project.this.visibility == "public" && sonarqube_project.this.tags == tolist(["java", "team-alpha"])
    error_message = "visibility and tags"
  }
  assert {
    condition     = sonarqube_qualitygate_project_association.this.gatename == "Strict"
    error_message = "the gate association"
  }
  assert {
    condition     = keys(sonarqube_qualityprofile_project_association.this) == ["java", "py"] && sonarqube_qualityprofile_project_association.this["java"].quality_profile == "Team Java"
    error_message = "one profile association per language"
  }
  assert {
    condition     = sonarqube_github_binding.this.alm_setting == "github" && sonarqube_github_binding.this.repository == "acme/billing" && sonarqube_github_binding.this.monorepo == "true" && sonarqube_github_binding.this.summary_comment_enabled == "false"
    error_message = "the GitHub binding"
  }
}
