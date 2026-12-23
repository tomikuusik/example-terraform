resource "sonarqube_setting" "days_before_deleting_closed_issues" {
  key   = "sonar.dbcleaner.daysBeforeDeletingClosedIssues"
  value = "45"
}

resource "sonarqube_new_code_periods" "default" {
  type  = "NUMBER_OF_DAYS"
  value = "30"
}
