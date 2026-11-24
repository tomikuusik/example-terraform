# Resources only this environment has, next to the modules. They use the modules' outputs.

# The extra standard group from the overlay (main.tf). Elsewhere groups come from the identity provider;
# here the environment creates it, and module.platform waits for it (after).
resource "sonarqube_group" "example" {
  name        = "example-auditors"
  description = "Auditors on the example instance"
}

# A webhook on the project only this environment has: module.stack.projects gives its key once the
# project exists.
resource "sonarqube_webhook" "demo" {
  name    = "demo-ci"
  url     = "https://ci.acme.example/sonar-hook"
  project = module.stack.projects["example:demo"]
}
