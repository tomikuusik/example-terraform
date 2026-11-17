# ILLUSTRATIVE ONLY - not part of the demo flow.
#
# The real test SonarQube is a clone of prod: its database is restored from prod every
# night, so everything environments/<prod> manages is already there. This tiny root
# holds only what must differ on test, with its own state, and is re-applied after
# each restore (the restore wipes it).
terraform {
  required_version = ">= 1.9"
  required_providers {
    sonarqube = {
      source  = "jdamata/sonarqube"
      version = "~> 0.16.30"
    }
  }
  backend "local" {}
}

variable "sonar_host" {
  type = string
}

variable "sonar_token" {
  type      = string
  sensitive = true
}

provider "sonarqube" {
  host  = var.sonar_host
  token = var.sonar_token
}

# Test instance points its links at itself, not at prod.
resource "sonarqube_setting" "server_base_url" {
  key   = "sonar.core.serverBaseURL"
  value = "https://sonarqube-test.acme.example"
}

# Testers may administer every project on test (never on prod).
resource "sonarqube_permissions" "testers_global" {
  group_name  = "ACME.SonarQube Testers"
  permissions = ["admin", "gateadmin", "profileadmin"]
}
