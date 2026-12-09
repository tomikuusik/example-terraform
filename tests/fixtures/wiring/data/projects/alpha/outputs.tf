output "projects" {
  description = "Project key => key of the created project."
  value = {
    "acme:alpha-api" = module.acme_alpha_api.key
  }
}

output "resolved" {
  description = "Project key => what the conventions made of it (tags, permissions)."
  value = {
    "acme:alpha-api" = module.acme_alpha_api.resolved
  }
}
