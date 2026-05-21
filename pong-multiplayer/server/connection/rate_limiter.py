"""
Sistema de rate limiting para proteção contra flood.

Este módulo implementa rate limiting por IP, conexão e ação
para proteger o servidor contra abuso.
"""

import asyncio
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple
import time

from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from server.utils.logger import get_logger
from server.config import get_config

logger = get_logger("rate_limiter")


@dataclass
class RateLimitBucket:
    """
    Bucket de rate limiting usando algoritmo de token bucket.
    
    Atributos:
        tokens: Tokens disponíveis
        max_tokens: Máximo de tokens
        refill_rate: Taxa de reposição (tokens por segundo)
        last_update: Último update do bucket
    """
    tokens: float
    max_tokens: int
    refill_rate: float
    last_update: float = field(default_factory=time.time)
    
    def consume(self, tokens: int = 1) -> bool:
        """
        Tenta consumir tokens do bucket.
        
        Args:
            tokens: Número de tokens a consumir
            
        Retorna:
            True se conseguiu consumir, False se rate limited
        """
        now = time.time()
        
        # Recarrega tokens baseado no tempo passado
        elapsed = now - self.last_update
        self.tokens = min(
            self.max_tokens,
            self.tokens + (elapsed * self.refill_rate)
        )
        self.last_update = now
        
        # Verifica se tem tokens suficientes
        if self.tokens >= tokens:
            self.tokens -= tokens
            return True
        
        return False
    
    def time_until_available(self, tokens: int = 1) -> float:
        """
        Calcula tempo até ter tokens disponíveis.
        
        Args:
            tokens: Número de tokens necessários
            
        Retorna:
            Segundos até ter tokens disponíveis
        """
        if self.tokens >= tokens:
            return 0.0
        
        needed = tokens - self.tokens
        return needed / self.refill_rate


