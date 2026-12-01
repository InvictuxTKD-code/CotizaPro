from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from django.utils.crypto import constant_time_compare
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.exceptions import InvalidToken
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.utils import get_md5_hash_password
from .models import Rol, Usuario


class UsuarioSerializer(serializers.ModelSerializer):
    """Lectura/edición por el administrador (CU11). La contraseña solo se escribe."""

    password = serializers.CharField(write_only=True, required=False, min_length=8)

    class Meta:
        model = Usuario
        fields = ["id", "nombre", "correo", "rol", "activo", "ultimo_acceso", "fecha_creacion", "password"]
        read_only_fields = ["id", "ultimo_acceso", "fecha_creacion"]

    def validate_correo(self, valor):
        valor = valor.lower()
        qs = Usuario.objects.filter(correo=valor)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("Ya existe un usuario con ese correo.")
        return valor

    def validate_password(self, valor):
        validate_password(valor)
        return valor

    def create(self, datos):
        if "password" not in datos:
            raise serializers.ValidationError({
                "password": "La contraseña es obligatoria."
            })

        return Usuario.objects.create_user(
            correo=datos.pop("correo"),
            password=datos.pop("password"),
            **datos
        )

    def update(self, instancia, datos):
        password = datos.pop("password", None)
        for k, v in datos.items():
            setattr(instancia, k, v)
        if password:
            instancia.set_password(password)
        instancia.save()
        return instancia


class PerfilSerializer(serializers.ModelSerializer):
    class Meta:
        model = Usuario
        fields = [
            "id",
            "nombre",
            "correo",
            "rol",
            "correo_verificado",
            "requiere_verificacion_correo",
        ]


class LoginSerializer(serializers.Serializer):
    correo = serializers.EmailField()
    password = serializers.CharField(write_only=True)


class VerificarCorreoSerializer(serializers.Serializer):
    token = serializers.CharField(
        max_length=2048,
        write_only=True
    )

class ReenviarCorreoSerializer(serializers.Serializer):
    correo = serializers.EmailField(max_length=150)

class RecuperarPasswordSerializer(serializers.Serializer):
    correo = serializers.EmailField(max_length=150)


class RestablecerPasswordSerializer(serializers.Serializer):
    token = serializers.CharField(
        max_length=2048,
        write_only=True
    )

    password = serializers.CharField(
        min_length=8,
        max_length=128,
        write_only=True,
        trim_whitespace=False
    )

    confirmar_password = serializers.CharField(
        max_length=128,
        write_only=True,
        trim_whitespace=False
    )

    def validate(self, datos):
        if datos["password"] != datos["confirmar_password"]:
            raise serializers.ValidationError({
                "confirmar_password": "Las contraseñas no coinciden."
            })

        return datos

class RefreshSeguroSerializer(TokenRefreshSerializer):

    def validate(self, attrs):
        refresh = self.token_class(attrs["refresh"])

        usuario_id = refresh.get(
            api_settings.USER_ID_CLAIM
        )

        usuario = Usuario.objects.filter(
            pk=usuario_id,
            activo=True
        ).first()

        if usuario is None:
            raise InvalidToken(
                "La sesión ya no es válida."
            )

        if (
            usuario.requiere_verificacion_correo
            and not usuario.correo_verificado
        ):
            raise InvalidToken(
                "Debes verificar tu correo electrónico."
            )

        firma_token = refresh.get(
            api_settings.REVOKE_TOKEN_CLAIM, ""
        )

        firma_actual = get_md5_hash_password(
            usuario.password
        )

        if not constant_time_compare(
            firma_token,
            firma_actual
        ):
            raise InvalidToken(
                "La contraseña ha cambiado. Inicia sesión nuevamente."
            )

        return super().validate(attrs)


class SolicitarVerificacionSerializer(serializers.Serializer):
    password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
        max_length=128
    )