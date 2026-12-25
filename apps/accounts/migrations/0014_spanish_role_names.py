from django.db import migrations

NAMES = {
    "Admins": "Administrador",
    "Principal Exec": "Ejecutivo principal",
    "Secondary Exec": "Ejecutivo secundario",
    "Employees": "Empleado",
}


def _rename(apps, names):
    Group = apps.get_model("auth", "Group")
    for old_name, new_name in names.items():
        old = Group.objects.filter(name=old_name).first()
        if old is None:
            continue
        new = Group.objects.filter(name=new_name).first()
        if new is None:
            old.name = new_name
            old.save(update_fields=["name"])
            continue
        # Both rows exist: move members and permissions onto the kept one.
        new.user_set.add(*old.user_set.all())
        new.permissions.add(*old.permissions.all())
        old.delete()


def to_spanish(apps, schema_editor):
    _rename(apps, NAMES)


def to_english(apps, schema_editor):
    _rename(apps, {new: old for old, new in NAMES.items()})


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0013_can_edit_report_permission"),
        ("auth", "0012_alter_user_first_name_max_length"),
    ]

    operations = [migrations.RunPython(to_spanish, to_english)]
