"""
Utilitários do servidor.

Contém logger, validators e outras ferramentas auxiliares.
"""

from .logger import (
    setup_logger,
    get_logger,
    init_logging,
    get_main_logger,
    log_call,
    log_exception,
)

from .validators import (
    ValidationResult,
    validate_nickname,
    validate_password,
    validate_room_name,
    validate_chat_message,
    validate_room_code,
    validate_paddle_skin,
    validate_ball_skin,
    validate_game_input,
    validate_tournament_format,
    extract_mentions,
    sanitize_html,
)

__all__ = [
    # Logger
    "setup_logger",
    "get_logger",
    "init_logging",
    "get_main_logger",
    "log_call",
    "log_exception",
    
    # Validators
    "ValidationResult",
    "validate_nickname",
    "validate_password",
    "validate_room_name",
    "validate_chat_message",
    "validate_room_code",
    "validate_paddle_skin",
    "validate_ball_skin",
    "validate_game_input",
    "validate_tournament_format",
    "extract_mentions",
    "sanitize_html",
]
