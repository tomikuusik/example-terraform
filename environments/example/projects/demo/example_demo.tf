module "example_demo" {
  source      = "../../../../modules/project"
  key         = "example:demo"
  name        = "Example demo"
  conventions = var.conventions
  visibility  = "public"
  tags        = ["demo", "showcase"]
  settings = {
    "sonar.coverage.exclusions" = "**/generated/**"
  }
  links = {
    Runbook = "https://wiki.acme.example/example-demo"
  }
  main_branch = "main"
  new_code_period = {
    type  = "REFERENCE_BRANCH"
    value = "main"
  }
}
