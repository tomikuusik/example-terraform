mock_provider "sonarqube" {}

run "plan" {
  command = plan

  assert {
    condition     = jsonencode(module.platform.conventions.standard_groups) == jsonencode(var.standard_groups) && jsonencode(module.platform.conventions.permission_sets) == jsonencode(var.permission_sets)
    error_message = "the platform gets the permission sets and standard groups: ${jsonencode(module.platform.conventions)}"
  }
  assert {
    condition     = jsonencode(module.platform.conventions.standard_tags) == jsonencode(var.standard_tags) && module.platform.conventions.key_pattern == var.project_key_pattern
    error_message = "the platform gets the standard tags and the key pattern: ${jsonencode(module.platform.conventions)}"
  }
  assert {
    condition     = jsonencode(module.platform.alm_keys) == jsonencode(concat(sort([for k, v in var.alm : k if try(v.managed, true)]), sort([for k, v in var.alm : k if !try(v.managed, true)])))
    error_message = "one sonarqube_alm_github per managed integration: ${jsonencode(module.platform.alm_keys)}"
  }
  assert {
    condition     = var.sonar_host == local.prod_host
    error_message = "main's own host: ${var.sonar_host}"
  }
  assert {
    condition     = jsonencode(keys(output.projects_resolved)) == jsonencode(keys(local.projects))
    error_message = "every project of data/projects, through teams.tf: ${jsonencode(keys(output.projects_resolved))}"
  }
}

run "unmanaged" {
  command = plan
  override_module {
    target  = module.unmanaged
    outputs = { keys = [] }
  }
  variables {
    unmanaged = {
      "acme:a" = { name = "A", visibility = "private" }
      "acme:b" = { name = "B", visibility = "public" }
    }
  }
  assert {
    condition     = output.unmanaged_checked
    error_message = "a root with a catch-all map plans (the module overridden: the mock provider cannot import), no key also in a team folder"
  }
}
