# DEMO ONLY: identities a real instance gets from AD/SCIM/SSO.
demo_groups = ["ACME.Team Payments", "ACME.Team Search"]
demo_users = {
  ci-billing = {
    groups = ["ACME.Team Payments"]
    tokens = { ci = { type = "USER_TOKEN", expiration_date = "2027-11-01" } }
  }
  alex-example = {
    name              = "Alex Example"
    email             = "alex@acme.example"
    groups            = ["ACME.Team Search"]
    external_identity = { provider = "github", id = "alex-example" }
  }
}

# The bootstrap token belongs to "admin"; in a real setup this is a dedicated service account.
demo_service_account = { login = "admin", group = "ACME.SonarQube Service" }

instance_settings = {
  "sonar.core.serverBaseURL" = "https://sonarqube.acme.example"
}

# community | developer | enterprise | datacenter - decides whether applications, portfolios
# and repository bindings from config/ are applied (skipped with a warning otherwise).
edition = "community"
