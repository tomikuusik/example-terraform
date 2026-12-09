output "projects" {
  description = "Project key => key of the created project."
  value = {
    "acme:beta-web" = module.acme_beta_web.key
  }
}

output "resolved" {
  description = "Project key => what the conventions made of it (tags, permissions)."
  value = {
    "acme:beta-web" = module.acme_beta_web.resolved
  }
}
