# Troubleshooting

Plans that fail after a change in the UI, and bootstrap errors.

## Fix a plan that fails after a change in the UI

For some objects changed outside OpenTofu, the provider fails instead of planning a fix:

| Error | Cause | Fix |
|---|---|---|
| `No quality gate has been found for name X` | The gate was renamed in the UI. Gates are read by name. | Rename it back in the UI. |
| `Project 'X' not found` (reading an association) | The project was deleted in the UI. | `tofu state rm 'module.team_<team>.module.<module>'`. The plan recreates the project, without its history. |
| `User with login 'X' is not found` | The user was deactivated. | Remove their `user_roles` entries. |
| `Insufficient privileges` reading a project just created | The token's user has no *Browse* on it. | Grant it, then `tofu untaint` the project. It exists, and a replace would hit `prevent_destroy`. |

## Bootstrap errors

**`generate` exits with `CONFLICT - exist in SonarQube but cannot be imported`.** With `manage_alm: true`
this is the GitHub integration, and expected. See step 5 of
[Manage the GitHub integration and bindings](bootstrap/github.md#manage-the-github-integration-and-bindings).

**`generate` exits with `project binding(s) the token cannot read`.** `fetch` got an error other than
SonarQube's "not bound" 404 for these projects (listed with the status in
`.bootstrap/main/raw/sonarqube/unreadable_bindings.json`). Without the binding, the data would drop it and the
apply would delete it. A 401 or 403: use a user token of an admin. A 404 "not found": the project was
deleted or renamed during the fetch. Then fetch again.

**No project file has a `binding`.** Check, in this order:

1. You ran `generate` with `FORCE=1` after the last fetch.
2. The raw data has bindings ([Check what the fetch read](bootstrap/operations.md#check-what-the-fetch-read)). If it has none but
   SonarQube shows some, test one project with the token the fetch used:

   ```bash
   mise exec -- bash -c 'curl -s -w "\nHTTP %{http_code}\n" -H "Authorization: Bearer $SONAR_TOKEN" "$SONAR_HOST/api/alm_settings/get_binding?project=PROJECT_KEY"'
   ```

   A 403 means the token can't read bindings: use a user token of an admin, then fetch again. A 200 with a
   binding means the raw data is stale or from another host: fetch again.

**`Project '...' not found` from `resourceSonarqubeQualityGateProjectAssociationRead`.** Two causes:

1. **The gate name contains `/`.** Provider 0.16.30 builds the ID as `<gate>/<project>` and splits it on `/`,
   so "Team A/B" with `PAY:x` reads project `B`. An import ID can't fix this, and a created association fails
   the same way on every later plan. Quality profile associations break the same way, silently: the
   association leaves the state and is planned again each time. `generate` leaves those associations out, so
   they stay as they are in SonarQube, and lists the names in `needs_rename.csv`. Rename them in SonarQube
   (UI, `api/qualitygates/rename` or `api/qualityprofiles/rename`), then run `fetch` and `generate` again. The
   associations come back.
2. **The project doesn't exist under that key**, because it was deleted or renamed after the fetch. Fetch
   again shortly before you plan. For an existing state, `tofu state rm` the project's resources or fix the
   key.

Other IDs are safe: main branches (`release/1.0`), bindings (`org/repo`) and links split only on the first
`/`, and project keys can't contain `/`.
