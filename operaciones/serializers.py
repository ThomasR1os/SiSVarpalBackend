from datetime import datetime

from django.conf import settings
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import serializers

from catalogos.models import Cliente, Motivo, Punto, Vehiculo
from catalogos.serializers import PuntoBreveSerializer, VehiculoBreveSerializer
from operaciones.models import Destino, DestinoProvincia, Evidencia, EvidenciaProvincia, Notificacion, Posicion, Ruta
from operaciones.services.destinos import actualizar_destino, crear_destino
from operaciones.services.destinos_provincia import actualizar_destino_provincia, crear_destino_provincia
from operaciones.services.geo import distancia_de_linea, segundos_de_viaje
from operaciones.services.rutas import actualizar_ruta, crear_ruta
from config.coordenadas import CoordenadaField, coordenada_texto
from usuarios.models import Rol, Usuario
from usuarios.serializers import UsuarioBreveSerializer


class DestinoSerializer(serializers.ModelSerializer):
    latitud = CoordenadaField()
    longitud = CoordenadaField()
    cliente_id = serializers.IntegerField(source="cliente.id", read_only=True)
    sede_id = serializers.IntegerField(source="sede.id", read_only=True, allow_null=True)
    motivo_id = serializers.IntegerField(source="motivo.id", read_only=True, allow_null=True)
    motivo_descripcion = serializers.SerializerMethodField()
    ruta_id = serializers.SerializerMethodField()
    hora_inicio_descarga = serializers.SerializerMethodField()
    hora_fin_descarga = serializers.SerializerMethodField()

    class Meta:
        model = Destino
        fields = [
            "id",
            "cliente_id",
            "fecha",
            "codigo_externo",
            "tipo_servicio",
            "sede_id",
            "documento_receptor",
            "nombre_receptor",
            "apellido_receptor",
            "telefono_receptor",
            "direccion",
            "distrito",
            "referencia",
            "latitud",
            "longitud",
            "motivo_servicio",
            "campana",
            "observaciones",
            "datos_extra",
            "estado",
            "motivo_id",
            "motivo_descripcion",
            "observacion_cierre",
            "ruta_id",
            "hora_inicio_descarga",
            "hora_fin_descarga",
            "creado_en",
            "actualizado_en",
        ]

    def get_motivo_descripcion(self, obj):
        motivo = obj.motivo
        if motivo is None:
            return None
        return motivo.descripcion

    def get_ruta_id(self, obj):
        if hasattr(obj, "asignacion"):
            return obj.asignacion.ruta_id
        return None

    def get_hora_inicio_descarga(self, obj):
        return _hora_parada(obj, "hora_inicio_descarga")

    def get_hora_fin_descarga(self, obj):
        return _hora_parada(obj, "hora_fin_descarga")


class DestinoWriteSerializer(serializers.Serializer):
    cliente_id = serializers.PrimaryKeyRelatedField(source="cliente", queryset=Cliente.objects.all())
    fecha = serializers.DateField()
    codigo_externo = serializers.CharField()
    tipo_servicio = serializers.ChoiceField(choices=Destino.TipoServicio.choices)
    sede_id = serializers.PrimaryKeyRelatedField(
        source="sede", queryset=Punto.objects.all(), required=False, allow_null=True
    )
    documento_receptor = serializers.CharField(required=False, allow_blank=True)
    nombre_receptor = serializers.CharField(required=False, allow_blank=True)
    apellido_receptor = serializers.CharField(required=False, allow_blank=True)
    telefono_receptor = serializers.CharField(required=False, allow_blank=True)
    direccion = serializers.CharField(required=False, allow_blank=True)
    distrito = serializers.CharField(required=False, allow_blank=True)
    referencia = serializers.CharField(required=False, allow_blank=True)
    latitud = CoordenadaField(required=False, allow_null=True)
    longitud = CoordenadaField(required=False, allow_null=True)
    motivo_servicio = serializers.CharField()
    campana = serializers.CharField(required=False, allow_blank=True, max_length=255)
    observaciones = serializers.CharField(required=False, allow_blank=True)
    datos_extra = serializers.JSONField(required=False)

    def create(self, validated_data):
        cliente = validated_data.pop("cliente")
        return crear_destino(cliente=cliente, datos=validated_data, usuario=self.context["request"].user)

    def update(self, instance, validated_data):
        validated_data.pop("cliente", None)
        return actualizar_destino(instance, validated_data)


class ParadaSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    orden = serializers.IntegerField()
    destino_id = serializers.IntegerField()
    codigo_externo = serializers.CharField(source="destino.codigo_externo")
    campana = serializers.CharField(source="destino.campana")
    tipo_servicio = serializers.CharField(source="destino.tipo_servicio")
    estado = serializers.CharField(source="destino.estado")
    direccion = serializers.CharField(source="destino.direccion")
    distrito = serializers.CharField(source="destino.distrito")
    latitud = CoordenadaField(source="destino.latitud")
    longitud = CoordenadaField(source="destino.longitud")
    nombre_receptor = serializers.CharField(source="destino.nombre_receptor")
    apellido_receptor = serializers.CharField(source="destino.apellido_receptor")
    hora_estimada = serializers.DateTimeField(allow_null=True)
    hora_llegada = serializers.DateTimeField(allow_null=True)
    hora_salida = serializers.DateTimeField(allow_null=True)
    hora_inicio_descarga = serializers.TimeField(allow_null=True)
    hora_fin_descarga = serializers.TimeField(allow_null=True)


class RutaSerializer(serializers.ModelSerializer):
    cliente_id = serializers.IntegerField(source="cliente.id")
    cliente_nombre = serializers.CharField(source="cliente.razon_social")
    conductor = UsuarioBreveSerializer()
    vehiculo = VehiculoBreveSerializer()
    auxiliares = serializers.SerializerMethodField()
    base_origen = PuntoBreveSerializer()
    base_final = PuntoBreveSerializer()
    paradas = ParadaSerializer(many=True)

    class Meta:
        model = Ruta
        fields = [
            "id",
            "cliente_id",
            "cliente_nombre",
            "fecha",
            "estado",
            "conductor",
            "vehiculo",
            "auxiliares",
            "base_origen",
            "base_final",
            "paradas",
            "distancia_metros",
            "duracion_segundos",
            "geometria_cliente",
            "geometria_empresa",
            "dentro_de_lima",
            "iniciada_en",
            "llegada_base_en",
            "finalizada_en",
            "ultima_latitud",
            "ultima_longitud",
            "ultima_posicion_en",
        ]

    def get_auxiliares(self, obj):
        return UsuarioBreveSerializer([item.usuario for item in obj.auxiliares.all()], many=True).data

    def to_representation(self, instance):
        data = super().to_representation(instance)
        request = self.context.get("request")
        usuario = getattr(request, "user", None)
        if usuario is not None and getattr(usuario, "rol_nombre", "") == Rol.Nombre.CLIENTE:
            data.pop("base_final", None)
            data.pop("geometria_empresa", None)
            if instance.distancia_cliente_metros or instance.duracion_cliente_segundos:
                data["distancia_metros"] = instance.distancia_cliente_metros
                data["duracion_segundos"] = instance.duracion_cliente_segundos
            else:
                metros = distancia_de_linea(instance.geometria_cliente)
                data["distancia_metros"] = metros
                data["duracion_segundos"] = segundos_de_viaje(metros)
            data["ultima_latitud"] = None
            data["ultima_longitud"] = None
            data["ultima_posicion_en"] = None
        else:
            data["ultima_latitud"] = coordenada_texto(instance.ultima_latitud)
            data["ultima_longitud"] = coordenada_texto(instance.ultima_longitud)
        return data


class RutaWriteSerializer(serializers.Serializer):
    cliente_id = serializers.PrimaryKeyRelatedField(source="cliente", queryset=Cliente.objects.all())
    fecha = serializers.DateField()
    conductor_id = serializers.PrimaryKeyRelatedField(
        source="conductor",
        queryset=Usuario.objects.filter(rol__nombre=Rol.Nombre.CONDUCTOR, is_active=True),
    )
    vehiculo_id = serializers.PrimaryKeyRelatedField(source="vehiculo", queryset=Vehiculo.objects.filter(activo=True))
    auxiliar_ids = serializers.PrimaryKeyRelatedField(
        source="auxiliares",
        many=True,
        required=False,
        queryset=Usuario.objects.filter(rol__nombre=Rol.Nombre.AUXILIAR, is_active=True),
        default=list,
    )
    base_origen_id = serializers.PrimaryKeyRelatedField(
        source="base_origen",
        queryset=Punto.objects.filter(activo=True),
        required=False,
        allow_null=True,
        default=None,
    )
    base_final_id = serializers.PrimaryKeyRelatedField(
        source="base_final",
        queryset=Punto.objects.filter(activo=True),
        required=False,
        allow_null=True,
        default=None,
    )
    destino_ids = serializers.PrimaryKeyRelatedField(
        source="destinos",
        many=True,
        required=False,
        queryset=Destino.objects.all(),
    )
    optimizar = serializers.BooleanField(required=False, default=False)

    def validate(self, attrs):
        if self.instance is None and not attrs.get("destinos"):
            raise serializers.ValidationError({"destino_ids": ["La ruta necesita al menos un destino."]})
        return attrs

    def create(self, validated_data):
        return crear_ruta(
            cliente=validated_data["cliente"],
            fecha=validated_data["fecha"],
            conductor=validated_data["conductor"],
            vehiculo=validated_data["vehiculo"],
            auxiliares=validated_data.get("auxiliares", []),
            base_origen=validated_data.get("base_origen"),
            base_final=validated_data.get("base_final"),
            destinos=validated_data["destinos"],
            creado_por=self.context["request"].user,
            optimizar=validated_data.get("optimizar", False),
            permitir_fecha_pasada=True,
        )

    def update(self, instance, validated_data):
        validated_data.pop("cliente", None)
        return actualizar_ruta(instance, validated_data)


