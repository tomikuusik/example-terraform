terraform {
  required_version = ">= 1.9"
  required_providers {
    sonarqube = {
      source  = "jdamata/sonarqube"
      version = "~> 0.16.30"
    }
  }

  # Default: local state next to this file (git-ignored).
  # Real setup: a remote backend with locking goes here, e.g.
  #   backend "s3" { bucket = "acme-tofu-state" key = "sonarqube/prod.tfstate" ... }
  backend "local" {}
}
