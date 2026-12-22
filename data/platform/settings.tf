locals {
  settings = {
    "sonar.dbcleaner.daysBeforeDeletingClosedIssues" = { value = "45" }
    "sonar.exclusions"                               = { values = ["**/gen/**", "**/vendor/**"] }
  }

  secured_settings = []

  new_code_period = { type = "NUMBER_OF_DAYS", value = "30" }
}
