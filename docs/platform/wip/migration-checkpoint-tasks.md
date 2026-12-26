# Migration checkpoint

## What changes

Each app's migrations become a single generated `0001_initial`. The schema is
unchanged. No ADR decision is affected.

## Tasks

- [x] Build a reference schema from the previous migrations in a scratch database
- [x] Regenerate `0001_initial` for accounts, surveys, responses, nom035 and reports
- [x] Compare columns, collations, indexes, constraints and permissions
- [x] Remove the test that imports a deleted migration
- [x] Full suite green on a freshly created test database
- [x] Drop, recreate and migrate the local `sofias` database
- [x] Documentation: correct every live doc that names a deleted migration
