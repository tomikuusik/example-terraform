# The attributes that modules/ does not know, per object. OpenTofu drops them without a word: with "condition" for
# "conditions", a gate would lose its conditions.
locals {
  unknown_attributes = merge(
    { for name, gate in local.gates : "quality gate ${name}" => setsubtract(try(keys(gate), []), ["conditions", "is_default"]) },
    { for name, template in local.permission_templates : "permission template ${name}" => setsubtract(try(keys(template), []), ["default", "description", "groups", "project_key_pattern"]) },
    { for key, setting in local.settings : "setting ${key}" => setsubtract(try(keys(setting), []), ["field_values", "value", "values"]) },
    { "new_code_period" = setsubtract(try(keys(local.new_code_period), []), ["type", "value"]) },
    [for language, profiles in local.quality_profiles : merge(
      { for name, profile in profiles : "quality profile ${language}/${name}" => setsubtract(try(keys(profile), []), ["activate", "built_in_parent", "deactivate", "editors", "is_default", "parent"]) },
      { for name, profile in profiles : "editors of ${language}/${name}" => setsubtract(try(keys(profile.editors), []), ["groups", "users"]) },
      [for name, profile in profiles : { for rule in try(keys(profile.activate), []) : "rule ${rule} of ${language}/${name}" => setsubtract(try(keys(profile.activate[rule]), []), ["params", "severity"]) }]...
    )]...
  )

  # A profile is updated after its parent, and a parent that leaves the data takes its rules away from its children. So the
  # data must say which parents it holds.
  wrong_parents = flatten([for language, profiles in local.quality_profiles : [
    for name, profile in profiles : "${language}/${name}"
    if length(setsubtract(compact([try(profile.parent, null)]), keys(profiles))) + length(setintersection(compact([try(profile.built_in_parent, null)]), keys(profiles))) > 0
  ]])
}
