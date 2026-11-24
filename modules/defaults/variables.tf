# The bootstrap rewrites each `default` and tools/ read it: keep it the variable's last attribute, literal values only.

variable "conventions" {
  description = "Permission sets (name => project permissions), standard groups (group => permission set, on every project and the default permission template), standard tags, project key pattern."
  type = object({
    permission_sets     = map(list(string))
    standard_groups     = map(string)
    standard_tags       = optional(list(string), [])
    project_key_pattern = optional(string, "^\\S+$")
  })

  default = {
    permission_sets = {}
    standard_groups = {}
  }
}

variable "instance" {
  description = "Settings every instance shares: global settings, secured setting keys (values: TF_VAR_secured_settings), new-code period."
  type = object({
    settings         = optional(map(string), {})
    multi_settings   = optional(map(list(string)), {})
    field_settings   = optional(map(list(map(string))), {})
    secured_settings = optional(list(string), [])
    new_code_period  = optional(object({ type = string, value = optional(string) }))
  })

  default = {}
}

variable "alm" {
  description = "GitHub integration key => { managed, url, app_id, client_id } (secrets: TF_VAR_alm_secrets); managed = false: key-only, bindings may still name it."
  type        = map(object({ managed = optional(bool, true), url = optional(string), app_id = optional(string), client_id = optional(string) }))

  default = {}
}

variable "overlay" {
  description = "This environment's own values (its URL, auth, secured settings, GitHub integration details): maps merge key by key (null removes the key), lists and scalars replace."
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
