output "projects" {
  description = "Project key => key of the created project."
  value = {
    "example:demo" = module.example_demo.key
  }
}

output "resolved" {
  description = "Project key => what the conventions made of it (tags, permissions)."
  value = {
    "example:demo" = module.example_demo.resolved
  }
}
