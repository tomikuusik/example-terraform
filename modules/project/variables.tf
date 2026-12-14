variable "binding" {
  type = object({
    alm                     = string
    repository              = string
    monorepo                = optional(bool, false)
    summary_comment_enabled = optional(bool)
  })
  description = "GitHub binding; null: none."
  default     = null

  validation {
    condition     = var.binding == null || contains(var.conventions.alm_keys, try(var.binding.alm, ""))
    error_message = "Project ${var.key}: unknown binding.alm ${try(var.binding.alm, "")} (known: ${join(", ", var.conventions.alm_keys)})."
  }
  validation {
    condition     = var.binding == null || can(regex("^[^/]+/[^/]+$", try(var.binding.repository, "")))
    error_message = "Project ${var.key}: binding.repository must be <org>/<repo>."
  }
}

variable "cleanup_exempt" {
  type        = string
  description = "Not a cleanup candidate until then (tools/candidates.py): \"<reason> until <YYYY-MM-DD>\". No effect on SonarQube."
  default     = null

  validation {
    condition     = var.cleanup_exempt == null || can(formatdate("YYYY", "${regex("^\\S.* until (\\d{4}-\\d{2}-\\d{2})$", var.cleanup_exempt)[0]}T00:00:00Z"))
    error_message = "cleanup_exempt must be \"<reason> until <YYYY-MM-DD>\", with a date that exists."
  }
}

variable "conventions" {
  type = object({
    permission_sets = map(list(string))
    standard_groups = map(string)
    standard_tags   = list(string)
    key_pattern     = string
    alm_keys        = list(string)
  })
  description = "What every project follows (module.platform.conventions): permission sets, standard groups and tags, the key pattern, the GitHub integration keys a binding may name."
}

variable "exclude_standard_groups" {
  type        = list(string)
  description = "Standard groups this project does not get."
  default     = []
  nullable    = false

  validation {
    condition     = length(setsubtract(var.exclude_standard_groups, keys(var.conventions.standard_groups))) == 0
    error_message = "Project ${var.key}: exclude_standard_groups lists groups that are not standard groups: ${join(", ", setsubtract(var.exclude_standard_groups, keys(var.conventions.standard_groups)))}."
  }
}

variable "field_settings" {
  type        = map(list(map(string)))
  description = "Field-set project settings, key => list of { field = value }."
  default     = {}
  nullable    = false

  validation {
    condition     = alltrue([for s in keys(var.field_settings) : startswith(s, "sonar.")])
    error_message = "Project ${var.key}: field_settings keys must start with 'sonar.'."
  }
}

variable "group_roles" {
  type        = map(string)
  description = "Group => permission set, over the standard groups."
  default     = {}
  nullable    = false

  validation {
    condition     = length(setsubtract(values(var.group_roles), keys(var.conventions.permission_sets))) == 0
    error_message = "Project ${var.key}: unknown permission sets in group_roles (known: ${join(", ", keys(var.conventions.permission_sets))}): ${join(", ", setsubtract(values(var.group_roles), keys(var.conventions.permission_sets)))}."
  }
}

variable "key" {
  type        = string
  description = "Project key."
  nullable    = false

  validation {
    condition     = can(regex(var.conventions.key_pattern, var.key))
    error_message = "Project key ${var.key} does not match the key pattern ${var.conventions.key_pattern}."
  }
}

variable "links" {
  type        = map(string)
  description = "Link name => URL with a scheme, e.g. https:// (no built-in link types)."
  default     = {}
  nullable    = false

  validation {
    condition     = alltrue([for k, v in var.links : length(trimspace(k)) > 0 && can(regex("^[A-Za-z][A-Za-z0-9+.-]*://\\S+$", v))])
    error_message = "Project ${var.key}: a link needs a name and a URL with a scheme, e.g. https://."
  }
}

variable "main_branch" {
  type        = string
  description = "Main branch name; null: not managed."
  default     = null
}

variable "multi_settings" {
  type        = map(list(string))
  description = "Multi-value project settings, key => values."
  default     = {}
  nullable    = false

  validation {
    condition     = alltrue([for s in keys(var.multi_settings) : startswith(s, "sonar.")])
    error_message = "Project ${var.key}: multi_settings keys must start with 'sonar.'."
  }
}

variable "name" {
  type        = string
  description = "Project name, set at creation only."
  nullable    = false

  validation {
    condition     = length(trimspace(var.name)) > 0
    error_message = "Project ${var.key}: the name is empty."
  }
}

