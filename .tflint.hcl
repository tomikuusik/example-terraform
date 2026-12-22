plugin "terraform" {
  enabled = true
  preset  = "all"
}

# It wants a main.tf and a variables.tf in every folder, also where they would be empty.
rule "terraform_standard_module_structure" {
  enabled = false
}
