# public: the testbed's catch-all permission template gives nobody but old-team access to a new private project.
locals {
  custom = {
    "payments:invoices" = {
      name       = "Invoices"
      visibility = "public"
      tags       = ["hcl"]
      gate       = "Standard"
      profiles   = { java = "Team Java" }
    }
  }
}
