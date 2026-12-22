mock_provider "sonarqube" {}

variables {
  quality_profiles = {
    java = {
      Base = {
        built_in_parent = "Sonar way"
        editors         = { groups = ["leads"], users = ["alice"] }
        activate        = { "java:S100" = { severity = "MAJOR", params = { format = "x", max = "3" } }, "java:S101" = {} }
        deactivate      = ["java:S200"]
      }
      Team = {
        parent     = "Base"
        deactivate = ["java:S100"]
      }
      "Team strict" = {
        parent   = "Team"
        activate = { "java:S100" = {} }
      }
    }
    py = { Team = {} }
  }
}

run "one_profile_per_language_and_name" {
  command = plan

  assert {
    condition     = keys(sonarqube_qualityprofile.this) == ["java/Base", "java/Team", "java/Team strict", "py/Team"] && sonarqube_qualityprofile.this["java/Team strict"].language == "java"
    error_message = "one profile per <language>/<name>: ${jsonencode(keys(sonarqube_qualityprofile.this))}"
  }
  assert {
    condition     = keys(sonarqube_qualityprofile_usergroup_association.this) == ["java/Base/group:leads", "java/Base/user:alice"]
    error_message = "one editor grant per group and user: ${jsonencode(keys(sonarqube_qualityprofile_usergroup_association.this))}"
  }
}

run "rules_are_grouped_by_inheritance_depth" {
  command = plan

  assert {
    condition     = output.depths == { "java/Base" = 0, "java/Team" = 1, "java/Team strict" = 2, "py/Team" = 0 }
    error_message = "a profile without a managed parent has depth 0, its child 1, its grandchild 2: ${jsonencode(output.depths)}"
  }
  assert {
    condition     = keys(module.rules_depth_0) == ["java/Base", "py/Team"] && keys(module.rules_depth_1) == ["java/Team"] && keys(module.rules_depth_2) == ["java/Team strict"]
    error_message = "one rules module per profile, in the module of its depth"
  }
  assert {
    condition     = local.revision_1["java/Team"] != local.revision_0["java/Base"] && length(local.revision_2["java/Team strict"]) == 40
    error_message = "each profile has a revision of its own rules and of its ancestors'"
  }
}

run "a_revision_covers_the_rules_of_every_ancestor" {
  command = plan

  assert {
    condition     = local.revision_0["java/Base"] == sha1(jsonencode(local.rules["java/Base"]))
    error_message = "a profile of depth 0: the hash of its own rules"
  }
  assert {
    condition     = local.revision_1["java/Team"] == sha1(jsonencode([local.rules["java/Team"], local.revision_0["java/Base"]]))
    error_message = "a child: its own rules and its parent's revision, so a rule change of the parent applies the child's rules again"
  }
  assert {
    condition     = local.revision_2["java/Team strict"] == sha1(jsonencode([local.rules["java/Team strict"], local.revision_1["java/Team"]]))
    error_message = "a grandchild: its own rules and its parent's revision, which holds the grandparent's"
  }
  assert {
    condition     = module.rules_depth_1["java/Team"].ancestors == local.revision_0["java/Base"] && module.rules_depth_0["java/Base"].ancestors == ""
    error_message = "each rules module gets the revision of its parent, a profile of depth 0 none"
  }
}

run "rejects_two_default_profiles_of_a_language" {
  command = plan

  variables {
    quality_profiles = { java = { A = { is_default = true }, B = { is_default = true } }, py = { A = { is_default = true } } }
  }

  expect_failures = [var.quality_profiles]
}

run "rejects_a_rule_that_is_activated_and_deactivated" {
  command = plan

  variables {
    quality_profiles = { java = { A = { activate = { "java:S1" = {} }, deactivate = ["java:S1"] } } }
  }

  expect_failures = [var.quality_profiles]
}

run "rejects_a_loop_of_parents" {
  command = plan

  variables {
    quality_profiles = { java = { A = { parent = "B" }, B = { parent = "A" } } }
  }

  expect_failures = [output.depths]
}
