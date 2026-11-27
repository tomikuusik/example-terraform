terraform {
  required_version = ">= 1.10"
  required_providers {
    sonarqube = {
      source  = "jdamata/sonarqube"
      version = "~> 0.16.30"
    }
  }

  backend "local" {}
}

provider "sonarqube" {
  host = local.sonar_host
}
