terraform {
  required_version = ">= 1.9" # validations that refer to other variables
  required_providers {
    sonarqube = {
      source  = "jdamata/sonarqube"
      version = "~> 0.16.30"
    }
  }
}
