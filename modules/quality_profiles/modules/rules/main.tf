# The rules of one quality profile.

# Its value changes when the rules of a profile that this one inherits from change.
resource "terraform_data" "ancestors" {
  input = var.ancestors
}

resource "sonarqube_qualityprofile_activate_rule" "this" {
  for_each = var.activate

  key      = var.profile_key
  rule     = each.key
  severity = each.value.severity
  params   = length(each.value.params) == 0 ? null : join(";", [for name, value in each.value.params : "${name}=${value}"])

  lifecycle {
    # SonarQube copies a rule change of a parent to its children, and no plan shows what that did to an activated rule.
    # So every rule of this profile is applied again after a change in a profile it inherits from.
    replace_triggered_by = [terraform_data.ancestors]
  }
}

resource "sonarqube_qualityprofile_deactivate_rule" "this" {
  for_each = var.deactivate

  key  = var.profile_key
  rule = each.key

  lifecycle {
    replace_triggered_by = [terraform_data.ancestors]
  }
}
