variable "alm" {
  type        = string
  description = "GitHub integration key; null, with repo: no binding."
  default     = null
}

variable "gate" {
  type        = string
  description = "Quality gate name; null: not managed, the default gate of the instance applies."
  default     = null
}

variable "key" {
  type        = string
  description = "Project key."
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

variable "profiles" {
  type        = map(string)
  description = "Language => quality profile name. A language left out is not managed."
  default     = {}
  nullable    = false
}

variable "repo" {
  type        = string
  description = "The bound repository, <organization>/<repository>; null, with alm: no binding."
  default     = null
}

variable "summary_comment_enabled" {
  type        = bool
  description = "Whether SonarQube writes a summary comment on pull requests of the bound repository; null: the default of SonarQube."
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
