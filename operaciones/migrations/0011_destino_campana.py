from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("operaciones", "0010_destino_estado_reprogramado"),
    ]

    operations = [
        migrations.AddField(
            model_name="destino",
            name="campana",
            field=models.CharField(blank=True, default="", max_length=255, verbose_name="campaña"),
        ),
    ]