class OptimizarSerializer(serializers.Serializer):
    cliente_id = serializers.PrimaryKeyRelatedField(source="cliente", queryset=Cliente.objects.all())
    fecha = serializers.DateField()
    base_origen_id = serializers.PrimaryKeyRelatedField(
        source="base_origen",
        queryset=Punto.objects.filter(activo=True),
        required=False,
        allow_null=True,
    )
    base_final_id = serializers.PrimaryKeyRelatedField(
        source="base_final",
        queryset=Punto.objects.filter(activo=True),
        required=False,
        allow_null=True,
    )
    destino_ids = serializers.PrimaryKeyRelatedField(source="destinos", many=True, queryset=Destino.objects.all())


class OrdenSerializer(serializers.Serializer):
    destino_ids = serializers.ListField(child=serializers.IntegerField(), allow_empty=False)


class ReprogramarSerializer(serializers.Serializer):
    fecha = serializers.DateField()


class PosicionSerializer(serializers.ModelSerializer):
    latitud = CoordenadaField()
    longitud = CoordenadaField()
    precision_metros = serializers.FloatField(required=False, allow_null=True)
    velocidad_kmh = serializers.FloatField(required=False, allow_null=True)
    rumbo = serializers.FloatField(required=False, allow_null=True)

    class Meta:
        model = Posicion
        fields = [
            "id",
            "latitud",
            "longitud",
            "precision_metros",
            "velocidad_kmh",
            "rumbo",
            "registrado_en",
        ]
        read_only_fields = ["id", "registrado_en"]


class EvidenciaSerializer(serializers.ModelSerializer):
    archivo = serializers.SerializerMethodField()

    class Meta:
        model = Evidencia
        fields = ["id", "archivo", "creado_en"]

    def get_archivo(self, obj):
        url = obj.archivo or ""
        if url.startswith("http://") or url.startswith("https://"):
            return url
        request = self.context.get("request")
        ruta = url if url.startswith("/") else f"{settings.MEDIA_URL}{url}"
        if request is None:
            return ruta
        return request.build_absolute_uri(ruta)


class NotificacionSerializer(serializers.ModelSerializer):
    ruta_id = serializers.IntegerField(source="ruta.id")

    class Meta:
        model = Notificacion
        fields = ["id", "ruta_id", "tipo", "titulo", "cuerpo", "leida", "creado_en"]


class HoraLimaField(serializers.TimeField):
    """Hora del día en America/Lima. Un datetime se convierte a esa zona antes de guardar la hora."""

    def to_internal_value(self, data):
        if isinstance(data, datetime):
            return _hora_en_lima(data)
        if isinstance(data, str):
            instante = parse_datetime(data.strip())
            if instante is not None:
                return _hora_en_lima(instante)
        return super().to_internal_value(data)


class TrasladoConductorSerializer(serializers.Serializer):
    sede_id = serializers.PrimaryKeyRelatedField(
        source="sede",
        queryset=Punto.objects.filter(activo=True, cliente__isnull=False).exclude(es_sede=False, es_principal=False),
    )
    codigo_externo = serializers.CharField(required=False, allow_blank=True)
    motivo_servicio = serializers.CharField()
    observaciones = serializers.CharField(required=False, allow_blank=True)


class CorregirCierreSerializer(serializers.Serializer):
    resultado = serializers.ChoiceField(
        choices=[
            Destino.Estado.EXITOSO,
            Destino.Estado.FALLIDO,
            Destino.Estado.REPROGRAMADO,
            Destino.Estado.PENDIENTE,
        ]
    )
    motivo_id = serializers.PrimaryKeyRelatedField(
        source="motivo",
        queryset=Motivo.objects.filter(activo=True),
        required=False,
        allow_null=True,
    )
    observacion = serializers.CharField(required=False, allow_blank=True)


class GeoreferenciaSerializer(serializers.Serializer):
    latitud = CoordenadaField()
    longitud = CoordenadaField()


