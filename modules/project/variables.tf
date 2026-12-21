variable "alm" {
  type        = string
  description = "Key of the GitHub integration the project is bound through; null: no binding."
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
  description = "The bound repository is a monorepo."
  default     = false
  nullable    = false
}

variable "name" {
  type        = string
  description = "Project name, set at creation only."
  nullable    = false
}

variable "profiles" {
  type        = map(string)
  description = "Language => quality profile name; a language left out keeps its default profile."
  default     = {}
  nullable    = false
}

variable "repo" {
  type        = string
  description = "Repository the project is bound to, <organization>/<repository>; set together with alm."
  default     = null
}

variable "summary_comment_enabled" {
  type        = bool
  description = "Whether SonarQube writes its summary comment on a pull request of the bound repository; null: the default of SonarQube."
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
