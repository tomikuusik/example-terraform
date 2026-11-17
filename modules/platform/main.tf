locals {
  profiles = merge([
    for lang, by_slug in var.quality_profiles : { for slug, p in by_slug : "${lang}/${slug}" => p }
  ]...)

  # "<profile key>|<rule>" => {...} - flattened rule activations / deactivations per profile.
  rule_activations = merge([
    for pk, p in local.profiles : { for rule, a in p.rules.activate : "${pk}|${rule}" => merge(a, { profile = pk, rule = rule }) }
  ]...)
  rule_deactivations = merge([
    for pk, p in local.profiles : { for rule in p.rules.deactivate : "${pk}|${rule}" => { profile = pk, rule = rule } }
  ]...)

  # "<gate|profile>|<group:|user:><name>" => {...} - who may edit a gate / profile besides admins.
  gate_editors = merge([
    for slug, g in var.quality_gates : merge(
      { for x in g.editors.groups : "${slug}|group:${x}" => { gate = slug, group = x, user = null } },
      { for x in g.editors.users : "${slug}|user:${x}" => { gate = slug, group = null, user = x } },
    )
  ]...)
  profile_editors = merge([
    for pk, p in local.profiles : merge(
      { for x in p.editors.groups : "${pk}|group:${x}" => { profile = pk, group = x, user = null } },
      { for x in p.editors.users : "${pk}|user:${x}" => { profile = pk, group = null, user = x } },
    )
  ]...)

  alm_by_type = { for t in ["github", "gitlab", "azure", "bitbucket"] : t => { for k, a in var.alm : k => a if a.type == t } }

  # Secret values are sensitive, their keys are not (for_each needs known, non-sensitive keys).
  secured_setting_keys = toset(var.instance.secured_settings)

  demo_memberships = merge([
    for login, u in var.demo_users : { for g in u.groups : "${g}|${login}" => { group = g, login = login } }
  ]...)
  demo_tokens = merge([
    for login, u in var.demo_users : { for name, t in u.tokens : "${login}/${name}" => merge(t, { login = login, name = name }) }
  ]...)
}

# ---------------------------------------------------------------- DEMO ONLY
# A fresh local SonarQube has none of these. In the real setup groups come from AD/SCIM
# and users from SSO, so these resources do not exist there.
resource "sonarqube_group" "demo" {
  for_each    = toset(concat(keys(var.conventions.standard_groups), var.demo_groups))
  name        = each.key
  description = "Demo only - created by modules/platform."
}

resource "sonarqube_user" "demo" {
  for_each   = var.demo_users
  login_name = each.key
  name       = coalesce(each.value.name, each.key)
  email      = each.value.email
  is_local   = false
}

resource "sonarqube_user_external_identity" "demo" {
  for_each          = { for login, u in var.demo_users : login => u.external_identity if u.external_identity != null }
  login_name        = sonarqube_user.demo[each.key].login_name
  external_provider = each.value.provider
  external_identity = each.value.id
  # The provider must be enabled first (e.g. sonar.auth.github.enabled in config/instance.yaml).
  depends_on = [sonarqube_setting.this]
}

resource "sonarqube_group_member" "demo" {
  for_each   = local.demo_memberships
  name       = sonarqube_group.demo[each.value.group].name
  login_name = sonarqube_user.demo[each.value.login].login_name
}

# Global admin alone does not grant project permissions on private projects; the account
# OpenTofu runs as gets them through the standard service group (via the template).
resource "sonarqube_group_member" "demo_service_account" {
  count      = var.demo_service_account == null ? 0 : 1
  name       = sonarqube_group.demo[var.demo_service_account.group].name
  login_name = var.demo_service_account.login
}

# Token values end up in state (sensitive) - real setups keep CI tokens in a vault instead.
resource "sonarqube_user_token" "demo" {
  for_each        = local.demo_tokens
  login_name      = sonarqube_user.demo[each.value.login].login_name
  name            = each.value.name
  type            = each.value.type
  project_key     = each.value.project_key
  expiration_date = each.value.expiration_date
  # Changing a user's identity provider revokes their tokens: create tokens afterwards.
  depends_on = [sonarqube_user_external_identity.demo]
}

# ---------------------------------------------------------------- permission template
# Default template = permissions every NEW project gets at creation. The same
# standard_groups are also applied to every managed project (factory data_merges).
resource "sonarqube_permission_template" "default" {
  name        = var.permission_template_name
  description = "Managed by OpenTofu from config/conventions.yaml"
  # Made the default by sonarqube_permission_template_default below.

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
  group_name    = sonarqube_group.demo[each.key].name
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
  depends_on = [sonarqube_group.demo, sonarqube_user.demo]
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
}

# ---------------------------------------------------------------- quality profiles
resource "sonarqube_qualityprofile" "this" {
  for_each   = local.profiles
  name       = each.value.name
  language   = each.value.language
  parent     = each.value.parent
  is_default = each.value.is_default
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
      condition     = each.value.severity == null || !contains([for k, r in var.custom_rules : "${split(":", r.template_key)[0]}:${k}"], each.value.rule)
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
  depends_on   = [sonarqube_group.demo, sonarqube_user.demo]
}

# ---------------------------------------------------------------- instance settings
resource "sonarqube_setting" "this" {
  for_each = merge(var.instance.settings, var.instance_settings)
  key      = each.key
  value    = each.value
  # Settings such as sonar.auth.github.enabled need their secured settings first.
  depends_on = [sonarqube_secured_setting.this]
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

# Install with tools/bootstrap_sonarqube.py (needs a restart), then the root imports them.
resource "sonarqube_plugin" "this" {
  for_each = toset(var.instance.plugins)
  key      = each.key
}

# ---------------------------------------------------------------- DevOps platform integrations
resource "sonarqube_alm_github" "this" {
  for_each       = local.alm_by_type.github
  key            = each.key
  url            = each.value.url
  app_id         = each.value.app_id
  client_id      = each.value.client_id
  client_secret  = var.alm_secrets[each.key].client_secret
  private_key    = var.alm_secrets[each.key].private_key
  webhook_secret = var.alm_secrets[each.key].webhook_secret
}

resource "sonarqube_alm_gitlab" "this" {
  for_each              = local.alm_by_type.gitlab
  key                   = each.key
  url                   = each.value.url
  personal_access_token = var.alm_secrets[each.key].personal_access_token
}

resource "sonarqube_alm_azure" "this" {
  for_each              = local.alm_by_type.azure
  key                   = each.key
  url                   = each.value.url
  personal_access_token = var.alm_secrets[each.key].personal_access_token
}

resource "sonarqube_alm_bitbucket" "this" {
  for_each              = local.alm_by_type.bitbucket
  key                   = each.key
  url                   = each.value.url
  personal_access_token = var.alm_secrets[each.key].personal_access_token
}
