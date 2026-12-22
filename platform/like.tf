# "like" takes over the conditions of another gate. The gate's own come on top, and one that is null is left out.
locals {
  gates = { for name, gate in local.quality_gates : name => merge(
    { for attribute, value in gate : attribute => value if attribute != "like" },
    { conditions = {
      for metric, condition in merge(try(local.quality_gates[gate.like].conditions, {}), try(gate.conditions, {})) : metric => condition if condition != null
    } },
  ) }

  wrong_likes = [
    for name, gate in local.quality_gates : "${name}: ${gate.like}"
    if try(gate.like, null) != null && (try(local.quality_gates[gate.like].conditions, null) == null || try(local.quality_gates[gate.like].like, null) != null)
  ]
}
