# Instance-wide configuration. Groups and users are not created here: they exist already
# (local, AD, SCIM) and are referenced by name.

# ---------------------------------------------------------------- permission template
# Default template = permissions every NEW project gets at creation. The same
# standard_groups are also applied to every managed project (factory data_merges).
resource "sonarqube_permission_template" "default" {
  name        = var.permission_template_name
  description = "Managed by OpenTofu from config/conventions.yaml"

  lifecycle {
    prevent_destroy = true
  }
}

resource "sonarqube_permission_template_default" "projects" {
  template_id = sonarqube_permission_template.default.id
  qualifier   = "TRK"
}

resource "sonarqube_permissions" "template" {
  for_each = var.conventions.standard_groups
  # By name, not ID: the name is known at plan time and survives re-creating the template.
  template_name = sonarqube_permission_template.default.name
  group_name    = each.key
  permissions   = var.conventions.permission_sets[each.value]
}

# ---------------------------------------------------------------- quality gates
resource "sonarqube_qualitygate" "this" {
  for_each   = var.quality_gates
  name       = each.value.name
  is_default = each.value.is_default

  dynamic "condition" {
    for_each = each.value.conditions
    content {
      metric    = condition.value.metric
      op        = condition.value.op
      threshold = condition.value.threshold
    }
  }
}

resource "sonarqube_qualitygate_usergroup_association" "this" {
  for_each   = local.gate_editors
  gatename   = sonarqube_qualitygate.this[each.value.gate].name
  group_name = each.value.group
  login_name = each.value.user
}

# ---------------------------------------------------------------- custom rules
# Custom rules are instances of template rules (e.g. java:S124 "comments matching a regexp").
resource "sonarqube_rule" "this" {
  for_each             = var.custom_rules
  custom_key           = each.key
  name                 = each.value.name
  template_key         = each.value.template_key
  markdown_description = each.value.markdown_description
  severity             = each.value.severity
  type                 = each.value.type
  status               = each.value.status
  params               = length(each.value.params) == 0 ? null : join(";", [for k, v in each.value.params : "${k}=${v}"])

  lifecycle {
    # The importer does not read custom_key back (force-new): without this an imported rule
    # would be replaced, dropping its activations. custom_key is also the for_each key.
    ignore_changes = [custom_key]
  }
}

# ---------------------------------------------------------------- quality profiles
resource "sonarqube_qualityprofile" "this" {
  for_each   = local.profiles
  name       = each.value.name
  language   = each.value.language
  parent     = each.value.parent
  is_default = each.value.is_default

  lifecycle {
    # The importer does not read parent back (force-new): without this an imported profile
    # would be replaced, losing its project associations. A changed parent is therefore not
    # applied to an existing profile - change it in the UI, or recreate the profile on purpose.
    ignore_changes = [parent]
  }
}

resource "sonarqube_qualityprofile_activate_rule" "this" {
  for_each = local.rule_activations
  key      = sonarqube_qualityprofile.this[each.value.profile].key
  rule     = each.value.rule
  severity = each.value.severity
  params   = length(each.value.params) == 0 ? null : join(";", [for k, v in each.value.params : "${k}=${v}"])
  # Custom rules referenced by key ("java:acme_no_todo") must exist first.
  depends_on = [sonarqube_rule.this]

  lifecycle {
    precondition {
      # The provider reads a custom rule's severity from its activation: a different value drifts forever.
      condition     = each.value.severity == null || !contains(local.custom_rule_keys, each.value.rule)
      error_message = "${each.key}: do not set severity when activating a custom rule - set it on the rule in config/rules/ instead."
    }
  }
}

resource "sonarqube_qualityprofile_deactivate_rule" "this" {
  for_each = local.rule_deactivations
  key      = sonarqube_qualityprofile.this[each.value.profile].key
  rule     = each.value.rule
}

resource "sonarqube_qualityprofile_usergroup_association" "this" {
  for_each     = local.profile_editors
  profile_name = sonarqube_qualityprofile.this[each.value.profile].name
  language     = sonarqube_qualityprofile.this[each.value.profile].language
  group_name   = each.value.group
  login_name   = each.value.user
}

# ---------------------------------------------------------------- instance settings
resource "sonarqube_setting" "this" {
  for_each = merge(var.instance.settings, var.instance_settings)
  key      = each.key
  value    = each.value
  # Settings such as sonar.auth.github.enabled need their secured settings first.
  depends_on = [sonarqube_secured_setting.this]
}

resource "sonarqube_setting" "multi" {
  for_each = var.instance.multi_settings
  key      = each.key
  values   = each.value
}

resource "sonarqube_setting" "fields" {
  for_each     = var.instance.field_settings
  key          = each.key
  field_values = each.value
}

resource "sonarqube_secured_setting" "this" {
  for_each = local.secured_setting_keys
  key      = each.key
  value    = var.secured_settings[each.key]

  lifecycle {
    precondition {
      condition     = contains(keys(var.secured_settings), each.key)
      error_message = "No value for secured setting ${each.key}: set it in TF_VAR_secured_settings (JSON map)."
    }
  }
}

resource "sonarqube_new_code_periods" "instance" {
  count = var.instance.new_code_period == null ? 0 : 1
  type  = var.instance.new_code_period.type
  value = var.instance.new_code_period.value
}

# Installed plugins exist already; the root imports them (installing needs a restart).
resource "sonarqube_plugin" "this" {
  for_each = toset(var.instance.plugins)
  key      = each.key
}

# ---------------------------------------------------------------- GitHub integration
resource "sonarqube_alm_github" "this" {
  for_each       = var.alm
  key            = each.key
  url            = each.value.url
  app_id         = each.value.app_id
  client_id      = each.value.client_id
  client_secret  = var.alm_secrets[each.key].client_secret
  private_key    = var.alm_secrets[each.key].private_key
  webhook_secret = var.alm_secrets[each.key].webhook_secret
}
