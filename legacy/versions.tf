terraform {
  required_version = ">= 1.9"
  required_providers {
    sonarqube = {
      source  = "jdamata/sonarqube"
      version = "~> 0.16.30"
    }
  }

  # Own local state: legacy/terraform.tfstate (git-ignored).
  backend "local" {}
}