class CierreSerializer(serializers.Serializer):
    resultado = serializers.ChoiceField(
        choices=[Destino.Estado.EXITOSO, Destino.Estado.FALLIDO, Destino.Estado.REPROGRAMADO]
    )
    motivo_id = serializers.PrimaryKeyRelatedField(
        source="motivo",
        queryset=Motivo.objects.filter(activo=True),
        required=False,
        allow_null=True,
    )
    observacion = serializers.CharField(required=False, allow_blank=True)
    hora_inicio_descarga = HoraLimaField()
    hora_fin_descarga = HoraLimaField()

    def validate(self, attrs):
        if attrs["hora_fin_descarga"] < attrs["hora_inicio_descarga"]:
            raise serializers.ValidationError(
                {"hora_fin_descarga": ["La hora de fin de descarga no puede ser anterior al inicio."]}
            )
        return attrs


def _hora_parada(destino, campo):
    asignacion = getattr(destino, "asignacion", None)
    if asignacion is None:
        return None
    valor = getattr(asignacion, campo)
    if valor is None:
        return None
    return valor.isoformat()


def _hora_en_lima(instante):
    if timezone.is_naive(instante):
        instante = timezone.make_aware(instante, timezone.get_current_timezone())
    return timezone.localtime(instante).time().replace(microsecond=0)


class EvidenciaProvinciaSerializer(serializers.ModelSerializer):
    archivo = serializers.SerializerMethodField()

    class Meta:
        model = EvidenciaProvincia
        fields = ["id", "archivo", "creado_en"]

    def get_archivo(self, obj):
        url = obj.archivo or ""
        if url.startswith("http://") or url.startswith("https://"):
            return url
        request = self.context.get("request")
        ruta = url if url.startswith("/") else f"{settings.MEDIA_URL}{url}"
        if request is None:
            return ruta
        return request.build_absolute_uri(ruta)


class DestinoProvinciaSerializer(serializers.ModelSerializer):
    cliente_id = serializers.IntegerField(source="cliente.id", read_only=True)
    evidencias = EvidenciaProvinciaSerializer(many=True, read_only=True)

    class Meta:
        model = DestinoProvincia
        fields = [
            "id",
            "cliente_id",
            "codigo_orden",
            "fecha",
            "dni",
            "nombres",
            "apellidos",
            "direccion",
            "provincia",
            "departamento",
            "celular",
            "descripcion",
            "campana",
            "tipo_servicio",
            "modalidad",
            "zona",
            "fecha_recojo_tp",
            "fecha_recojo_usuario",
            "fecha_intercambio_usuario",
            "fecha_entrega",
            "fecha_entrega_tp",
            "peso_1",
            "peso_2",
            "estatus",
            "observaciones",
            "evidencias",
            "creado_en",
            "actualizado_en",
        ]


class DestinoProvinciaWriteSerializer(serializers.Serializer):
    cliente_id = serializers.PrimaryKeyRelatedField(source="cliente", queryset=Cliente.objects.filter(activo=True))
    codigo_orden = serializers.CharField()
    fecha = serializers.DateField()
    dni = serializers.CharField()
    nombres = serializers.CharField()
    apellidos = serializers.CharField()
    direccion = serializers.CharField()
    provincia = serializers.CharField()
    departamento = serializers.CharField()
    celular = serializers.CharField()
    descripcion = serializers.CharField()
    campana = serializers.CharField(required=False, allow_blank=True, max_length=255)
    tipo_servicio = serializers.ChoiceField(choices=DestinoProvincia.TipoServicio.choices)
    modalidad = serializers.ChoiceField(choices=DestinoProvincia.Modalidad.choices)
    zona = serializers.ChoiceField(choices=DestinoProvincia.Zona.choices)
    fecha_recojo_tp = serializers.DateField(required=False, allow_null=True)
    fecha_recojo_usuario = serializers.DateField(required=False, allow_null=True)
    fecha_intercambio_usuario = serializers.DateField(required=False, allow_null=True)
    fecha_entrega = serializers.DateField(required=False, allow_null=True)
    fecha_entrega_tp = serializers.DateField(required=False, allow_null=True)
    peso_1 = serializers.DecimalField(max_digits=10, decimal_places=3, required=False, allow_null=True)
    peso_2 = serializers.DecimalField(max_digits=10, decimal_places=3, required=False, allow_null=True)
    estatus = serializers.ChoiceField(
        choices=DestinoProvincia.Estatus.choices,
        required=False,
        allow_blank=True,
    )
    observaciones = serializers.CharField(required=False, allow_blank=True)

    def create(self, validated_data):
        cliente = validated_data.pop("cliente")
        return crear_destino_provincia(
            cliente=cliente,
            datos=validated_data,
            usuario=self.context["request"].user,
        )

    def update(self, instance, validated_data):
        validated_data.pop("cliente", None)
        return actualizar_destino_provincia(instance, validated_data)
