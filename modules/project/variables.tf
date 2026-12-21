variable "key" {
  type        = string
  description = "Project key."
  nullable    = false
}

variable "project" {
  type = object({
    name       = string
    visibility = optional(string, "private")
    tags       = optional(list(string), [])
    gate       = optional(string)
    profiles   = optional(map(string), {})
    alm        = optional(string)
    repo       = optional(string)
    monorepo   = optional(bool, false)

    summary_comment_enabled = optional(bool)
  })
  description = "The project, with the attributes of data/schema/projects. name is set at creation only. gate null: not managed, the default gate of the instance applies. profiles: language => quality profile name. alm and repo: the GitHub integration key and <organization>/<repository>; both null: no binding."
  nullable    = false
}
