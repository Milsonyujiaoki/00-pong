"""
Módulo compartilhado entre servidor e cliente.

Contém constantes, tipos de mensagens e configurações do jogo
que precisam ser consistentes em ambos os lados.
"""

from .constants import *
from .messages import Message, MessageType, ErrorCode
from .game_config import (
    GameConfig,
    PaddleConfig,
    BallConfig,
    FieldConfig,
    GameRules,
    Colors,
    DEFAULT_GAME_CONFIG,
    DEFAULT_COLORS,
)

__all__ = [
    # Mensagens
    "Message",
    "MessageType",
    "ErrorCode",
    
    # Configurações
    "GameConfig",
    "PaddleConfig",
    "BallConfig",
    "FieldConfig",
    "GameRules",
    "Colors",
    "DEFAULT_GAME_CONFIG",
    "DEFAULT_COLORS",
]
