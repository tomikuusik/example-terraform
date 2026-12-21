mock_provider "sonarqube" {}

variables {
  key     = "acme:billing"
  project = { name = "Billing" }
}

run "a_project_alone" {
  command = plan

  assert {
    condition     = sonarqube_project.this.project == "acme:billing" && sonarqube_project.this.name == "Billing" && sonarqube_project.this.visibility == "private"
    error_message = "the project, private by default"
  }
  assert {
    condition     = length(sonarqube_qualitygate_project_association.this) + length(sonarqube_qualityprofile_project_association.this) + length(sonarqube_github_binding.this) == 0
    error_message = "no gate, profile or binding is managed unless the data names one"
  }
}

run "every_attribute_reaches_its_resource" {
  command = plan

  variables {
    project = {
      name       = "Billing"
      team       = "alpha"
      visibility = "public"
      tags       = ["java", "team-alpha"]
      gate       = "Strict"
      profiles   = { java = "Team Java", py = "Team" }
      alm        = "github"
      repo       = "acme/billing"
      monorepo   = true

      summary_comment_enabled = false
    }
  }

  assert {
    condition     = sonarqube_project.this.visibility == "public" && sonarqube_project.this.tags == tolist(["java", "team-alpha"])
    error_message = "visibility and tags"
  }
  assert {
    condition     = sonarqube_qualitygate_project_association.this[0].gatename == "Strict"
    error_message = "the gate association"
  }
  assert {
    condition     = keys(sonarqube_qualityprofile_project_association.this) == ["java", "py"] && sonarqube_qualityprofile_project_association.this["java"].quality_profile == "Team Java"
    error_message = "one profile association per language"
  }
  assert {
    condition     = sonarqube_github_binding.this[0].alm_setting == "github" && sonarqube_github_binding.this[0].repository == "acme/billing" && sonarqube_github_binding.this[0].monorepo == "true" && sonarqube_github_binding.this[0].summary_comment_enabled == "false"
    error_message = "the GitHub binding"
  }
}
