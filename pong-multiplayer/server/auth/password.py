"""
Gerenciamento seguro de senhas com bcrypt.

Este módulo fornece funções para hash e verificação de senhas
usando o algoritmo bcrypt.
"""

import bcrypt
from typing import Tuple

from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from server.utils.logger import get_logger

logger = get_logger("password")

# Custo do bcrypt (2^12 = 4096 iterações)
# Quanto maior, mais seguro mas mais lento
BCRYPT_COST = 12


def hash_password(password: str) -> str:
    """
    Gera hash bcrypt de uma senha.
    
    Args:
        password: Senha em texto plano
        
    Retorna:
        Hash bcrypt da senha (string)
    
    Exemplo:
        >>> hash_password("minha_senha_123")
        '$2b$12$...'
    """
    # Converte para bytes
    password_bytes = password.encode("utf-8")
    
    # Gera salt e hash
    salt = bcrypt.gensalt(rounds=BCRYPT_COST)
    hashed = bcrypt.hashpw(password_bytes, salt)
    
    # Retorna como string
    return hashed.decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    """
    Verifica se uma senha corresponde a um hash.
    
    Args:
        password: Senha em texto plano a verificar
        hashed: Hash bcrypt armazenado
        
    Retorna:
        True se a senha está correta, False caso contrário
    
    Exemplo:
        >>> hashed = hash_password("minha_senha_123")
        >>> verify_password("minha_senha_123", hashed)
        True
        >>> verify_password("senha_errada", hashed)
        False
    """
    try:
        # Converte para bytes
        password_bytes = password.encode("utf-8")
        hashed_bytes = hashed.encode("utf-8")
        
        # Verifica
        return bcrypt.checkpw(password_bytes, hashed_bytes)
    
    except Exception as e:
        # Em caso de erro (hash inválido, etc), retorna False
        logger.warning(f"Erro ao verificar senha: {e}")
        return False


def needs_rehash(hashed: str, target_cost: int = BCRYPT_COST) -> bool:
    """
    Verifica se um hash precisa ser recalculado.
    
    Útil quando o custo do bcrypt foi aumentado e queremos
    atualizar hashes antigos gradualmente.
    
    Args:
        hashed: Hash bcrypt existente
        target_cost: Custo desejado
        
    Retorna:
        True se o hash usa um custo menor que o target
    """
    try:
        # Extrai o custo do hash (formato: $2b$XX$...)
        parts = hashed.split("$")
        if len(parts) >= 3:
            current_cost = int(parts[2])
            return current_cost < target_cost
        return True
    except Exception:
        return True


def get_password_strength(password: str) -> Tuple[int, list[str]]:
    """
    Avalia a força de uma senha.
    
    Retorna uma pontuação de 0 a 100 e lista de sugestões.
    Esta função é apenas informativa, não bloqueia senhas fracas
    (a validação de comprimento mínimo é feita no validator).
    
    Args:
        password: Senha a avaliar
        
    Retorna:
        Tupla (pontuação, lista_de_sugestões)
    """
    score = 0
    suggestions = []
    
    # Comprimento
    length = len(password)
    if length >= 8:
        score += 25
    elif length >= 6:
        score += 15
    else:
        suggestions.append("Use pelo menos 8 caracteres")
    
    if length >= 12:
        score += 10
    
    # Tipos de caracteres
    has_lower = any(c.islower() for c in password)
    has_upper = any(c.isupper() for c in password)
    has_digit = any(c.isdigit() for c in password)
    has_special = any(not c.isalnum() for c in password)
    
    if has_lower:
        score += 15
    else:
        suggestions.append("Adicione letras minúsculas")
    
    if has_upper:
        score += 15
    else:
        suggestions.append("Adicione letras maiúsculas")
    
    if has_digit:
        score += 15
    else:
        suggestions.append("Adicione números")
    
    if has_special:
        score += 20
    else:
        suggestions.append("Adicione caracteres especiais (!@#$%...)")
    
    # Bônus por não ter padrões comuns
    common_patterns = ["123", "abc", "qwerty", "password", "senha"]
    if not any(p in password.lower() for p in common_patterns):
        score += 10
    else:
        suggestions.append("Evite padrões comuns como '123' ou 'abc'")
    
    # Limita a 100
    score = min(100, score)
    
    return score, suggestions


def generate_random_password(length: int = 16) -> str:
    """
    Gera uma senha aleatória segura.
    
    Args:
        length: Comprimento da senha (mínimo 8)
        
    Retorna:
        Senha aleatória
    """
    import secrets
    import string
    
    length = max(8, length)
    
    # Garante pelo menos um de cada tipo
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
    
    # Gera senha
    while True:
        password = "".join(secrets.choice(alphabet) for _ in range(length))
        
        # Verifica que tem todos os tipos
        if (any(c.islower() for c in password) and
            any(c.isupper() for c in password) and
            any(c.isdigit() for c in password) and
            any(not c.isalnum() for c in password)):
            return password
