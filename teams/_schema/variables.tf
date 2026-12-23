variable "projects" {
  type = map(object({
    name       = string
    visibility = optional(string, "private")
    tags       = optional(list(string), [])
    gate       = optional(string)
    profiles   = optional(map(string), {})
    alm        = optional(string)
    repo       = optional(string)
    monorepo   = optional(bool, false)

    summary_comment_enabled = optional(bool)

    access        = optional(map(set(string)), {})
    webhooks      = optional(map(string), {})
    links         = optional(map(string), {})
    permissions   = optional(map(set(string)), {})
    new_code_days = optional(number)
  }))
  description = "Project key => project: the projects of one team, with its team defaults."
  nullable    = false

  validation {
    condition     = alltrue([for key in keys(var.projects) : can(regex("^[A-Za-z0-9_.:-]+$", key)) && !can(regex("^[0-9]+$", key))])
    error_message = "A project key takes letters, digits, - _ . : and at least one non-digit: ${join(", ", [for key in keys(var.projects) : key if !can(regex("^[A-Za-z0-9_.:-]+$", key)) || can(regex("^[0-9]+$", key))])}."
  }
  validation {
    condition     = alltrue([for project in values(var.projects) : trimspace(project.name) != ""])
    error_message = "A project needs a name: ${join(", ", [for key, project in var.projects : key if trimspace(project.name) == ""])}."
  }
  validation {
    condition     = alltrue([for project in values(var.projects) : contains(["private", "public"], project.visibility)])
    error_message = "visibility is private or public: ${join(", ", [for key, project in var.projects : key if !contains(["private", "public"], project.visibility)])}."
  }
  validation {
    condition     = alltrue(flatten([for project in values(var.projects) : [for tag in project.tags : can(regex("^[a-z0-9+#.-]+$", tag))]]))
    error_message = "A tag takes lower-case letters, digits, + # . and -: ${join(", ", [for key, project in var.projects : key if !alltrue([for tag in project.tags : can(regex("^[a-z0-9+#.-]+$", tag))])])}."
  }
  validation {
    condition     = alltrue([for project in values(var.projects) : (project.alm == null) == (project.repo == null)])
    error_message = "alm and repo go together, both or neither: ${join(", ", [for key, project in var.projects : key if(project.alm == null) != (project.repo == null)])}."
  }
  validation {
    condition     = alltrue([for project in values(var.projects) : project.summary_comment_enabled == null || project.alm != null])
    error_message = "summary_comment_enabled belongs to a binding, so it needs alm and repo: ${join(", ", [for key, project in var.projects : key if project.summary_comment_enabled != null && project.alm == null])}."
  }
  validation {
    condition     = alltrue([for project in values(var.projects) : project.repo == null || can(regex("^[^/]+/[^/]+$", project.repo))])
    error_message = "repo is <organization>/<repository>: ${join(", ", [for key, project in var.projects : key if project.repo != null && !can(regex("^[^/]+/[^/]+$", project.repo))])}."
  }
  validation {
    condition     = alltrue([for project in values(var.projects) : !strcontains(join("", compact(concat([project.gate], values(project.profiles)))), "/")])
    error_message = "A gate or profile name with \"/\" cannot be assigned, because the provider splits the association ID on it: ${join(", ", [for key, project in var.projects : key if strcontains(join("", compact(concat([project.gate], values(project.profiles)))), "/")])}."
  }
  validation {
    condition     = alltrue([for project in values(var.projects) : length(setsubtract(keys(project.access), ["ci", "developers", "security", "viewers"])) == 0])
    error_message = "access has the tiers ci, developers, security and viewers: ${join(", ", [for key, project in var.projects : key if length(setsubtract(keys(project.access), ["ci", "developers", "security", "viewers"])) > 0])}."
  }
  validation {
    condition     = alltrue([for project in values(var.projects) : alltrue([for group in concat(keys(project.permissions), flatten(values(project.access))) : length(group) >= 3])])
    error_message = "access and permissions name groups with 3 or more characters, because the provider cannot look up a shorter name and every later plan would fail: ${join(", ", [for key, project in var.projects : key if !alltrue([for group in concat(keys(project.permissions), flatten(values(project.access))) : length(group) >= 3])])}."
  }
  validation {
    condition     = alltrue([for project in values(var.projects) : length(setsubtract(flatten(values(project.permissions)), ["codeviewer", "issueadmin", "scan", "securityhotspotadmin", "user"])) == 0])
    error_message = "permissions gives a group codeviewer, issueadmin, scan, securityhotspotadmin or user; admin comes from a permission template only: ${join(", ", [for key, project in var.projects : key if length(setsubtract(flatten(values(project.permissions)), ["codeviewer", "issueadmin", "scan", "securityhotspotadmin", "user"])) > 0])}."
  }
}
