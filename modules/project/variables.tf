variable "access" {
  type        = map(set(string))
  description = "Tier => the groups that have it: ci, developers, security, viewers."
  default     = {}
  nullable    = false

  validation {
    condition     = length(setsubtract(keys(var.access), keys(local.tiers))) == 0
    error_message = "Project ${var.key}: access has the tiers ${join(", ", keys(local.tiers))}, not ${join(", ", setsubtract(keys(var.access), keys(local.tiers)))}."
  }
}

variable "alm" {
  type        = string
  description = "GitHub integration key; null, with repo: the binding is not managed."
  default     = null
}

variable "gate" {
  type        = string
  description = "Quality gate name; null: not managed. A new project has the default gate, one that had a gate keeps it."
  default     = null
}

variable "key" {
  type        = string
  description = "Project key."
  nullable    = false
}

variable "links" {
  type        = map(string)
  description = "Links on the page of the project: name => URL."
  default     = {}
  nullable    = false
}

variable "monorepo" {
  type        = bool
  description = "Whether the bound repository is a monorepo."
  default     = false
  nullable    = false
}

variable "name" {
  type        = string
  description = "Display name, set at creation only."
  nullable    = false
}

variable "new_code_days" {
  type        = number
  description = "New code is what changed in this many days; null: not managed."
  default     = null
}

variable "permissions" {
  type        = map(set(string))
  description = "Group => its permissions on the project, on top of its tiers. The first apply adds, the next one takes away what is not listed."
  default     = {}
  nullable    = false

  validation {
    condition     = !contains(flatten(values(var.permissions)), "admin")
    error_message = "Project ${var.key}: admin comes from a permission template only."
  }
}

variable "profiles" {
  type        = map(string)
  description = "Language => quality profile name. A language left out is not managed."
  default     = {}
  nullable    = false
}

variable "repo" {
  type        = string
  description = "The bound repository, <organization>/<repository>; null, with alm: the binding is not managed."
  default     = null
}

variable "summary_comment_enabled" {
  type        = bool
  description = "Whether SonarQube writes a summary comment on pull requests of the bound repository; null: true, the default of the provider."
  default     = null
}

variable "tags" {
  type        = list(string)
  description = "Project tags."
  default     = []
  nullable    = false
}

variable "visibility" {
  type        = string
  description = "private or public."
  default     = "private"
  nullable    = false
}

variable "webhooks" {
  type        = map(string)
  description = "Webhooks without a secret: name => URL."
  default     = {}
  nullable    = false
}
