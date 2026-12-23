# SonarQube copies the template into each new project once: a later change of it reaches new projects only.
resource "sonarqube_permission_template" "default" {
  name = "Default"
}

resource "sonarqube_permission_template_default" "projects" {
  template_id = sonarqube_permission_template.default.id
  qualifier   = "TRK"
}

resource "sonarqube_permissions" "administrators" {
  template_name = sonarqube_permission_template.default.name
  group_name    = "sonar-administrators"
  permissions   = ["admin", "codeviewer", "issueadmin", "scan", "securityhotspotadmin", "user"]
}
