"""
Validadores de input para o servidor.

Este módulo contém funções de validação para todos os inputs
recebidos do cliente, garantindo segurança e consistência.
"""

import re
from typing import Optional, Tuple
from dataclasses import dataclass

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from shared.constants import (
    MIN_NICKNAME_LENGTH,
    MAX_NICKNAME_LENGTH,
    MIN_PASSWORD_LENGTH,
    MAX_PASSWORD_LENGTH,
    MIN_ROOM_NAME_LENGTH,
    MAX_ROOM_NAME_LENGTH,
    MAX_MESSAGE_LENGTH,
    PADDLE_SKINS,
    BALL_SKINS,
    ROOM_CODE_LENGTH,
)


@dataclass
class ValidationResult:
    """
    Resultado de uma validação.
    
    Atributos:
        is_valid: Se a validação passou
        error_message: Mensagem de erro (se inválido)
        sanitized_value: Valor sanitizado (se válido)
    """
    is_valid: bool
    error_message: Optional[str] = None
    sanitized_value: Optional[str] = None


def validate_nickname(nickname: str) -> ValidationResult:
    """
    Valida um nickname de usuário.
    
    Regras:
    - Entre 3 e 20 caracteres
    - Apenas letras, números e underscore
    - Não pode começar com número
    
    Args:
        nickname: Nickname a validar
        
    Retorna:
        ValidationResult com resultado da validação
    """
    if not isinstance(nickname, str):
        return ValidationResult(
            is_valid=False,
            error_message="Nickname deve ser uma string"
        )
    
    # Remove espaços extras
    nickname = nickname.strip()
    
    # Verifica comprimento
    if len(nickname) < MIN_NICKNAME_LENGTH:
        return ValidationResult(
            is_valid=False,
            error_message=f"Nickname deve ter no mínimo {MIN_NICKNAME_LENGTH} caracteres"
        )
    
    if len(nickname) > MAX_NICKNAME_LENGTH:
        return ValidationResult(
            is_valid=False,
            error_message=f"Nickname deve ter no máximo {MAX_NICKNAME_LENGTH} caracteres"
        )
    
    # Verifica caracteres permitidos (letras, números, underscore)
    if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', nickname):
        return ValidationResult(
            is_valid=False,
            error_message="Nickname deve conter apenas letras, números e underscore, e começar com letra ou underscore"
        )
    
    return ValidationResult(
        is_valid=True,
        sanitized_value=nickname
    )


def validate_password(password: str) -> ValidationResult:
    """
    Valida uma senha.
    
    Regras:
    - Entre 6 e 100 caracteres
    - Não pode conter apenas espaços
    
    Args:
        password: Senha a validar
        
    Retorna:
        ValidationResult com resultado da validação
    """
    if not isinstance(password, str):
        return ValidationResult(
            is_valid=False,
            error_message="Senha deve ser uma string"
        )
    
    # Verifica comprimento
    if len(password) < MIN_PASSWORD_LENGTH:
        return ValidationResult(
            is_valid=False,
            error_message=f"Senha deve ter no mínimo {MIN_PASSWORD_LENGTH} caracteres"
        )
    
    if len(password) > MAX_PASSWORD_LENGTH:
        return ValidationResult(
            is_valid=False,
            error_message=f"Senha deve ter no máximo {MAX_PASSWORD_LENGTH} caracteres"
        )
    
    # Verifica se não é só espaços
    if password.strip() == "":
        return ValidationResult(
            is_valid=False,
            error_message="Senha não pode conter apenas espaços"
        )
    
    return ValidationResult(
        is_valid=True,
        sanitized_value=password
    )


def validate_room_name(name: str) -> ValidationResult:
    """
    Valida o nome de uma sala.
    
    Regras:
    - Entre 1 e 30 caracteres
    - Sem caracteres especiais perigosos
    
    Args:
        name: Nome da sala a validar
        
    Retorna:
        ValidationResult com resultado da validação
    """
    if not isinstance(name, str):
        return ValidationResult(
            is_valid=False,
            error_message="Nome da sala deve ser uma string"
        )
    
    # Remove espaços extras
    name = name.strip()
    
    # Verifica comprimento
    if len(name) < MIN_ROOM_NAME_LENGTH:
        return ValidationResult(
            is_valid=False,
            error_message=f"Nome da sala deve ter no mínimo {MIN_ROOM_NAME_LENGTH} caractere"
        )
    
    if len(name) > MAX_ROOM_NAME_LENGTH:
        return ValidationResult(
            is_valid=False,
            error_message=f"Nome da sala deve ter no máximo {MAX_ROOM_NAME_LENGTH} caracteres"
        )
    
    # Remove caracteres potencialmente perigosos
    # Permite letras, números, espaços, hífens e underscores
    sanitized = re.sub(r'[^\w\s\-]', '', name, flags=re.UNICODE)
    
    if not sanitized:
        return ValidationResult(
            is_valid=False,
            error_message="Nome da sala contém apenas caracteres inválidos"
        )
    
    return ValidationResult(
        is_valid=True,
        sanitized_value=sanitized
    )


