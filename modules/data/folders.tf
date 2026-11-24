# The folder tree under projects/ (and extra_projects_dirs, and var.folders): per folder path, the
# defaults its projects inherit and the application or portfolio made of what is below it.
locals {
  project_roots       = concat(["${var.data_dir}/projects"], var.extra_projects_dirs)
  folder_path_pattern = "^[^/.][^/]*(/[^/.][^/]*)*$"
  folder_attributes   = ["path", "defaults", "application", "portfolio", "projects"]
  folder_file_kinds   = ["defaults", "application", "portfolio"]

  folder_fields = {
    defaults    = local.inheritable_fields
    application = ["key", "name", "description", "visibility", "tags"]
    portfolio   = ["key", "name", "description", "visibility"]
  }
  required_folder_fields = {
    defaults    = []
    application = ["key", "name"]
    portfolio   = ["key", "name", "description"]
  }

  folder_files_on_disk = flatten([
    for root in local.project_roots : [
      for file in fileset(root, "*/**/_{defaults,application,portfolio}.yml") : {
        path   = dirname(file)
        kind   = trimsuffix(trimprefix(basename(file), "_"), ".yml")
        source = "${root}/${file}"
        value  = yamldecode(file("${root}/${file}"))
      }
    ]
  ])
  folder_files_in_hcl = flatten([
    for index, folder in var.folders : [
      for kind in local.folder_file_kinds : {
        path   = folder.path
        kind   = kind
        source = "folders[${index}].${kind}"
        value  = folder[kind]
      } if try(folder[kind], null) != null
    ]
  ])
  folder_files = concat(local.folder_files_on_disk, local.folder_files_in_hcl)

  # Grouped, so a folder file given twice is reported instead of failing here.
  folder_files_by_id     = { for f in local.folder_files : "${f.path}/_${f.kind}" => f... }
  duplicate_folder_files = { for id, files in local.folder_files_by_id : id => files[*].source if length(files) > 1 }

  folder_defaults     = { for id, files in local.folder_files_by_id : files[0].path => files[0].value if files[0].kind == "defaults" }
  folder_applications = { for id, files in local.folder_files_by_id : files[0].path => files[0].value if files[0].kind == "application" }
  folder_portfolios   = { for id, files in local.folder_files_by_id : files[0].path => files[0].value if files[0].kind == "portfolio" }

  invalid_folder_files = flatten([
    for f in local.folder_files : concat(
      [for field in keys(f.value) : "${f.source}: unknown field ${field}" if !contains(local.folder_fields[f.kind], field)],
      [for field in local.required_folder_fields[f.kind] : "${f.source}: ${field} is required" if !contains(keys(f.value), field)],
    )
  ])
}
