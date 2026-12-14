variable "activate" {
  type        = map(object({ severity = optional(string), params = optional(map(string), {}) }))
  description = "Rule key => severity / params where not the rule's default: rules the profile activates or overrides."
  default     = {}
  nullable    = false

  validation {
    condition     = alltrue([for k, r in var.activate : can(regex("^[A-Za-z0-9_-]+:\\S+$", k)) && (r.severity == null ? true : contains(["INFO", "MINOR", "MAJOR", "CRITICAL", "BLOCKER"], r.severity))])
    error_message = "${var.language}/${var.name}: activate takes <repository>:<rule> keys and a severity of INFO, MINOR, MAJOR, CRITICAL or BLOCKER."
  }
  validation {
    condition     = alltrue(flatten([for r in values(var.activate) : [for k, v in r.params : length(regexall("[;=]", "${k}${v}")) == 0]]))
    error_message = "${var.language}/${var.name}: a rule param name or value contains ; or = (the provider sends params as k=v;k=v)."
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

variable "deactivate" {
  type        = list(string)
  description = "Parent rules the profile deactivates."
  default     = []
  nullable    = false

  validation {
    condition     = alltrue([for k in var.deactivate : can(regex("^[A-Za-z0-9_-]+:\\S+$", k))])
    error_message = "${var.language}/${var.name}: deactivate takes <repository>:<rule> keys."
  }
  validation {
    condition     = length(setintersection(var.deactivate, keys(var.activate))) == 0
    error_message = "${var.language}/${var.name}: rules both activated and deactivated: ${join(", ", setintersection(var.deactivate, keys(var.activate)))}."
  }
}

variable "editors" {
  type        = object({ groups = optional(set(string), []), users = optional(set(string), []) })
  description = "Groups and users that may edit the profile besides admins."
  default     = {}
  nullable    = false

  validation {
    condition     = alltrue([for e in concat(tolist(var.editors.groups), tolist(var.editors.users)) : length(trimspace(e)) > 0])
    error_message = "${var.language}/${var.name}: an editor group or login is empty."
  }
}

variable "is_default" {
  type        = bool
  description = "Default profile of the language; set at creation only."
  default     = false
  nullable    = false
}

variable "language" {
  type        = string
  description = "Language key, e.g. java."
  nullable    = false

  validation {
    condition     = can(regex("^[a-z0-9_+-]+$", var.language))
    error_message = "Profile ${var.name}: language '${var.language}' is not a language key (lower-case letters, digits, _ + -)."
  }
}

variable "name" {
  type        = string
  description = "Profile name."
  nullable    = false

  validation {
    condition     = length(trimspace(var.name)) > 0
    error_message = "Profile name '${var.name}': not empty."
  }
}

variable "parent" {
  type        = string
  description = "Profile to inherit rules from, e.g. \"Sonar way\"; set at creation only."
  default     = null
}

variable "prevent_destroy" {
  type        = bool
  description = "Refuse to destroy or replace the profile (lifecycle prevent_destroy). Only tests set it to false, so their cleanup can destroy what an apply run created."
  default     = true
  nullable    = false
}
