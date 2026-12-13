from django.contrib import admin

from operaciones.models import (
    Destino,
    DestinoProvincia,
    Evidencia,
    EvidenciaProvincia,
    Notificacion,
    Posicion,
    Ruta,
    RutaDestino,
)


@admin.register(Destino)
class DestinoAdmin(admin.ModelAdmin):
    list_display = ("codigo_externo", "campana", "cliente", "fecha", "tipo_servicio", "estado")
    list_filter = ("estado", "tipo_servicio", "fecha")
    search_fields = ("codigo_externo", "campana", "nombre_receptor")


@admin.register(DestinoProvincia)
class DestinoProvinciaAdmin(admin.ModelAdmin):
    list_display = (
        "codigo_orden",
        "cliente",
        "fecha",
        "tipo_servicio",
        "modalidad",
        "zona",
        "estatus",
        "campana",
    )
    list_filter = ("tipo_servicio", "modalidad", "zona", "estatus", "fecha")
    search_fields = ("codigo_orden", "campana", "nombres", "apellidos", "dni")


@admin.register(Ruta)
class RutaAdmin(admin.ModelAdmin):
    list_display = ("id", "cliente", "fecha", "conductor", "estado", "dentro_de_lima")
    list_filter = ("estado", "fecha")


@admin.register(RutaDestino)
class RutaDestinoAdmin(admin.ModelAdmin):
    list_display = ("ruta", "orden", "destino")


@admin.register(Evidencia)
class EvidenciaAdmin(admin.ModelAdmin):
    list_display = ("destino", "subido_por", "creado_en")


@admin.register(EvidenciaProvincia)
class EvidenciaProvinciaAdmin(admin.ModelAdmin):
    list_display = ("destino", "subido_por", "creado_en")


@admin.register(Posicion)
class PosicionAdmin(admin.ModelAdmin):
    list_display = ("ruta", "latitud", "longitud", "registrado_en")


@admin.register(Notificacion)
class NotificacionAdmin(admin.ModelAdmin):
    list_display = ("usuario", "tipo", "leida", "creado_en")
