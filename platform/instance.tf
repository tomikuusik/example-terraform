# Generated from SonarQube at the bootstrap - this file is the source of truth now: edit freely.
locals {
  instance = {
    settings = {
      "sonar.forceAuthentication"                        = "true"
      "sonar.dbcleaner.daysBeforeDeletingClosedIssues"   = "45"
      "sonar.qualityProfiles.allowDisableInheritedRules" = "true"
      "sonar.core.serverBaseURL"                         = "https://sonarqube-iac-example.test.home.tomikuusik.eu"
    }
    multi_settings = {
      "sonar.exclusions" = ["**/gen/**", "**/vendor/**"]
    }
    field_settings = {
      "sonar.issue.ignore.multicriteria" = [
        { resourceKey = "**/generated/**", ruleKey = "*" },
        { resourceKey = "**/*", ruleKey = "java:S1135" },
      ]
    }
    secured_settings = ["sonar.auth.github.clientSecret.secured"]
    new_code_period = {
      type  = "NUMBER_OF_DAYS"
      value = "30"
    }
  }
}
