locals {
  permission_templates = {
    Payments = {
      description = "Projects of the payments team"
      groups = {
        sonar-administrators = ["admin", "codeviewer", "issueadmin", "scan", "securityhotspotadmin", "user"]
        sonar-users          = ["codeviewer", "user"]
      }
    }
  }
}
