resource "sonarqube_qualityprofile" "this" {
  name     = var.name
  language = var.language
  parent   = var.parent.name

  lifecycle {
    # Projects outside the code may use it, and SonarQube deletes its children with it.
    destroy = false

    # The provider replaces a profile when one of these changes: OpenTofu would forget it, and fail to create it again.
    ignore_changes = [name, parent, is_default]
  }
}

# SonarQube copies a rule change of a parent to its children, and no plan shows what that did to them:
# when the rules of an ancestor change, the rules of this profile are applied again.
resource "terraform_data" "ancestors" {
  input = var.parent.revision
}

resource "sonarqube_qualityprofile_activate_rule" "this" {
  for_each = var.activate

  key      = sonarqube_qualityprofile.this.key
  rule     = each.key
  severity = each.value
  params   = try(join(";", [for name, value in var.params[each.key] : "${name}=${value}"]), null)

  lifecycle {
    replace_triggered_by = [terraform_data.ancestors]
  }
}

resource "sonarqube_qualityprofile_deactivate_rule" "this" {
  for_each = var.deactivate

  key  = sonarqube_qualityprofile.this.key
  rule = each.key

  lifecycle {
    replace_triggered_by = [terraform_data.ancestors]
  }
}

check "what_the_apply_cannot_change" {
  assert {
    condition     = sonarqube_qualityprofile.this.name == var.name
    error_message = "The provider cannot rename a quality profile: rename \"${sonarqube_qualityprofile.this.name}\" to \"${var.name}\" in SonarQube, or set the name back."
  }
  assert {
    # The provider does not read the parent: it is unknown after an import.
    condition     = coalesce(sonarqube_qualityprofile.this.parent, var.parent.name) == var.parent.name
    error_message = "The provider cannot change the parent of the quality profile ${var.name}: change it to \"${var.parent.name}\" in SonarQube, or set it back."
  }
}
