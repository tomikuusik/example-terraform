# tofu test (from modules/data, mise run modules:test): the folder tree in tests/hierarchy -
# payments (defaults, portfolio) / checkout (defaults) / web (application) - and folders given in HCL.
variables {
  data_dir = "tests/hierarchy"
}

run "inheritance" {
  command = plan

  assert {
    condition     = jsonencode(output.projects["acme:checkout-ui"].tags) == jsonencode(["payments", "ui"])
    error_message = "tags: the union of every folder and the project, outermost first: ${jsonencode(output.projects["acme:checkout-ui"].tags)}"
  }
  assert {
    condition     = jsonencode(output.projects["acme:checkout-ui"].settings) == jsonencode({ "sonar.a" = "1", "sonar.b" = "2" })
    error_message = "maps: merged key by key, the inner folder wins: ${jsonencode(output.projects["acme:checkout-ui"].settings)}"
  }
  assert {
    condition     = output.projects["acme:checkout-ui"].visibility == "private" && output.projects["acme:checkout-api"].visibility == "public"
    error_message = "scalars: the inner folder wins over the outer one, the project file over both"
  }
  assert {
    condition     = jsonencode(output.projects["acme:checkout-tools"].group_roles) == jsonencode({ "Checkout Devs" = "developer" }) && length(output.projects["acme:billing"].group_roles) == 0
    error_message = "a folder's defaults reach only the projects below it"
  }
  assert {
    condition     = output.projects["acme:checkout-ui"].folder == "payments/checkout/web"
    error_message = "folder: the project's folder path: ${output.projects["acme:checkout-ui"].folder}"
  }
}

run "views_from_folders" {
  command = plan

  assert {
    condition     = jsonencode(output.views.applications["checkout-web"].projects) == jsonencode(["acme:checkout-api", "acme:checkout-ui"]) && output.views.applications["checkout-web"].name == "Checkout Web"
    error_message = "a folder application holds the projects below it: ${jsonencode(output.views.applications["checkout-web"])}"
  }
  assert {
    condition     = jsonencode(output.views.portfolios.payments.applications) == jsonencode(["checkout-web"]) && jsonencode(output.views.portfolios.payments.projects) == jsonencode(["acme:checkout-tools"])
    error_message = "a folder portfolio holds the applications below it and the projects in none of them: ${jsonencode(output.views.portfolios.payments)}"
  }
  assert {
    condition     = jsonencode(output.views.applications.everything.projects) == jsonencode(["acme:billing", "acme:checkout-ui"])
    error_message = "applications/ files stay: ${jsonencode(output.views.applications.everything)}"
  }
}

run "excluded_project_leaves_folder_views" {
  command = plan
  variables {
    exclude_projects = ["acme:checkout-ui"]
  }
  assert {
    condition     = jsonencode(output.views.applications["checkout-web"].projects) == jsonencode(["acme:checkout-api"])
    error_message = "an excluded project is in no view: ${jsonencode(output.views.applications["checkout-web"].projects)}"
  }
}

run "folders_in_hcl" {
  command = plan
  variables {
    folders = [{
      path        = "payments/checkout/mobile"
      defaults    = { tags = ["mobile"] }
      application = { key = "checkout-mobile", name = "Checkout Mobile" }
      projects    = { "acme:checkout-app" = { name = "Checkout App" } }
    }]
  }
  assert {
    condition     = jsonencode(output.projects["acme:checkout-app"].tags) == jsonencode(["payments", "mobile"]) && output.projects["acme:checkout-app"].settings["sonar.b"] == "2"
    error_message = "an HCL folder joins the file tree and inherits its folders: ${jsonencode(output.projects["acme:checkout-app"])}"
  }
  assert {
    condition     = jsonencode(output.views.applications["checkout-mobile"].projects) == jsonencode(["acme:checkout-app"]) && jsonencode(output.views.portfolios.payments.applications) == jsonencode(["checkout-mobile", "checkout-web"])
    error_message = "an HCL application is a folder application: ${jsonencode(output.views.portfolios.payments)}"
  }
  assert {
    condition     = output.projects["acme:checkout-app"].source == "folders[0].projects[\"acme:checkout-app\"]"
    error_message = "source names where the project is defined: ${output.projects["acme:checkout-app"].source}"
  }
}

run "folder_file_twice" {
  command = plan
  variables {
    folders = [{ path = "payments", defaults = { tags = ["again"] } }]
  }
  expect_failures = [output.projects]
}

run "project_key_twice" {
  command = plan
  variables {
    folders = [{ path = "billing", projects = { "acme:billing" = { name = "Billing again" } } }]
  }
  expect_failures = [output.projects]
}

run "unknown_folder_field" {
  command = plan
  variables {
    folders = [{ path = "billing", application = { key = "billing", name = "Billing", projects = ["acme:billing"] } }]
  }
  expect_failures = [output.projects]
}

run "missing_folder_field" {
  command = plan
  variables {
    folders = [{ path = "billing", portfolio = { key = "billing", name = "Billing" } }]
  }
  expect_failures = [output.projects]
}

run "unknown_project_field" {
  command = plan
  variables {
    folders = [{ path = "billing", projects = { "acme:pay" = { name = "Pay", quality_gatee = "strict" } } }]
  }
  expect_failures = [output.projects]
}

run "application_key_of_a_file" {
  command = plan
  variables {
    folders = [{ path = "billing", application = { key = "everything", name = "Everything again" } }]
  }
  expect_failures = [output.views]
}

run "application_key_twice" {
  command = plan
  variables {
    folders = [{ path = "billing", application = { key = "checkout-web", name = "Billing" } }]
  }
  expect_failures = [output.views]
}

run "view_key_of_a_project" {
  command = plan
  variables {
    folders = [{ path = "billing", application = { key = "acme:billing", name = "Billing" } }]
  }
  expect_failures = [output.views]
}

run "nested_portfolio" {
  command = plan
  variables {
    folders = [{ path = "payments/checkout", portfolio = { key = "checkout", name = "Checkout", description = "Team Checkout" } }]
  }
  expect_failures = [output.views]
}

run "folder_path" {
  command = plan
  variables {
    folders = [{ path = "../outside" }]
  }
  expect_failures = [var.folders]
}

run "folder_attribute" {
  command = plan
  variables {
    folders = [{ path = "billing", default = { tags = ["x"] } }]
  }
  expect_failures = [var.folders]
}
