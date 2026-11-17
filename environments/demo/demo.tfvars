# DEMO ONLY: identities a real instance gets from AD/SCIM/SSO.
demo_groups = ["ACME.Team Payments", "ACME.Team Search"]
demo_users  = ["ci-billing"]

# The bootstrap token belongs to "admin"; in a real setup this is a dedicated service account.
demo_service_account = { login = "admin", group = "ACME.SonarQube Service" }

instance_settings = {
  "sonar.core.serverBaseURL" = "https://sonarqube.acme.example"
}
