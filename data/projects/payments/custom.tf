module "checkout" {
  source = "./checkout"
}

# public: the testbed's catch-all permission template gives nobody but old-team access to a new private project.
locals {
  custom = merge(module.checkout.projects, {
    "payments:invoices" = {
      name       = "Invoices"
      visibility = "public"
      tags       = ["hcl"]
      gate       = "Standard"
      profiles   = { java = "Team Java" }
    }
  })
}
