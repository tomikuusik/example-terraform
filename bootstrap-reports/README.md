# Testbed setup (temporary branch)

`experiment` bootstrapped against the testbed instance (fetch, transform, generate), stopped before the plan.
The files here are copies of `.bootstrap/reports/` (git-ignored elsewhere). generate printed:

    14088 import, 3469 idempotent, 0 new, 0 conflict
    Expected first plan: 14088 to import, 3469 to add (idempotent + new), 0 to destroy.

Never merge this branch.
