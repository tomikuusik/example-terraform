output "depths" {
  description = "<language>/<name> => inheritance depth: 0 for a profile without a managed parent."
  value = merge(
    { for key in local.depth_0 : key => 0 },
    { for key in local.depth_1 : key => 1 },
    { for key in local.depth_2 : key => 2 },
    { for key in local.depth_3 : key => 3 },
    { for key in local.depth_4 : key => 4 },
  )

  precondition {
    condition     = length(local.too_deep) == 0
    error_message = "A quality profile inherits through more than four managed profiles, or its parents form a loop; rules.tf writes out five depths: ${join(", ", local.too_deep)}."
  }
}

output "quality_profiles" {
  description = "<language>/<name> => profile key."
  value       = { for name, profile in sonarqube_qualityprofile.this : name => profile.key }
}

output "revisions" {
  description = "<language>/<name> => a hash of the profile's rules and of the rules of every profile it inherits from. A changed hash applies the rules of the profiles that inherit from it again. Not for depth 4: nothing inherits from it."
  value       = merge(local.revision_0, local.revision_1, local.revision_2, local.revision_3)
}
