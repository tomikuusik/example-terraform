module "java" {
  source = "../../modules/quality_profile"

  name     = "Identity Java"
  language = "java"
  parent   = var.platform.quality_profiles.company_java

  activate = {
    "java:S2068" = "BLOCKER"
  }
}

module "team" {
  source = "../../modules/team"

  name     = basename(path.module)
  gate     = var.platform.quality_gates.strict
  profiles = [module.java]

  projects = {
    "identity:login"  = { name = "Login" }
    "identity:tokens" = { name = "Tokens" }
  }
}
