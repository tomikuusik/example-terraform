mock_provider "sonarqube" {}

variables {
  adopt = {}
}

override_module {
  target = module.platform_data
  outputs = {
    quality_profiles = {
      java = {
        Base = { parent = "Sonar way", activate = { "java:S100" = { severity = "MAJOR" } } }
        Team = { parent = "Base", deactivate = ["java:S100"] }
      }
    }
  }
}

run "the_data_reaches_the_quality_profiles_module" {
  command = plan

  assert {
    condition     = keys(module.quality_profiles.quality_profiles) == ["java/Base", "java/Team"]
    error_message = "the profiles of data/platform: ${jsonencode(keys(module.quality_profiles.quality_profiles))}"
  }
  assert {
    condition     = module.quality_profiles.depths == { "java/Base" = 0, "java/Team" = 1 }
    error_message = "with their rules, by inheritance depth: ${jsonencode(module.quality_profiles.depths)}"
  }
}
