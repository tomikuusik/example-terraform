# What every project of the catch-all gets. Edit by hand; uncomment what you need.
#   link              a guide link on each project: a name that is not homepage, ci, issue, scm or scm_dev, and a URL
#   group_permissions group => permissions on each project (codeviewer and user are left out on public projects)
#   quality_gate      the name of the quality gate of each project
locals {
  unmanaged_rules = {
    # link = { name = "Onboarding", url = "https://wiki.acme.example/sonarqube/onboarding" }
    # group_permissions = {
    #   Devs   = ["codeviewer", "user"]
    #   Admins = ["admin"]
    # }
    # quality_gate = "Sonar way"
  }
}
