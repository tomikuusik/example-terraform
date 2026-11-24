# Platform: permission sets, standard groups and tags, project key pattern - edited by the platform owners.
# The bootstrap replaces `default` (keep it the last attribute, literal values only: tools/ read it).
# Not overlaid per environment.
variable "conventions" {
  description = "Permission sets, standard groups (on every project, and the default permission template), standard tags, project key pattern."
  type = object({
    permission_sets     = map(list(string)) # name => project permissions
    standard_groups     = map(string)       # group => permission set
    standard_tags       = optional(list(string), [])
    project_key_pattern = optional(string, "^\\S+$") # regexp every project key must match
  })

  validation {
    # SonarQube 26.11 also lists architectureadmin, but its permissions API never grants it.
    condition     = alltrue([for p in flatten(values(var.conventions.permission_sets)) : contains(["admin", "codeviewer", "issueadmin", "scan", "securityhotspotadmin", "user"], p)])
    error_message = "permission_sets may only use admin, codeviewer, issueadmin, scan, securityhotspotadmin, user."
  }
  validation {
    condition     = alltrue([for set in values(var.conventions.standard_groups) : contains(keys(var.conventions.permission_sets), set)])
    error_message = "standard_groups must name permission sets from permission_sets."
  }

  default = {
    permission_sets = {}
    standard_groups = {}
  }
}
