provider "sonarqube" {
  # Written here, so that no plan runs against the other instance.
  host  = "https://sonarqube-test.example.com"
  token = var.sonarqube_token
}
