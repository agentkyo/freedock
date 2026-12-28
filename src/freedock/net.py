"""Cross-distro HTTPS SSL helper.

PyInstaller Linux AppImages built on Ubuntu ship an OpenSSL whose compiled-in CA path
(/usr/lib/ssl/cert.pem) does not exist on Arch/Omarchy, Fedora, or openSUSE. Resolving
the CA bundle from certifi (bundled with the AppImage) or standard distro paths makes
HTTPS work reliably everywhere.
"""
from __future__ import annotations

import os
import ssl
from functools import lru_cache
from pathlib import Path

_SYSTEM_CA_CANDIDATES: tuple[str, ...] = (
    "/etc/ssl/certs/ca-certificates.crt",          # Debian, Ubuntu, Arch, Omarchy, Alpine
    "/etc/ca-certificates/extracted/tls-ca-bundle.pem",  # Arch / p11-kit
    "/etc/pki/tls/certs/ca-bundle.crt",            # Fedora, RHEL, CentOS, Rocky
    "/etc/ssl/ca-bundle.pem",                      # openSUSE, SLES
    "/etc/ssl/cert.pem",                           # macOS, BSD, Alpine
)


def find_ca_bundle() -> str | None:
    """Locate a valid PEM CA certificate bundle."""
    env_file = (os.environ.get("SSL_CERT_FILE") or "").strip()
    if env_file and Path(env_file).is_file():
        return env_file
    try:
        import certifi
        ca = certifi.where()
        if ca and Path(ca).is_file():
            return ca
    except ImportError:
        pass
    for candidate in _SYSTEM_CA_CANDIDATES:
        if Path(candidate).is_file():
            return candidate
    return None


@lru_cache(maxsize=1)
def ssl_context() -> ssl.SSLContext:
    """Return a verified SSLContext that works across all Linux distros, AppImages, and Windows."""
    cafile = find_ca_bundle()
    if cafile:
        return ssl.create_default_context(cafile=cafile)
    return ssl.create_default_context()
