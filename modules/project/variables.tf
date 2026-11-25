# Defaults use nullable = false: a null from the data files means the default, as optional() did.

variable "key" {
  description = "Project key."
  type        = string
}

variable "name" {
  description = "Project name, set at creation only."
  type        = string
}

variable "visibility" {
  description = "private or public."
  type        = string
  default     = "private"
  nullable    = false
}

variable "quality_gate" {
  description = "Gate name; null: the instance's default gate."
  type        = string
  default     = null
}

variable "quality_profiles" {
  description = "Language => profile name."
  type        = map(string)
  default     = {}
  nullable    = false
}

variable "tags" {
  description = "Project tags."
  type        = list(string)
  default     = []
  nullable    = false
}

variable "group_permissions" {
  description = "Group => permissions."
  type        = map(list(string))
  default     = {}
  nullable    = false
}

variable "user_permissions" {
  description = "Login => permissions."
  type        = map(list(string))
  default     = {}
  nullable    = false
}

variable "settings" {
  description = "Project settings, key => value."
  type        = map(string)
  default     = {}
  nullable    = false
}

variable "multi_settings" {
  description = "Multi-value project settings, key => values."
  type        = map(list(string))
  default     = {}
  nullable    = false
}

variable "field_settings" {
  description = "Field-set project settings, key => list of { field = value }."
  type        = map(list(map(string)))
  default     = {}
  nullable    = false
}

variable "links" {
  description = "Link name => URL (no built-in link types)."
  type        = map(string)
  default     = {}
  nullable    = false
}

variable "main_branch" {
  description = "Main branch name; null: not managed."
  type        = string
  default     = null
}

variable "new_code_period" {
  description = "The project's new-code period; null: not managed."
  type        = object({ type = string, value = optional(string) })
  default     = null
}

variable "binding" {
  description = "GitHub binding; null: none."
  type = object({
    alm                     = string
    repository              = string
    monorepo                = optional(bool, false)
    summary_comment_enabled = optional(bool)
  })
  default = null
}