def validate_chat_message(message: str) -> ValidationResult:
    """
    Valida uma mensagem de chat.
    
    Regras:
    - Entre 1 e 500 caracteres
    - Remove caracteres de controle
    
    Args:
        message: Mensagem a validar
        
    Retorna:
        ValidationResult com resultado da validação
    """
    if not isinstance(message, str):
        return ValidationResult(
            is_valid=False,
            error_message="Mensagem deve ser uma string"
        )
    
    # Remove caracteres de controle (exceto newlines)
    message = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', message)
    
    # Remove espaços extras no início e fim
    message = message.strip()
    
    # Verifica comprimento
    if len(message) < 1:
        return ValidationResult(
            is_valid=False,
            error_message="Mensagem não pode ser vazia"
        )
    
    if len(message) > MAX_MESSAGE_LENGTH:
        return ValidationResult(
            is_valid=False,
            error_message=f"Mensagem deve ter no máximo {MAX_MESSAGE_LENGTH} caracteres"
        )
    
    return ValidationResult(
        is_valid=True,
        sanitized_value=message
    )


def validate_room_code(code: str) -> ValidationResult:
    """
    Valida um código de sala privada.
    
    Regras:
    - Exatamente 6 dígitos
    
    Args:
        code: Código a validar
        
    Retorna:
        ValidationResult com resultado da validação
    """
    if not isinstance(code, str):
        return ValidationResult(
            is_valid=False,
            error_message="Código deve ser uma string"
        )
    
    code = code.strip().upper()
    
    if len(code) != ROOM_CODE_LENGTH:
        return ValidationResult(
            is_valid=False,
            error_message=f"Código deve ter exatamente {ROOM_CODE_LENGTH} caracteres"
        )
    
    # Verifica se são apenas dígitos e letras
    if not re.match(r'^[A-Z0-9]+$', code):
        return ValidationResult(
            is_valid=False,
            error_message="Código deve conter apenas letras e números"
        )
    
    return ValidationResult(
        is_valid=True,
        sanitized_value=code
    )


def validate_paddle_skin(skin: str) -> ValidationResult:
    """
    Valida uma skin de raquete.
    
    Args:
        skin: Nome da skin a validar
        
    Retorna:
        ValidationResult com resultado da validação
    """
    if not isinstance(skin, str):
        return ValidationResult(
            is_valid=False,
            error_message="Skin deve ser uma string"
        )
    
    skin = skin.strip().lower()
    
    if skin not in PADDLE_SKINS:
        return ValidationResult(
            is_valid=False,
            error_message=f"Skin inválida. Opções: {', '.join(PADDLE_SKINS)}"
        )
    
    return ValidationResult(
        is_valid=True,
        sanitized_value=skin
    )


def validate_ball_skin(skin: str) -> ValidationResult:
    """
    Valida uma skin de bola.
    
    Args:
        skin: Nome da skin a validar
        
    Retorna:
        ValidationResult com resultado da validação
    """
    if not isinstance(skin, str):
        return ValidationResult(
            is_valid=False,
            error_message="Skin deve ser uma string"
        )
    
    skin = skin.strip().lower()
    
    if skin not in BALL_SKINS:
        return ValidationResult(
            is_valid=False,
            error_message=f"Skin inválida. Opções: {', '.join(BALL_SKINS)}"
        )
    
    return ValidationResult(
        is_valid=True,
        sanitized_value=skin
    )


def validate_game_input(direction: str) -> ValidationResult:
    """
    Valida input de movimento do jogador.
    
    Args:
        direction: Direção do movimento ("up", "down", "none")
        
    Retorna:
        ValidationResult com resultado da validação
    """
    if not isinstance(direction, str):
        return ValidationResult(
            is_valid=False,
            error_message="Direção deve ser uma string"
        )
    
    direction = direction.strip().lower()
    valid_directions = ("up", "down", "none")
    
    if direction not in valid_directions:
        return ValidationResult(
            is_valid=False,
            error_message=f"Direção inválida. Opções: {', '.join(valid_directions)}"
        )
    
    return ValidationResult(
        is_valid=True,
        sanitized_value=direction
    )


def validate_tournament_format(format_type: str) -> ValidationResult:
    """
    Valida formato de torneio.
    
    Args:
        format_type: Tipo de formato
        
    Retorna:
        ValidationResult com resultado da validação
    """
    if not isinstance(format_type, str):
        return ValidationResult(
            is_valid=False,
            error_message="Formato deve ser uma string"
        )
    
    format_type = format_type.strip().lower()
    valid_formats = ("single_elimination", "best_of_3", "best_of_5", "round_robin")
    
    if format_type not in valid_formats:
        return ValidationResult(
            is_valid=False,
            error_message=f"Formato inválido. Opções: {', '.join(valid_formats)}"
        )
    
    return ValidationResult(
        is_valid=True,
        sanitized_value=format_type
    )


def extract_mentions(message: str) -> list[str]:
    """
    Extrai menções (@nickname) de uma mensagem.
    
    Args:
        message: Mensagem de chat
        
    Retorna:
        Lista de nicknames mencionados
    """
    # Encontra todos os @nickname na mensagem
    pattern = r'@([a-zA-Z_][a-zA-Z0-9_]*)'
    matches = re.findall(pattern, message)
    
    # Remove duplicatas mantendo a ordem
    seen = set()
    unique_mentions = []
    for mention in matches:
        if mention.lower() not in seen:
            seen.add(mention.lower())
            unique_mentions.append(mention)
    
    return unique_mentions


def sanitize_html(text: str) -> str:
    """
    Remove tags HTML de um texto.
    
    Args:
        text: Texto a sanitizar
        
    Retorna:
        Texto sem tags HTML
    """
    # Remove tags HTML
    clean = re.sub(r'<[^>]+>', '', text)
    # Escapa caracteres especiais
    clean = clean.replace('&', '&amp;')
    clean = clean.replace('<', '&lt;')
    clean = clean.replace('>', '&gt;')
    return clean
