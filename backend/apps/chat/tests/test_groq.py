from types import SimpleNamespace
from unittest.mock import patch

import httpx
import pytest

from groq import APIConnectionError
from apps.chat.proveedores import (
    GroqProveedor,
    obtener_proveedor
)


@pytest.fixture
def configurar_groq(settings):
    settings.CHAT_PROVEEDOR = "groq"
    settings.GROQ_API_KEY = "clave-de-prueba"
    settings.CHAT_MODELO = "openai/gpt-oss-20b"
    settings.CHAT_TIMEOUT_SEGUNDOS = 8


def test_selecciona_proveedor_groq(configurar_groq):
    proveedor = obtener_proveedor()

    assert isinstance(proveedor, GroqProveedor)
    assert proveedor.nombre == "groq"


def test_groq_sin_clave(configurar_groq, settings):
    settings.GROQ_API_KEY = ""

    with patch("apps.chat.proveedores.Groq") as cliente:

        resultado = GroqProveedor().responder(
            "Responde en español",
            [{"role": "user", "content": "Hola"}]
        )

        assert resultado is None
        cliente.assert_not_called()


def test_groq_respuesta_correcta(configurar_groq):

    with patch("apps.chat.proveedores.Groq") as cliente:

        completar = cliente.return_value.chat.completions.create

        completar.return_value = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    finish_reason="stop",
                    message=SimpleNamespace(
                        content="Hola, soy CotizaPro."
                    )
                )
            ]
        )

        resultado = GroqProveedor().responder(
            "Responde en español",
            [{"role": "user", "content": "Hola"}]
        )

        assert resultado == "Hola, soy CotizaPro."

        argumentos = completar.call_args.kwargs

        assert argumentos["model"] == "openai/gpt-oss-20b"
        assert argumentos["messages"][0]["role"] == "system"
        assert argumentos["include_reasoning"] is False


def test_groq_sin_respuesta(configurar_groq):

    with patch("apps.chat.proveedores.Groq") as cliente:

        cliente.return_value.chat.completions.create.return_value = (
            SimpleNamespace(choices=[])
        )

        resultado = GroqProveedor().responder(
            "Responde en español",
            [{"role": "user", "content": "Hola"}]
        )

        assert resultado is None


def test_groq_respuesta_incompleta(configurar_groq):

    with patch("apps.chat.proveedores.Groq") as cliente:

        cliente.return_value.chat.completions.create.return_value = (
            SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        finish_reason="length",
                        message=SimpleNamespace(
                            content="Respuesta incompleta"
                        )
                    )
                ]
            )
        )

        resultado = GroqProveedor().responder(
            "Responde en español",
            [{"role": "user", "content": "Hola"}]
        )

        assert resultado is None


def test_groq_error_conexion(configurar_groq):

    with patch("apps.chat.proveedores.Groq") as cliente:

        cliente.return_value.chat.completions.create.side_effect = (
            APIConnectionError(
                request=httpx.Request(
                    "POST",
                    "https://api.groq.com"
                )
            )
        )

        resultado = GroqProveedor().responder(
            "Responde en español",
            [{"role": "user", "content": "Hola"}]
        )

        assert resultado is None


def test_groq_respuesta_vacia(configurar_groq):

    with patch("apps.chat.proveedores.Groq") as cliente:

        cliente.return_value.chat.completions.create.return_value = (
            SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        finish_reason="stop",
                        message=SimpleNamespace(
                            content="   "
                        )
                    )
                ]
            )
        )

        resultado = GroqProveedor().responder(
            "Responde en español",
            [{"role": "user", "content": "Hola"}]
        )

        assert resultado is None