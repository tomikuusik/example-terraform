locals {
  # No tier may change the project itself: that is done in the code only.
  tiers = {
    ci         = ["scan"]
    developers = ["codeviewer", "issueadmin", "user"]
    security   = ["codeviewer", "securityhotspotadmin", "user"]
    viewers    = ["user"]
  }

  # On a public project everyone has these two: SonarQube does not list them for a group, and every plan would add them again.
  everyone = var.visibility == "public" ? ["codeviewer", "user"] : []

  # A group in two tiers, or in permissions too, gets the sum.
  permissions = { for group in setunion(keys(var.permissions), flatten(values(var.access))) : group => setsubtract(setunion(
    lookup(var.permissions, group, []),
    flatten([for tier, groups in var.access : local.tiers[tier] if contains(groups, group)]),
  ), local.everyone) }
}
