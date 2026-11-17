# Example sources (seed data)

Tiny, deliberately imperfect code bases so the demo SonarQube has real analyses,
issues and measures. Scanned by `mise run sonar:seed` (scanner runs in a container on
the compose network). Not part of the IaC itself.

| Folder | Project key | Language | Notes |
|---|---|---|---|
| `pay-checkout/` | `PAY:checkout` | Python | a bare `except`, duplicated branch; gate "ACME Strict" (team default) |
| `pay-billing/` | `PAY:billing` | JavaScript | 5 issues, analysed with the managed "ACME JavaScript" profile |
| `srch-indexer/` | `SRCH:indexer` | Python | ~86 % duplicated lines (copy-pasted module) |
| `old-reporting/` | `OLD:reporting` | JavaScript | issues + an `eval` vulnerability; gate "Legacy Relaxed" |

`OLD:archive` is left empty on purpose (it is the deletion candidate).

All gates are green after the first scan: SonarQube evaluates the gates' *new code*
conditions only from the second analysis on. To see a gate fail, change a file (e.g. add
another issue to `pay-billing/src/invoice.js`) and run `mise run sonar:seed` again.
