"""One verified TLS configuration for all OpenRouter operations."""

import ssl

import httpx


def openrouter_client():
    # Python loads the Windows trust stores here. Keep hostname and chain checks on.
    return httpx.AsyncClient(
        verify=ssl.create_default_context(),
        trust_env=False,
        timeout=httpx.Timeout(75, connect=12, pool=12),
        limits=httpx.Limits(keepalive_expiry=40),
    )


def connection_error(exc):
    # Expose only fixed messages, never exception details or request headers.
    if isinstance(exc, httpx.ConnectError) and (
        "CERTIFICATE_VERIFY_FAILED" in str(exc)
        or isinstance(exc.__cause__, ssl.SSLCertVerificationError)
    ):
        return "OpenRouter sertifikası doğrulanamadı. Windows tarihini ve ağ bağlantısını kontrol edin."
    if isinstance(exc, (httpx.TimeoutException, TimeoutError)):
        return "OpenRouter bağlantısı zaman aşımına uğradı."
    return "OpenRouter bağlantısı kurulamadı. İnternet bağlantınızı kontrol edin."
