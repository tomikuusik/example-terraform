terraform {
  required_version = "~> 1.13"
  required_providers {
    sonarqube = {
      source  = "jdamata/sonarqube"
      version = "= 0.16.30"
    }
  }

  backend "local" {}
}
