[.planned_values | .. | objects | select(.type? and .values? and .mode? == "managed")
 | {address, type, team: (.address | split(".")[1]), project: (.values.project // .values.project_key // .values.projectkey), permissions: (.values.permissions // [])}
 | select(.project)] as $all
| ($all | map(select(.type == "sonarqube_project")) | group_by(.project)) as $owners
| ($owners | map({key: .[0].project, value: .[0].team}) | from_entries) as $owner
| ($owners[] | select(length > 1) | "two teams have \(.[0].project): \(map(.team) | join(", "))"),
  ($all[] | select($owner[.project] != .team) | "\(.address) writes to \(.project), not a project of \(.team)"),
  ($all[] | select(.permissions | index("admin")) | "\(.address) gives admin on \(.project)")
