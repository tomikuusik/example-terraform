variable "projects" {
  description = "Project key => { name, visibility } of the projects not onboarded yet (the root's var.unmanaged). Both are used at creation only: the project ignores every later change, so the UI keeps editing it."
  type        = map(object({ name = string, visibility = string }))
  default     = {}
  nullable    = false

  validation {
    condition     = alltrue([for p in values(var.projects) : contains(["public", "private"], p.visibility)])
    error_message = "unmanaged: visibility must be 'public' or 'private': ${join(", ", [for k, p in var.projects : k if !contains(["public", "private"], p.visibility)])}."
  }
  validation {
    condition     = alltrue([for p in values(var.projects) : length(trimspace(p.name)) > 0])
    error_message = "unmanaged: the name is empty: ${join(", ", [for k, p in var.projects : k if length(trimspace(p.name)) == 0])}."
  }
}

variable "rules" {
  description = "What every project of the catch-all gets (the root's local.unmanaged_rules): a guide link, group => project permissions (codeviewer and user left out on public projects, architectureadmin always, as modules/project does), a quality gate name. Unset: not managed."
  type = object({
    link              = optional(object({ name = string, url = string }))
    group_permissions = optional(map(set(string)), {})
    quality_gate      = optional(string)
  })
  default  = {}
  nullable = false

  validation {
    condition     = var.rules.link == null || (length(trimspace(try(var.rules.link.name, ""))) > 0 && !contains(["homepage", "ci", "issue", "scm", "scm_dev"], lower(try(var.rules.link.name, ""))) && can(regex("^[A-Za-z][A-Za-z0-9+.-]*://\\S+$", try(var.rules.link.url, ""))))
    error_message = "unmanaged_rules.link needs a name that is not a built-in link type (homepage, ci, issue, scm, scm_dev) and a URL with a scheme, e.g. https://."
  }
}

variable "prevent_destroy" {
  description = "Refuse to destroy or replace a project (lifecycle prevent_destroy). Only tests set it to false, so their cleanup can destroy what an apply run created."
  type        = bool
  default     = true
  nullable    = false
}
