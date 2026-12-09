mock_provider "sonarqube" {}

variables {
  own = jsondecode(file("terraform.auto.tfvars.json"))
}

run "plan" {
  command = plan

  assert {
    condition = alltrue([for name, merged in {
      settings        = local.settings
      multi_settings  = local.multi_settings
      field_settings  = local.field_settings
      permission_sets = local.permission_sets
      standard_groups = local.standard_groups
    } : jsonencode(sort(keys(merged))) == jsonencode(sort([for k, v in merge(try(local.base[name], {}), try(var.own[name], {})) : k if v != null]))])
    error_message = "one resource per key of the base and of this root, null removes: ${jsonencode(keys(local.settings))}"
  }
  assert {
    condition     = alltrue([for k, v in try(var.own.settings, {}) : v == null || local.settings[k] == v])
    error_message = "this root's settings win: ${jsonencode(local.settings)}"
  }
  assert {
    condition     = jsonencode(module.platform.conventions.standard_groups) == jsonencode(local.standard_groups) && jsonencode(module.platform.conventions.permission_sets) == jsonencode(local.permission_sets)
    error_message = "the platform gets the merged permission sets and standard groups: ${jsonencode(module.platform.conventions)}"
  }
  assert {
    condition     = jsonencode(module.platform.conventions.standard_tags) == jsonencode(local.standard_tags) && module.platform.conventions.key_pattern == local.project_key_pattern
    error_message = "the platform gets the standard tags and the key pattern: ${jsonencode(module.platform.conventions)}"
  }
  assert {
    condition     = jsonencode(module.platform.alm_keys) == jsonencode(concat(sort([for k, v in local.alm : k if try(v.managed, true)]), sort([for k, v in local.alm : k if !try(v.managed, true)])))
    error_message = "one sonarqube_alm_github per managed integration: ${jsonencode(module.platform.alm_keys)}"
  }
  assert {
    condition     = local.sonar_host == var.own.sonar_host && local.sonar_host == local.prod_host
    error_message = "main's own host: ${local.sonar_host}"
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
    unmanaged_rules = { quality_gate = "Strict", group_permissions = { viewers = ["codeviewer", "user"] } }
  }
  assert {
    condition     = output.unmanaged_checked
    error_message = "a root with a catch-all map plans (the module overridden: the mock provider cannot import), no key also in a team folder"
  }
}
