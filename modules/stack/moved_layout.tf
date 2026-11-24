# The modules platform, project-factory and views were merged into this module. Needed by a
# state from before that change; delete once every environment applied it. The instance-wide
# resources have since moved on to modules/platform: environments/main/moved_layout.tf continues the chain.
moved {
  from = module.project_factory.module.project
  to   = module.project
}

moved {
  from = module.platform.sonarqube_permission_template.default
  to   = sonarqube_permission_template.default
}

moved {
  from = module.platform.sonarqube_permission_template_default.projects
  to   = sonarqube_permission_template_default.projects
}

moved {
  from = module.platform.sonarqube_permissions.template
  to   = sonarqube_permissions.template
}

moved {
  from = module.platform.sonarqube_qualitygate.this
  to   = sonarqube_qualitygate.this
}

moved {
  from = module.platform.sonarqube_qualityprofile.this
  to   = sonarqube_qualityprofile.this
}

moved {
  from = module.platform.sonarqube_qualityprofile_usergroup_association.this
  to   = sonarqube_qualityprofile_usergroup_association.this
}

moved {
  from = module.platform.sonarqube_setting.this
  to   = sonarqube_setting.this
}

moved {
  from = module.platform.sonarqube_setting.multi
  to   = sonarqube_setting.multi
}

moved {
  from = module.platform.sonarqube_setting.fields
  to   = sonarqube_setting.fields
}

moved {
  from = module.platform.sonarqube_secured_setting.this
  to   = sonarqube_secured_setting.this
}

moved {
  from = module.platform.sonarqube_new_code_periods.instance
  to   = sonarqube_new_code_periods.instance
}

moved {
  from = module.platform.sonarqube_alm_github.this
  to   = sonarqube_alm_github.this
}

moved {
  from = module.views.sonarqube_application.this
  to   = sonarqube_application.this
}

moved {
  from = module.views.sonarqube_portfolio.this
  to   = sonarqube_portfolio.this
}
