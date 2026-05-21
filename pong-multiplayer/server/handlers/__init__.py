"""
Handlers de mensagens do servidor.

Contém os handlers para cada tipo de mensagem WebSocket.
"""

from .auth_handler import AuthHandler, register_auth_handlers

__all__ = [
    "AuthHandler",
    "register_auth_handlers",
]
