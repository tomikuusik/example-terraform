# Platform: global settings and new-code period - edited by the platform owners; environments change it
# with `overlay` (variables.tf, where it is checked). The bootstrap replaces `default` (keep it the last
# attribute, literal values only: tools/ read it). Secret values: TF_VAR_secured_settings.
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
