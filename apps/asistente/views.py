import json

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, StreamingHttpResponse
from django.views.decorators.http import require_POST

from . import historial
from .pedido import PedidoInvalido, leer_pedido
from .services import conversar


def _sse(evento: str, datos: dict) -> str:
    return f"event: {evento}\ndata: {json.dumps(datos, ensure_ascii=False, default=str)}\n\n"


@require_POST
@login_required
def mensaje(request):
    """Responde un mensaje del chat como eventos SSE."""
    if not settings.DEEPSEEK_API_KEY:
        return JsonResponse({"error": "Falta DEEPSEEK_API_KEY en el archivo .env."}, status=503)
    try:
        pedido = leer_pedido(request.body)
    except PedidoInvalido as error:
        return JsonResponse({"error": str(error)}, status=400)
    eventos = (_sse(evento, datos) for evento, datos in conversar(pedido, request.session))
    respuesta = StreamingHttpResponse(eventos, content_type="text/event-stream; charset=utf-8")
    respuesta["Cache-Control"] = "no-cache"
    respuesta["X-Accel-Buffering"] = "no"
    return respuesta


@require_POST
@login_required
def reiniciar(request):
    historial.borrar(request.session)
    return JsonResponse({"ok": True})
