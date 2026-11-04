from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("operaciones", "0009_destino_reprogramacion"),
    ]

    operations = [
        migrations.RemoveField(model_name="destino", name="reprogramacion_pendiente"),
        migrations.RemoveField(model_name="destino", name="fecha_anterior"),
        migrations.RemoveField(model_name="destino", name="motivo_reprogramacion"),
        migrations.AlterField(
            model_name="destino",
            name="estado",
            field=models.CharField(
                choices=[
                    ("NO_INICIADO", "No iniciado"),
                    ("EN_PROCESO", "En proceso"),
                    ("PENDIENTE", "Pendiente"),
                    ("EXITOSO", "Exitoso"),
                    ("FALLIDO", "Fallido"),
                    ("REPROGRAMADO", "Reprogramado"),
                ],
                default="NO_INICIADO",
                max_length=20,
            ),
        ),
    ]