class RateLimiter:
    """
    Gerenciador de rate limiting.
    
    Implementa diferentes limites para:
    - Mensagens de chat
    - Tentativas de login
    - Criação de salas
    - Conexões por IP
    """
    
    def __init__(self):
        """Inicializa o rate limiter com configurações do servidor."""
        config = get_config()
        self._config = config.rate_limit
        
        # Buckets por tipo de ação
        self._chat_buckets: Dict[str, RateLimitBucket] = {}
        self._login_buckets: Dict[str, RateLimitBucket] = {}
        self._room_create_buckets: Dict[str, RateLimitBucket] = {}
        
        # Contadores de conexão por IP
        self._connections_per_ip: Dict[str, int] = defaultdict(int)
        
        # Lock para operações thread-safe
        self._lock = asyncio.Lock()
        
        # Tarefa de limpeza
        self._cleanup_task: Optional[asyncio.Task] = None
    
    async def start(self) -> None:
        """Inicia o rate limiter e a tarefa de limpeza."""
        self._cleanup_task = asyncio.create_task(self._cleanup_loop())
        logger.info("Rate limiter iniciado")
    
    async def stop(self) -> None:
        """Para o rate limiter."""
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
        logger.info("Rate limiter parado")
    
    async def _cleanup_loop(self) -> None:
        """Loop de limpeza de buckets antigos."""
        while True:
            await asyncio.sleep(60)  # Limpa a cada minuto
            await self._cleanup_old_buckets()
    
    async def _cleanup_old_buckets(self) -> None:
        """Remove buckets que não foram usados recentemente."""
        async with self._lock:
            now = time.time()
            threshold = now - 300  # 5 minutos
            
            # Limpa buckets de chat
            old_chat = [
                key for key, bucket in self._chat_buckets.items()
                if bucket.last_update < threshold
            ]
            for key in old_chat:
                del self._chat_buckets[key]
            
            # Limpa buckets de login
            old_login = [
                key for key, bucket in self._login_buckets.items()
                if bucket.last_update < threshold
            ]
            for key in old_login:
                del self._login_buckets[key]
            
            # Limpa buckets de criação de sala
            old_room = [
                key for key, bucket in self._room_create_buckets.items()
                if bucket.last_update < threshold
            ]
            for key in old_room:
                del self._room_create_buckets[key]
            
            if old_chat or old_login or old_room:
                logger.debug(
                    f"Limpeza de buckets: chat={len(old_chat)}, "
                    f"login={len(old_login)}, room={len(old_room)}"
                )
    
    # =========================================================================
    # RATE LIMITING DE CHAT
    # =========================================================================
    
    async def check_chat_rate(self, user_id: int) -> Tuple[bool, Optional[float]]:
        """
        Verifica se o usuário pode enviar mensagem de chat.
        
        Args:
            user_id: ID do usuário
            
        Retorna:
            Tupla (permitido, tempo_espera)
        """
        async with self._lock:
            key = f"chat_{user_id}"
            
            if key not in self._chat_buckets:
                # Cria novo bucket
                self._chat_buckets[key] = RateLimitBucket(
                    tokens=self._config.messages_per_window,
                    max_tokens=self._config.messages_per_window,
                    refill_rate=self._config.messages_per_window / self._config.window_seconds,
                )
            
            bucket = self._chat_buckets[key]
            
            if bucket.consume(1):
                return (True, None)
            
            wait_time = bucket.time_until_available(1)
            logger.warning(f"Rate limit de chat atingido para user_id={user_id}")
            return (False, wait_time)
    
    # =========================================================================
    # RATE LIMITING DE LOGIN
    # =========================================================================
    
    async def check_login_rate(self, ip: str) -> Tuple[bool, Optional[float]]:
        """
        Verifica se o IP pode tentar login.
        
        Args:
            ip: Endereço IP
            
        Retorna:
            Tupla (permitido, tempo_espera)
        """
        async with self._lock:
            key = f"login_{ip}"
            
            if key not in self._login_buckets:
                self._login_buckets[key] = RateLimitBucket(
                    tokens=self._config.max_login_attempts,
                    max_tokens=self._config.max_login_attempts,
                    refill_rate=self._config.max_login_attempts / self._config.login_window_seconds,
                )
            
            bucket = self._login_buckets[key]
            
            if bucket.consume(1):
                return (True, None)
            
            wait_time = bucket.time_until_available(1)
            logger.warning(f"Rate limit de login atingido para IP={ip}")
            return (False, wait_time)
    
    # =========================================================================
    # RATE LIMITING DE CRIAÇÃO DE SALA
    # =========================================================================
    
    async def check_room_create_rate(self, user_id: int) -> Tuple[bool, Optional[float]]:
        """
        Verifica se o usuário pode criar uma sala.
        
        Args:
            user_id: ID do usuário
            
        Retorna:
            Tupla (permitido, tempo_espera)
        """
        async with self._lock:
            key = f"room_{user_id}"
            
            if key not in self._room_create_buckets:
                # 1 sala a cada N segundos
                self._room_create_buckets[key] = RateLimitBucket(
                    tokens=1,
                    max_tokens=1,
                    refill_rate=1.0 / self._config.room_create_cooldown,
                )
            
            bucket = self._room_create_buckets[key]
            
            if bucket.consume(1):
                return (True, None)
            
            wait_time = bucket.time_until_available(1)
            logger.warning(f"Rate limit de criação de sala atingido para user_id={user_id}")
            return (False, wait_time)
    
    # =========================================================================
    # LIMITE DE CONEXÕES POR IP
    # =========================================================================
    
    async def add_connection(self, ip: str) -> bool:
        """
        Registra nova conexão de um IP.
        
        Args:
            ip: Endereço IP
            
        Retorna:
            True se permitido, False se excedeu limite
        """
        async with self._lock:
            current = self._connections_per_ip[ip]
            
            if current >= self._config.max_connections_per_ip:
                logger.warning(f"Limite de conexões excedido para IP={ip}")
                return False
            
            self._connections_per_ip[ip] = current + 1
            return True
    
    async def remove_connection(self, ip: str) -> None:
        """
        Remove registro de conexão de um IP.
        
        Args:
            ip: Endereço IP
        """
        async with self._lock:
            if ip in self._connections_per_ip:
                self._connections_per_ip[ip] -= 1
                if self._connections_per_ip[ip] <= 0:
                    del self._connections_per_ip[ip]
    
    async def get_connection_count(self, ip: str) -> int:
        """
        Retorna número de conexões de um IP.
        
        Args:
            ip: Endereço IP
            
        Retorna:
            Número de conexões ativas
        """
        async with self._lock:
            return self._connections_per_ip.get(ip, 0)


# =============================================================================
# INSTÂNCIA GLOBAL
# =============================================================================

_rate_limiter: Optional[RateLimiter] = None


async def get_rate_limiter() -> RateLimiter:
    """
    Retorna a instância global do rate limiter.
    
    Retorna:
        Instância do RateLimiter
    """
    global _rate_limiter
    if _rate_limiter is None:
        _rate_limiter = RateLimiter()
    return _rate_limiter
