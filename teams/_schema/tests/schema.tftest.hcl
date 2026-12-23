variables {
  projects = {
    "acme:billing" = { name = "Billing" }
    web            = { name = "Web", visibility = "public", tags = ["java"], gate = "Strict", profiles = { java = "Team Java" }, alm = "github", repo = "acme/web", monorepo = true }
  }
}

run "fills_in_the_defaults" {
  command = plan

  assert {
    condition     = jsonencode(output.projects["acme:billing"]) == jsonencode({ access = {}, alm = null, gate = null, links = {}, monorepo = false, name = "Billing", new_code_days = null, permissions = {}, profiles = {}, repo = null, summary_comment_enabled = null, tags = [], visibility = "private", webhooks = {} })
    error_message = "the optional attributes get their defaults: ${jsonencode(output.projects["acme:billing"])}"
  }
  assert {
    condition     = output.projects["web"].repo == "acme/web" && output.projects["web"].monorepo
    error_message = "a full project passes through"
  }
}

run "rejects_an_unknown_tier" {
  command = plan

  variables {
    projects = { web = { name = "Web", access = { developer = ["web"] } } }
  }

  expect_failures = [var.projects]
}

run "rejects_admin_and_unknown_permissions" {
  command = plan

  variables {
    projects = { web = { name = "Web", permissions = { team = ["user", "admin"] } } }
  }

  expect_failures = [var.projects]
}

run "rejects_alm_without_repo" {
  command = plan

  variables {
    projects = { web = { name = "Web", alm = "github" } }
  }

  expect_failures = [var.projects]
}

run "rejects_a_malformed_key_tag_repo_and_visibility" {
  command = plan

  variables {
    projects = { "a b" = { name = "A", tags = ["Java"], alm = "github", repo = "web", visibility = "internal" } }
  }

  expect_failures = [var.projects]
}

run "rejects_a_slash_in_a_gate_name" {
  command = plan

  variables {
    projects = { web = { name = "Web", gate = "a/b" } }
  }

  expect_failures = [var.projects]
}

run "rejects_a_summary_comment_without_a_binding" {
  command = plan

  variables {
    projects = { web = { name = "Web", summary_comment_enabled = false } }
  }

  expect_failures = [var.projects]
}

run "rejects_a_short_group_in_access" {
  command = plan

  variables {
    projects = { web = { name = "Web", access = { viewers = ["qa"] } } }
  }

  expect_failures = [var.projects]
}

run "rejects_a_short_group_in_permissions" {
  command = plan

  variables {
    projects = { web = { name = "Web", permissions = { qa = ["user"] } } }
  }

  expect_failures = [var.projects]
}
