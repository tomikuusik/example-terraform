# What the instance has already. The next plan imports it, and creates the rest. Empty it again after the apply.
#
# The provider cannot import the access of a project with a ":" in its key, nor the rules of a profile. OpenTofu "creates" them, and
# SonarQube takes that for what it has already.
variable "existing" {
  type = object({
    settings             = optional(bool, false)          # the settings and the default template: every instance has them
    quality_gates        = optional(set(string), [])      # names
    quality_profiles     = optional(map(string), {})      # name => key, from api/qualityprofiles/search
    permission_templates = optional(map(string), {})      # name => ID, from api/permissions/search_templates
    projects             = optional(map(set(string)), {}) # team => project keys
    profile_assignments  = optional(map(map(string)), {}) # team => <project key>/<language> => name of the profile that it has now
    portfolios           = optional(set(string), [])      # teams
    links                = optional(map(string), {})      # project key => ID, from api/project_links/search
    webhooks             = optional(map(string), {})      # project key => webhook key, from api/webhooks/list
  })
  description = "The objects that the instance has already."
  default     = {}
}

# Platform

import {
  for_each = setintersection(var.existing.quality_gates, ["Standard"])
  to       = module.platform.sonarqube_qualitygate.standard
  id       = each.value
}

import {
  for_each = setintersection(var.existing.quality_gates, ["Strict"])
  to       = module.platform.sonarqube_qualitygate.strict
  id       = each.value
}

import {
  for_each = { for name, key in var.existing.quality_profiles : name => key if name == "Company Java" }
  to       = module.platform.module.company_java.sonarqube_qualityprofile.this
  id       = each.value
}

import {
  for_each = { for name, id in var.existing.permission_templates : name => id if name == "Default" }
  to       = module.platform.sonarqube_permission_template.default
  id       = each.value
}

import {
  for_each = toset(var.existing.settings ? ["TRK"] : [])
  to       = module.platform.sonarqube_permission_template_default.projects
  id       = each.value
}

import {
  for_each = toset(var.existing.settings ? ["newCodePeriod"] : [])
  to       = module.platform.sonarqube_new_code_periods.default
  id       = each.value
}

import {
  for_each = toset(var.existing.settings ? ["sonar.dbcleaner.daysBeforeDeletingClosedIssues"] : [])
  to       = module.platform.sonarqube_setting.days_before_deleting_closed_issues
  id       = each.value
}

# In the ID of a gate assignment the name does not matter: the provider reads the gate that the project has, and the plan shows it.

# identity

import {
  for_each = lookup(var.existing.projects, "identity", [])
  to       = module.identity.module.team.sonarqube_project.this[each.value]
  id       = "${each.value}?retrieve_badge_token=false"
}

import {
  for_each = lookup(var.existing.projects, "identity", [])
  to       = module.identity.module.team.sonarqube_qualitygate_project_association.this[each.value]
  id       = "any/${each.value}"
}

import {
  for_each = lookup(var.existing.profile_assignments, "identity", {})
  to       = module.identity.module.team.sonarqube_qualityprofile_project_association.this[each.key]
  id       = "${each.value}/${each.key}"
}

import {
  for_each = setintersection(var.existing.portfolios, ["identity"])
  to       = module.identity.module.team.sonarqube_portfolio.this
  id       = "team-${each.value}"
}

import {
  for_each = { for name, key in var.existing.quality_profiles : name => key if name == "Identity Java" }
  to       = module.identity.module.java.sonarqube_qualityprofile.this
  id       = each.value
}

# mobile

import {
  for_each = lookup(var.existing.projects, "mobile", [])
  to       = module.mobile.module.team.sonarqube_project.this[each.value]
  id       = "${each.value}?retrieve_badge_token=false"
}

import {
  for_each = lookup(var.existing.projects, "mobile", [])
  to       = module.mobile.module.team.sonarqube_qualitygate_project_association.this[each.value]
  id       = "any/${each.value}"
}

import {
  for_each = setintersection(var.existing.portfolios, ["mobile"])
  to       = module.mobile.module.team.sonarqube_portfolio.this
  id       = "team-${each.value}"
}

import {
  for_each = var.existing.webhooks
  to       = module.mobile.sonarqube_webhook.ci
  id       = "${each.value}/${each.key}"
}

# payments

import {
  for_each = lookup(var.existing.projects, "payments", [])
  to       = module.payments.module.team.sonarqube_project.this[each.value]
  id       = "${each.value}?retrieve_badge_token=false"
}

import {
  for_each = lookup(var.existing.projects, "payments", [])
  to       = module.payments.module.team.sonarqube_qualitygate_project_association.this[each.value]
  id       = "any/${each.value}"
}

import {
  for_each = lookup(var.existing.profile_assignments, "payments", {})
  to       = module.payments.module.team.sonarqube_qualityprofile_project_association.this[each.key]
  id       = "${each.value}/${each.key}"
}

import {
  for_each = setintersection(var.existing.portfolios, ["payments"])
  to       = module.payments.module.team.sonarqube_portfolio.this
  id       = "team-${each.value}"
}

import {
  for_each = var.existing.links
  to       = module.payments.sonarqube_project_links.repository[each.key]
  id       = "${each.value}/${each.key}"
}

# shop

import {
  for_each = lookup(var.existing.projects, "shop", [])
  to       = module.shop.module.team.sonarqube_project.this[each.value]
  id       = "${each.value}?retrieve_badge_token=false"
}

import {
  for_each = lookup(var.existing.projects, "shop", [])
  to       = module.shop.module.team.sonarqube_qualitygate_project_association.this[each.value]
  id       = "any/${each.value}"
}

import {
  for_each = setintersection(var.existing.portfolios, ["shop"])
  to       = module.shop.module.team.sonarqube_portfolio.this
  id       = "team-${each.value}"
}

import {
  for_each = setintersection(var.existing.quality_gates, ["Shop"])
  to       = module.shop.module.gate.sonarqube_qualitygate.this
  id       = each.value
}
