# Applications and portfolios: one per file in applications/ and portfolios/, and one per folder with an
# _application or _portfolio. A folder application holds the projects below it; a folder portfolio holds
# the folder applications below it and the projects below it that are in none of them.
locals {
  view_kinds = ["applications", "portfolios"]

  view_files = {
    for kind in local.view_kinds : kind => {
      for file in fileset("${var.data_dir}/${kind}", "*.yaml") :
      trimsuffix(file, ".yaml") => yamldecode(file("${var.data_dir}/${kind}/${file}"))
    }
  }
  views_from_files = {
    for kind, views in local.view_files : kind => {
      for key, view in views : key => merge(view, {
        projects = [for project in try(view.projects, []) : project if !contains(var.exclude_projects, project)]
      })
    }
  }

  # Grouped, so a key given twice is reported instead of failing here.
  application_folders_by_key = { for path, application in local.folder_applications : lookup(application, "key", path) => path... }
  portfolio_folders_by_key   = { for path, portfolio in local.folder_portfolios : lookup(portfolio, "key", path) => path... }

  view_folders = distinct(concat(keys(local.folder_applications), keys(local.folder_portfolios)))
  projects_below = {
    for path in local.view_folders : path => [
      for key, project in local.projects : key if project.folder == path || startswith(project.folder, "${path}/")
    ]
  }
  applications_below = {
    for path in keys(local.folder_portfolios) : path => [
      for application_path in keys(local.folder_applications) : application_path
      if application_path == path || startswith(application_path, "${path}/")
    ]
  }

  applications_from_folders = {
    for key, paths in local.application_folders_by_key : key => merge(
      { for field, value in local.folder_applications[paths[0]] : field => value if field != "key" },
      { projects = local.projects_below[paths[0]] },
    )
  }
  portfolios_from_folders = {
    for key, paths in local.portfolio_folders_by_key : key => merge(
      { for field, value in local.folder_portfolios[paths[0]] : field => value if field != "key" },
      {
        applications = [for path in local.applications_below[paths[0]] : lookup(local.folder_applications[path], "key", path)]
        projects = [
          for project in local.projects_below[paths[0]] : project
          if !contains(flatten([for path in local.applications_below[paths[0]] : local.projects_below[path]]), project)
        ]
      },
    )
  }

  views = {
    applications = merge(local.views_from_files.applications, local.applications_from_folders)
    portfolios   = merge(local.views_from_files.portfolios, local.portfolios_from_folders)
  }

  duplicate_view_keys = concat(
    [
      for key, paths in local.application_folders_by_key : "application ${key}: ${join(", ", concat(paths, contains(keys(local.view_files.applications), key) ? ["applications/${key}.yaml"] : []))}"
      if length(paths) > 1 || contains(keys(local.view_files.applications), key)
    ],
    [
      for key, paths in local.portfolio_folders_by_key : "portfolio ${key}: ${join(", ", concat(paths, contains(keys(local.view_files.portfolios), key) ? ["portfolios/${key}.yaml"] : []))}"
      if length(paths) > 1 || contains(keys(local.view_files.portfolios), key)
    ],
  )
  view_keys_of_projects = [
    for key in concat(keys(local.views.applications), keys(local.views.portfolios)) : key if contains(keys(local.project_files_by_key), key)
  ]
  # The provider has no sub-portfolios: an inner one would repeat what the outer one holds.
  nested_portfolios = [
    for path in keys(local.folder_portfolios) : path
    if anytrue([for outer in keys(local.folder_portfolios) : startswith(path, "${outer}/")])
  ]
}
