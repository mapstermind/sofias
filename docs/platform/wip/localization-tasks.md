# localization — Spanish role group names

## What changes

The four `auth.Group.name` values become the Spanish labels users already read:
`Admins` → *Administrador*, `Principal Exec` → *Ejecutivo principal*,
`Secondary Exec` → *Ejecutivo secundario*, `Employees` → *Empleado*. The CSV
importer's `group` column accepts only these. URL slugs do not change. There is
no compatibility path for the English values (pre-production).

**Live doc sections made wrong:** `localization.md` (*Authorization role
labels*), `auth-and-onboarding.md`, `csv-user-import.md`, `employee-roster.md`,
the user guides, `open-findings.md` #1, the `CLAUDE.md` files and `README.md`.

**ADRs:** none touched.

## Tasks

- [x] Failing tests: `test_roles.py` expects the Spanish names; a new
  `test_role_rename_migration.py` renames old rows, keeps members and
  permissions, and merges when the new row already exists
- [x] `roles.py`: constants `ADMIN`, `PRINCIPAL_EXEC`, `SECONDARY_EXEC`,
  `EMPLOYEE`; `RoleDefinition.label` returns `name`
- [x] Migration `accounts/0014_spanish_role_names.py`, reversible
- [x] Replace the `"Admins"` literals in views and styleguide with `roles.ADMIN`
- [x] Update tests and `sample_data/`; `ruff`, full `pytest`
- [x] Docs: rewrite the sections above in present tense; remove finding #1
