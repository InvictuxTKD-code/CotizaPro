import json
import logging
import urllib.error
import urllib.request
from groq import Groq, APIError

from django.conf import settings

log = logging.getLogger(__name__)


class Proveedor:
    nombre = "ninguno"

    def responder(self, instrucciones, mensajes):
        return None


class SinProveedor(Proveedor):
    pass


class OpenAIProveedor(Proveedor):
    nombre = "openai"

    URL = "https://api.openai.com/v1/chat/completions"

    def responder(self, instrucciones, mensajes):

        clave = settings.OPENAI_API_KEY.strip()

        if not clave:
            return None

        cuerpo = json.dumps({
            "model": settings.CHAT_MODELO,
            "messages": [
                {
                    "role": "system",
                    "content": instrucciones
                },
                *mensajes
            ],
            "max_completion_tokens": 400,
            "store": False
        }).encode("utf-8")

        req = urllib.request.Request(
            self.URL,
            data=cuerpo,
            method="POST",
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {clave}"
            }
        )

        try:
            with urllib.request.urlopen(
                req,
                timeout=settings.CHAT_TIMEOUT_SEGUNDOS
            ) as r:

                datos = json.load(r)

                opciones = datos.get("choices", [])

                if not opciones:
                    return None

                opcion = opciones[0]

                if opcion.get("finish_reason") != "stop":
                    return None

                mensaje = opcion.get("message", {})

                if mensaje.get("refusal"):
                    return None

                texto = mensaje.get("content")

                if not isinstance(texto, str):
                    return None

                return texto.strip() or None

        except urllib.error.HTTPError as e:

            log.warning(
                "OpenAI no disponible. Código HTTP: %s",
                e.code
            )

            return None

        except (
            urllib.error.URLError,
            TimeoutError,
            ValueError,
            OSError,
            TypeError,
            AttributeError,
            KeyError,
            IndexError
        ) as e:

            log.warning(
                "Error de conexión con OpenAI: %s",
                type(e).__name__
            )

            return None


class ClaudeProveedor(Proveedor):
    nombre = "claude"

    URL = "https://api.anthropic.com/v1/messages"

    def responder(self, instrucciones, mensajes):

        clave = settings.ANTHROPIC_API_KEY

        if not clave:
            return None

        cuerpo = json.dumps({
            "model": settings.CHAT_MODELO,
            "max_tokens": 400,
            "system": instrucciones,
            "messages": mensajes
        }).encode()

        req = urllib.request.Request(
            self.URL,
            data=cuerpo,
            method="POST",
            headers={
                "content-type": "application/json",
                "x-api-key": clave,
                "anthropic-version": "2023-06-01"
            }
        )

        try:
            with urllib.request.urlopen(
                req,
                timeout=settings.CHAT_TIMEOUT_SEGUNDOS
            ) as r:

                datos = json.load(r)

                texto = "".join(
                    b.get("text", "")
                    for b in datos.get("content", [])
                    if b.get("type") == "text"
                ).strip()

                return texto or None

        except (
            urllib.error.URLError,
            TimeoutError,
            ValueError,
            OSError
        ) as e:

            log.warning(
                "Proveedor Claude no disponible: %s",
                type(e).__name__
            )

            return None


class GroqProveedor(Proveedor):
    nombre = "groq"

    def responder(self, instrucciones, mensajes):

        clave = settings.GROQ_API_KEY.strip()

        if not clave:
            return None

        try:
            cliente = Groq(
                api_key=clave,
                timeout=settings.CHAT_TIMEOUT_SEGUNDOS,
                max_retries=0
            )

            respuesta = cliente.chat.completions.create(
                model=settings.CHAT_MODELO,
                messages=[
                    {
                        "role": "system",
                        "content": instrucciones
                    },
                    *mensajes
                ],
                temperature=0.5,
                max_completion_tokens=2048,
                reasoning_effort="low",
                include_reasoning=False,
                stream=False
            )

            if not respuesta.choices:
                return None

            opcion = respuesta.choices[0]

            if opcion.finish_reason != "stop":
                return None

            texto = opcion.message.content

            if not isinstance(texto, str):
                return None

            return texto.strip() or None

        except APIError as e:

            log.warning(
                "Error de Groq: %s",
                type(e).__name__
            )

            return None

PROVEEDORES = {
    "groq": GroqProveedor,
    "openai": OpenAIProveedor,
    "claude": ClaudeProveedor,
    "ninguno": SinProveedor
}


def obtener_proveedor():
    return PROVEEDORES.get(
        settings.CHAT_PROVEEDOR,
        SinProveedor
    )()