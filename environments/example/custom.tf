resource "sonarqube_group" "example" {
  name        = "example-auditors"
  description = "Auditors on the example instance"
}

resource "sonarqube_webhook" "demo" {
  name    = "demo-ci"
  url     = "https://ci.acme.example/sonar-hook"
  project = module.team_demo.projects["example:demo"]
}
