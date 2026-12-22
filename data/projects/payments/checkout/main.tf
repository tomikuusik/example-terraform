locals {
  projects = {
    "payments:checkout" = {
      name       = "Checkout"
      visibility = "public"
      tags       = ["module"]
      gate       = "Strict"
      profiles   = { java = "Team Java" }
    }
  }
}