variable "new_code_period" {
  type        = object({ type = string, value = optional(string) })
  description = "The project's new-code period; null: not managed."
  default     = null

  validation {
    condition     = var.new_code_period == null || contains(["SPECIFIC_ANALYSIS", "PREVIOUS_VERSION", "NUMBER_OF_DAYS", "REFERENCE_BRANCH"], try(var.new_code_period.type, ""))
    error_message = "Project ${var.key}: new_code_period.type must be one of SPECIFIC_ANALYSIS, PREVIOUS_VERSION, NUMBER_OF_DAYS, REFERENCE_BRANCH."
  }
  validation {
    condition = var.new_code_period == null || (
      try(var.new_code_period.type, "") == "PREVIOUS_VERSION" ? try(var.new_code_period.value, null) == null :
      try(var.new_code_period.type, "") == "NUMBER_OF_DAYS" ? can(regex("^[1-9][0-9]*$", var.new_code_period.value)) :
      try(length(trimspace(var.new_code_period.value)) > 0, false)
    )
    error_message = "Project ${var.key}: new_code_period.value: none for PREVIOUS_VERSION, a positive whole number of days for NUMBER_OF_DAYS, a branch or analysis for REFERENCE_BRANCH and SPECIFIC_ANALYSIS."
  }
}

variable "prevent_destroy" {
  type        = bool
  description = "Refuse to destroy or replace the project (lifecycle prevent_destroy). Only tests set it to false, so their cleanup can destroy what an apply run created."
  default     = true
  nullable    = false
}

variable "quality_gate" {
  type        = string
  description = "Gate name; null: the instance's default gate."
  default     = null

  validation {
    condition     = var.quality_gate == null || !strcontains(var.quality_gate, "/")
    error_message = "Project ${var.key}: gate '${var.quality_gate != null ? var.quality_gate : ""}' has \"/\" in its name, and provider 0.16.30 splits the association ID on \"/\". Rename the gate in SonarQube (see .bootstrap/<env>/reports/needs_rename.csv), then fetch and generate again."
  }
}

variable "quality_profiles" {
  type        = map(string)
  description = "Language => profile name."
  default     = {}
  nullable    = false

  validation {
    condition     = alltrue([for v in values(var.quality_profiles) : v != null && try(length(trimspace(v)) > 0, false)])
    error_message = "Project ${var.key}: quality_profiles has a null or empty profile for ${join(", ", [for k, v in var.quality_profiles : k if v == null || try(length(trimspace(v)) == 0, true)])}."
  }
  validation {
    condition     = alltrue([for v in values(var.quality_profiles) : !strcontains(v != null ? v : "", "/")])
    error_message = "Project ${var.key}: quality_profiles has a profile with \"/\" in its name (${join(", ", [for k, v in var.quality_profiles : "${k}: ${v}" if v != null && strcontains(v, "/")])}), and provider 0.16.30 splits the association ID on \"/\". Rename the profile in SonarQube (see .bootstrap/<env>/reports/needs_rename.csv), then fetch and generate again."
  }
}

variable "settings" {
  type        = map(string)
  description = "Project settings, key => value."
  default     = {}
  nullable    = false

  validation {
    condition     = alltrue([for s in keys(var.settings) : startswith(s, "sonar.")])
    error_message = "Project ${var.key}: setting keys must start with 'sonar.'."
  }
  validation {
    condition     = length(distinct(concat(keys(var.settings), keys(var.multi_settings), keys(var.field_settings)))) == length(concat(keys(var.settings), keys(var.multi_settings), keys(var.field_settings)))
    error_message = "Project ${var.key}: a setting key may be in only one of settings, multi_settings, field_settings."
  }
}

variable "tags" {
  type        = list(string)
  description = "Project tags; the standard tags are added, all normalised."
  default     = []
  nullable    = false

  validation {
    condition     = alltrue([for t in var.tags : can(regex("[A-Za-z0-9]", t))])
    error_message = "Project ${var.key}: a tag without a letter or digit normalises to nothing: ${jsonencode([for t in var.tags : t if !can(regex("[A-Za-z0-9]", t))])}."
  }
}

variable "user_roles" {
  type        = map(string)
  description = "Login => permission set."
  default     = {}
  nullable    = false

  validation {
    condition     = length(setsubtract(values(var.user_roles), keys(var.conventions.permission_sets))) == 0
    error_message = "Project ${var.key}: unknown permission sets in user_roles (known: ${join(", ", keys(var.conventions.permission_sets))}): ${join(", ", setsubtract(values(var.user_roles), keys(var.conventions.permission_sets)))}."
  }
  validation {
    condition     = alltrue([for u in keys(var.user_roles) : u == lower(u)])
    error_message = "Project ${var.key}: user_roles logins must be lower-case (the provider cannot read others back)."
  }
}

variable "visibility" {
  type        = string
  description = "private or public."
  default     = "private"
  nullable    = false

  validation {
    condition     = contains(["public", "private"], var.visibility)
    error_message = "Project ${var.key}: visibility must be 'public' or 'private'."
  }
}
