variable "gate" {
  type        = object({ name = string })
  description = "The quality gate of its projects: a sonarqube_qualitygate of the platform or of the team."
  nullable    = false
}

variable "name" {
  type        = string
  description = "The name of the team, that of its folder: its groups are <name>-developers and <name>-ci."
  nullable    = false

  validation {
    condition     = can(regex("^[a-z0-9-]+$", var.name))
    error_message = "The name of a team is part of a tag, and SonarQube takes lower case only: a-z, 0-9 and -."
  }
}

variable "profiles" {
  type        = list(object({ language = string, name = string }))
  description = "The quality profiles of its projects, one per language: instances of modules/quality_profile."
  default     = []
  nullable    = false
}

variable "projects" {
  type = map(object({
    name     = string
    gate     = optional(object({ name = string }))
    profiles = optional(list(object({ language = string, name = string })), [])
    access   = optional(map(string), {})
    public   = optional(bool, false)
    tags     = optional(list(string), [])
  }))
  description = "Project key => name, and what differs from the team: gate, profiles (per language), access (another group => tier: ci, developers, security, viewers), public, tags (on top of that of the team)."
  nullable    = false

  validation {
    condition     = alltrue(flatten([for project in var.projects : [for tier in values(project.access) : contains(keys(local.tiers), tier)]]))
    error_message = "Team ${var.name}: a tier is ${join(", ", keys(local.tiers))}. None of them has admin: a project is changed in the code only."
  }
  validation {
    condition     = alltrue(flatten([for project in var.projects : [for group in keys(project.access) : length(group) >= 3]]))
    error_message = "Team ${var.name}: a group in access has 3 or more characters. The provider cannot look up a shorter name, and every later plan would fail."
  }
  validation {
    condition     = alltrue([for project in var.projects : length(setintersection(keys(project.access), ["${var.name}-ci", "${var.name}-developers"])) == 0])
    error_message = "Team ${var.name}: access is for other groups. ${var.name}-ci and ${var.name}-developers have the same tier on every project of the team."
  }
  validation {
    condition     = !anytrue([for project in var.projects : contains(keys(project.access), "sonar-administrators")])
    error_message = "Team ${var.name}: sonar-administrators has its access from the permission template. A tier would take admin away from it, and then no plan can read the project."
  }
  validation {
    condition     = alltrue(flatten([for project in var.projects : [for tag in project.tags : !startswith(tag, "team-")]]))
    error_message = "Team ${var.name}: a tag that starts with team- puts the project into the portfolio of that team. The module sets the one of this team."
  }
  validation {
    condition     = alltrue(flatten([for project in var.projects : [for tag in project.tags : can(regex("^[a-z0-9+#.-]+$", tag))]]))
    error_message = "Team ${var.name}: a tag takes a-z, 0-9, +, #, . and -."
  }
}
