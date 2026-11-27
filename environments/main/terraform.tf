terraform {
  required_version = ">= 1.10"
  required_providers {
    sonarqube = {
      source  = "jdamata/sonarqube"
      version = "~> 0.16.30"
    }
  }

  backend "remote" {
    hostname     = "artifactory.example.com"
    organization = "sonarqube-iac"

    workspaces {
      name = "sonarqube-main"
    }
  }
}

provider "sonarqube" {
  host = local.sonar_host
}
