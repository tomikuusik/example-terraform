# public: a private project would need a permission template that lets the token's user in.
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
