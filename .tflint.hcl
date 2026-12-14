plugin "terraform" {
  enabled = true
  preset  = "all"
}

rule "terraform_unused_declarations" {
  enabled = false
}

rule "terraform_standard_module_structure" {
  enabled = false
}

rule "terraform_unused_required_providers" {
  enabled = false
}
