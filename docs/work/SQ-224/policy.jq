# Reads `tofu show -json tfplan`: one line for each mistake that a plan lets through. No line: fine.
(.resource_changes // []) as $all
| ($all | map(select(.type == "sonarqube_project"))) as $projects
| ($projects | map(select(.change.actions == ["create"]) | .change.after.project)) as $new
| ($projects | map(select(.change.actions == ["forget"]) | .change.before.project)) as $gone
| ($projects | map(select(.change.after != null) | .change.after.project) | group_by(.) | map(select(length > 1)[0])) as $twice
| ($gone[] | select(IN($new[])) | "\(.) moves to another team without a moved block"),
  ($twice[] | "\(.) belongs to two teams"),
  ($all[] | select(.change.after.permissions? // [] | index("admin")) | select(.change.after.project_key? // "" != "") | "\(.address) gives admin on \(.change.after.project_key)")
