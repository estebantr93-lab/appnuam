"""Cabeceras de seguridad que Django no agrega por sí solo.

- Content-Security-Policy: solo se ejecutan scripts propios y los de Bootstrap (CDN con versión fija
  e integridad SRI). No hay scripts ni estilos incrustados en las plantillas, así que la política no
  necesita 'unsafe-inline'. Mitiga XSS.
- Permissions-Policy: la aplicación no usa cámara, micrófono ni ubicación.
"""
CDN = "https://cdn.jsdelivr.net"
POLITICA_CSP = "; ".join([
    "default-src 'self'",
    f"script-src 'self' {CDN}",
    f"style-src 'self' {CDN}",
    f"img-src 'self' data:",
    "font-src 'self'",
    "connect-src 'self'",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
])


class CabecerasSeguridadMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        respuesta = self.get_response(request)
        respuesta.setdefault("Content-Security-Policy", POLITICA_CSP)
        respuesta.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        return respuesta
