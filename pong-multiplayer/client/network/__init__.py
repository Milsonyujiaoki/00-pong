"""
Módulo de rede do cliente.

Gerencia conexões WebSocket, envio e recebimento de mensagens.
"""

from client.network.client import (
    NetworkClient,
    ConnectionConfig,
    ConnectionState,
    MessageBuilder
)

__all__ = [
    "NetworkClient",
    "ConnectionConfig",
    "ConnectionState",
    "MessageBuilder"
]
