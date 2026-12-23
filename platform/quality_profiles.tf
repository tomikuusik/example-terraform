module "company_java" {
  source = "../modules/quality_profile"

  name     = "Company Java"
  language = "java"
  parent   = { name = "Sonar way core" }

  activate = {
    "java:S100" = "MAJOR"
  }
}
