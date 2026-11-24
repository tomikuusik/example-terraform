# The instance-wide resources moved from modules/stack to modules/platform. Chains with
# modules/stack/moved_layout.tf for a state from before that layout. Delete once every environment applied it.
moved {
  from = module.stack.sonarqube_permission_template.default
  to   = module.platform.sonarqube_permission_template.default
}

moved {
  from = module.stack.sonarqube_permission_template_default.projects
  to   = module.platform.sonarqube_permission_template_default.projects
}

moved {
  from = module.stack.sonarqube_permissions.template
  to   = module.platform.sonarqube_permissions.template
}

moved {
  from = module.stack.sonarqube_setting.this
  to   = module.platform.sonarqube_setting.this
}

moved {
  from = module.stack.sonarqube_setting.multi
  to   = module.platform.sonarqube_setting.multi
}

moved {
  from = module.stack.sonarqube_setting.fields
  to   = module.platform.sonarqube_setting.fields
}

moved {
  from = module.stack.sonarqube_secured_setting.this
  to   = module.platform.sonarqube_secured_setting.this
}

moved {
  from = module.stack.sonarqube_new_code_periods.instance
  to   = module.platform.sonarqube_new_code_periods.instance
}

moved {
  from = module.stack.sonarqube_alm_github.this
  to   = module.platform.sonarqube_alm_github.this
}
