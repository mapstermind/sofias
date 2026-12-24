from importlib import import_module

import pytest
from django.apps import apps as django_apps
from django.contrib.auth.models import Group, Permission

pytestmark = pytest.mark.django_db

migration = import_module("apps.accounts.migrations.0014_spanish_role_names")


def test_rename_keeps_members_and_permissions(make_user):
    group = Group.objects.create(name="Principal Exec")
    permission = Permission.objects.get(codename="can_view_dashboard")
    group.permissions.add(permission)
    user = make_user(email="a@x.mx")
    user.groups.add(group)

    migration.to_spanish(django_apps, None)

    group.refresh_from_db()
    assert group.name == "Ejecutivo principal"
    assert list(group.user_set.all()) == [user]
    assert list(group.permissions.all()) == [permission]


def test_rename_merges_into_a_group_that_already_exists(make_user):
    old = Group.objects.create(name="Employees")
    new = Group.objects.create(name="Empleado")
    user = make_user(email="a@x.mx")
    user.groups.add(old)

    migration.to_spanish(django_apps, None)

    assert not Group.objects.filter(name="Employees").exists()
    assert list(new.user_set.all()) == [user]


def test_rename_reverses():
    Group.objects.create(name="Administrador")

    migration.to_english(django_apps, None)

    assert list(Group.objects.values_list("name", flat=True)) == ["Admins"]
