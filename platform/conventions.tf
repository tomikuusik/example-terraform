# Generated from SonarQube at the bootstrap - this file is the source of truth now: edit freely.
locals {
  conventions = {
    permission_sets = {
      admin                                               = ["admin", "codeviewer", "issueadmin", "scan", "securityhotspotadmin", "user"]
      developer                                           = ["codeviewer", "issueadmin", "scan", "securityhotspotadmin", "user"]
      reader                                              = ["codeviewer", "user"]
      scanner                                             = ["codeviewer", "scan", "user"]
      set-codeviewer                                      = ["codeviewer"]
      set-codeviewer-issueadmin-securityhotspotadmin-user = ["codeviewer", "issueadmin", "securityhotspotadmin", "user"]
      set-codeviewer-issueadmin-user                      = ["codeviewer", "issueadmin", "user"]
      set-issueadmin-user                                 = ["issueadmin", "user"]
      set-scan                                            = ["scan"]
      set-scan-user                                       = ["scan", "user"]
    }
    standard_groups = {
      Developers           = "developer"
      sonar-administrators = "admin"
      sonar-users          = "set-codeviewer-issueadmin-securityhotspotadmin-user"
    }
    standard_tags       = []
    project_key_pattern = "^\\S+$"
  }
}
