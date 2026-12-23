terraform {
  required_version = "~> 1.13"

  required_providers {
    sonarqube = {
      source  = "jdamata/sonarqube"
      version = "0.16.30"
    }
  }

  backend "local" {}
}

provider "sonarqube" {
  # Written here, so that no plan runs against the other instance.
  host  = "https://sonarqube-test.example.com"
  token = var.sonarqube_token
}
