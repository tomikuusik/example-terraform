# The platform data every instance shares, edited by the platform owners: each variable's `default` is
# the data. What belongs to one instance (its URL, auth, secured settings, GitHub integration details) is
# in its environment's `overlay`. The bootstrap rewrites the defaults: keep `default` the variable's last
# attribute, with literal values only (tools/ read it). modules/platform checks the result.

# Permission sets, standard groups and tags, project key pattern.
variable "conventions" {
  description = "Permission sets, standard groups (on every project, and the default permission template), standard tags, project key pattern."
  type = object({
    permission_sets     = map(list(string)) # name => project permissions
    standard_groups     = map(string)       # group => permission set
    standard_tags       = optional(list(string), [])
    project_key_pattern = optional(string, "^\\S+$") # regexp every project key must match
  })

  default = {
    permission_sets = {}
    standard_groups = {}
  }
}

# Global settings and new-code period. sonar.core.serverBaseURL, sonar.auth.* and the secured setting keys
# are an instance's own: set them in its overlay. Secret values: TF_VAR_secured_settings (modules/platform).
variable "instance" {
  description = "Global settings, secured setting keys, new-code period."
  type = object({
    settings         = optional(map(string), {})            # e.g. { "sonar.dbcleaner.daysBeforeDeletingClosedIssues" = "30" }
    multi_settings   = optional(map(list(string)), {})      # e.g. { "sonar.global.exclusions" = ["**/generated/**"] }
    field_settings   = optional(map(list(map(string))), {}) # e.g. sonar.issue.ignore.multicriteria
    secured_settings = optional(list(string), [])           # keys only
    new_code_period  = optional(object({ type = string, value = optional(string) }))
  })

  default = {}
}

# GitHub integrations: key => {} (shared: bindings name the key), its url, app_id, client_id in each
# environment's overlay; key => { managed = false }: an integration OpenTofu leaves alone, bindings may
# still name it. Secrets: TF_VAR_alm_secrets (modules/platform).
variable "alm" {
  description = "GitHub integration key => { managed, url, app_id, client_id }."
  type        = map(object({ managed = optional(bool, true), url = optional(string), app_id = optional(string), client_id = optional(string) }))

  default = {}
}

variable "overlay" {
  description = "This environment's changes to the platform data: maps merge key by key (null removes the key), lists and scalars replace."
  type = object({
    conventions = optional(object({
      permission_sets     = optional(map(list(string)), {})
      standard_groups     = optional(map(string), {})
      standard_tags       = optional(list(string))
      project_key_pattern = optional(string)
    }), {})
    instance = optional(object({
      settings         = optional(map(string), {})
      multi_settings   = optional(map(list(string)), {})
      field_settings   = optional(map(list(map(string))), {})
      secured_settings = optional(list(string))
      new_code_period  = optional(object({ type = string, value = optional(string) }))
    }), {})
    alm = optional(map(object({ managed = optional(bool, true), url = optional(string), app_id = optional(string), client_id = optional(string) })), {})
  })
  default = {}
}
