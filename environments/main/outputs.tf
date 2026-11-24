output "projects_resolved" {
  description = "Final merged config per project."
  # The stack's (standard groups and tags added) over the data module's (which keeps team and file).
  value = { for k, p in module.stack.projects_resolved : k => merge(module.data.projects[k], p) }
}
