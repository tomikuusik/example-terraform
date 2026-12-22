terraform {
  backend "remote" {
    hostname     = "artifactory.example.com"
    organization = "sonarqube-iac"

    workspaces {
      name = "sonarqube-test-profiles"
    }
  }
}
