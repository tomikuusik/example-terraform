# Take over an existing state

When older OpenTofu or Terraform code already manages the instance: move its resources to the new addresses, forget what cannot move, import the rest.

## Take over an existing state

Use this when older OpenTofu code already manages the instance: an earlier bootstrap, a module restructure, or
another team's root. You plan the new code against the old state, and `moved:generate` writes `moved` blocks,
so the apply destroys nothing.

Before you begin, put the old state where `environments/prod` reads it: its backend, or a copy of the state
file.

1. If the old state uses another provider (not `jdamata/sonarqube`), add a forget rule for it to
   `bootstrap/src/sonar_iac_bootstrap/generate/moved_rules.toml`. See [Forget rules](../../reference/bootstrap.md#forget-rules) for how to write `provider`.
   Resources of another provider can't move, so they are forgotten and imported again.

   ```toml
   [[forget]]
   provider = 'registry\.example\.com/acme/sonar'
   ```

2. Remove the import blocks, because the state already manages these objects, and plan:

   ```bash
   rm -f environments/prod/imports.tf
   cd environments/prod
   mise exec -- tofu plan -out=plan.tfplan
   mise exec -- tofu show -json plan.tfplan > plan.json
   cd ../..
   ```

3. Try the moves first, then write them:

   ```bash
   mise run moved:generate -- --dry-run
   mise run moved:generate
   ```

   The summary reads `N moved, N imported, … N forgotten by [[forget]] rules, 0 unmatched`. Details are in
   `.bootstrap/prod/reports/moved.md`. If anything is unmatched, the tool writes nothing for it and exits 1: see
   [Fix unmatched deletes](existing-state.md#fix-unmatched-deletes), then go back to step 2.

4. Plan again (step 2 without the `rm`). No deletes are left. Objects that the old state didn't manage, or
   that step 1 forgot, now show as creates. Write imports for exactly those:

   ```bash
   uv run sonar-iac-bootstrap generate-imports --only-creates environments/prod/plan.json
   ```

   Check `.bootstrap/prod/reports/imports.csv` for "planned create, not covered by the generator" rows. A create
   of an object that already exists fails or makes a duplicate.

5. Plan again, then `mise run plan:csv`. Check:

   - 0 to destroy.
   - `move` rows for what moved, `forget` rows for what was forgotten, `import` rows for step 4.
   - The [expected updates](../../reference/bootstrap.md#expected-first-plan-updates), and nothing unexpected.

6. Apply. Then:

   - Delete `imports.tf`, `moved_imports.tf` and the generated part of `moved.tf`.
   - If step 1 forgot another provider, remove it from `required_providers` and the mirror.
     `tofu providers` must not list it. Keep it installable until this apply: `tofu init` still needs it while
     its resources are in the state.

You can rerun steps 2 and 3 as often as you like: the tool replaces only the part between its BEGIN and END
markers. The markers name the tool's first path (`bootstrap/generate/moved.py`), so a file written before the tool
moved into the package still works.

To forget everything that doesn't pair, instead of failing, add `--forget-unmatched` to step 3. It turns every
unpaired delete into `removed { destroy = false }`, so it also forgets objects you might have wanted to move.
Prefer a `[[forget]]` rule that names the provider or type.

## Fix unmatched deletes

`moved:generate` fails with `FAILED: N unmatched deletes` when the plan wants to delete resources it can't pair
with a create. Applying would really destroy them. `.bootstrap/prod/reports/moved.md` lists each with its reason:

| Reason | Cause | Fix |
|---|---|---|
| `no rule for type X in the config` | `moved_rules.toml` has no `[types.X]` table. | If X belongs to the old provider, add a `[[forget]]` rule for that provider. If X is a `sonarqube_*` type the new code manages, add a `[types.X]` rule (see [Move rules](../../reference/bootstrap.md#move-rules)). If X should no longer be managed, add `[[forget]] type = "X"`. |
| `its partner is in another provider, and a move cannot cross providers` | The old resource has the same type name and identity as a new one, but another provider. | Add a `[[forget]]` rule for the old provider. The next plan shows the object as a create, and step 4 imports it. |
| `no matching new resource; identity=…` | The new data doesn't have that object, or has it under another key, name or language. | Fix the data and plan again. To leave the object unmanaged, add a `[[forget]]` rule. |
| `N possible targets` | Several new resources have the same identity. | Fix the duplicate in the data. |
| `force-new change in […], and not importable` | The move would replace the object, and the rule has no `import_id`. | Make the attribute equal in the data, or add an `import_id`. |
| `matches [[forget]] …, but its resource is still in the configuration` | `removed {}` can't target a resource address the code still declares, even one with an empty `for_each`. | `tofu state rm` that instance. |

To find out where X comes from, list the providers of the deletes:

```bash
jq -r '.resource_changes[] | select(.change.actions==["delete"]) | "\(.provider_name) \(.type)"' environments/prod/plan.json | sort | uniq -c
```

For the GitHub integration, a forget rule keeps it unmanaged; the built-in move rule adopts it (see
[Manage the GitHub integration and bindings](github.md#manage-the-github-integration-and-bindings)). A key-only
entry is not a resource, so the plan deletes the integration an older state manages unless a forget rule
keeps it.
