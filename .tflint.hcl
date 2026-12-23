plugin "terraform" {
  enabled = true
  preset  = "all"
}

# It wants a main.tf and a variables.tf in every folder, also where they would be empty.
rule "terraform_standard_module_structure" {
  enabled = false
}

# The name of a module call for a team is that of its folder, which may have a "-".
rule "terraform_naming_convention" {
  enabled = true

  module {
    format = "none"
  }
}

# Every team folder names the provider, also one without a resource of its own yet: its first one would fail without it.
rule "terraform_unused_required_providers" {
  enabled = false
}
