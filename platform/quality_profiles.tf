locals {
  quality_profiles = {
    java = {
      "Team Java" = {
        parent = "Sonar way core"
        activate = {
          "java:S100" = { severity = "MAJOR", params = { format = "^[a-z]+$" } }
        }
        deactivate = ["java:S1313"]
      }
    }
  }
}
