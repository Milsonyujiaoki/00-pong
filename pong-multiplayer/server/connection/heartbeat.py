"""
Sistema de heartbeat para detecção de conexões mortas.

Este módulo implementa ping-pong para manter conexões ativas
e detectar clientes desconectados.
"""

import asyncio
import time
from dataclasses import dataclass, field
from typing import Dict, Optional, Callable, Awaitable, Set
import json

from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from server.utils.logger import get_logger
from server.config import get_config
from shared.messages import MessageType

logger = get_logger("heartbeat")


@dataclass
class HeartbeatInfo:
    """
    Informações de heartbeat de uma conexão.
    
    Atributos:
        connection_id: ID único da conexão
        last_ping_sent: Timestamp do último ping enviado
        last_pong_received: Timestamp do último pong recebido
        missed_pongs: Número de pongs perdidos
        is_alive: Se a conexão está viva
    """
    connection_id: str
    last_ping_sent: float = 0.0
    last_pong_received: float = field(default_factory=time.time)
    missed_pongs: int = 0
    is_alive: bool = True


class HeartbeatManager:
    """
    Gerenciador de heartbeat para todas as conexões.
    
    Envia pings periódicos e detecta conexões mortas.
    """
    
    def __init__(self):
        """Inicializa o gerenciador de heartbeat."""
        config = get_config()
        self._interval = config.heartbeat.interval
        self._timeout = config.heartbeat.timeout
        
        # Informações de heartbeat por conexão
        self._connections: Dict[str, HeartbeatInfo] = {}
        
        # Callbacks
        self._send_callback: Optional[Callable[[str, dict], Awaitable[None]]] = None
        self._disconnect_callback: Optional[Callable[[str], Awaitable[None]]] = None
        
        # Tarefa de heartbeat
        self._heartbeat_task: Optional[asyncio.Task] = None
        
        # Lock para operações thread-safe
        self._lock = asyncio.Lock()
        
        # Conexões marcadas para desconexão
        self._pending_disconnects: Set[str] = set()
    
    def set_callbacks(
        self,
        send_callback: Callable[[str, dict], Awaitable[None]],
        disconnect_callback: Callable[[str], Awaitable[None]],
    ) -> None:
        """
        Define callbacks para envio de mensagens e desconexão.
        
        Args:
            send_callback: Função para enviar mensagem (connection_id, message)
            disconnect_callback: Função para desconectar (connection_id)
        """
        self._send_callback = send_callback
        self._disconnect_callback = disconnect_callback
    
    async def start(self) -> None:
        """Inicia o loop de heartbeat."""
        if self._heartbeat_task is not None:
            return
        
        self._heartbeat_task = asyncio.create_task(self._heartbeat_loop())
        logger.info(
            f"Heartbeat manager iniciado (intervalo={self._interval}s, "
            f"timeout={self._timeout}s)"
        )
    
    async def stop(self) -> None:
        """Para o loop de heartbeat."""
        if self._heartbeat_task:
            self._heartbeat_task.cancel()
            try:
                await self._heartbeat_task
            except asyncio.CancelledError:
                pass
            self._heartbeat_task = None
        logger.info("Heartbeat manager parado")
    
    async def _heartbeat_loop(self) -> None:
        """Loop principal de heartbeat."""
        while True:
            try:
                await asyncio.sleep(self._interval)
                await self._send_pings()
                await self._check_timeouts()
                await self._process_disconnects()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Erro no loop de heartbeat: {e}")
    
    async def _send_pings(self) -> None:
        """Envia ping para todas as conexões ativas."""
        async with self._lock:
            connections = list(self._connections.values())
        
        if not self._send_callback:
            return
        
        now = time.time()
        ping_message = {
            "type": MessageType.PING.value,
            "payload": {"timestamp": now},
        }
        
        for info in connections:
            if info.is_alive and info.connection_id not in self._pending_disconnects:
                try:
                    await self._send_callback(info.connection_id, ping_message)
                    async with self._lock:
                        if info.connection_id in self._connections:
                            self._connections[info.connection_id].last_ping_sent = now
                except Exception as e:
                    logger.warning(f"Erro ao enviar ping para {info.connection_id}: {e}")
    
    async def _check_timeouts(self) -> None:
        """Verifica conexões que excederam o timeout."""
        async with self._lock:
            now = time.time()
            
            for connection_id, info in list(self._connections.items()):
                if connection_id in self._pending_disconnects:
                    continue
                
                time_since_pong = now - info.last_pong_received
                
                if time_since_pong > self._timeout:
                    logger.warning(
                        f"Conexão {connection_id} timeout "
                        f"(sem resposta há {time_since_pong:.1f}s)"
                    )
                    info.is_alive = False
                    self._pending_disconnects.add(connection_id)
    
    async def _process_disconnects(self) -> None:
        """Processa desconexões pendentes."""
        if not self._disconnect_callback:
            return
        
        async with self._lock:
            to_disconnect = list(self._pending_disconnects)
            self._pending_disconnects.clear()
        
        for connection_id in to_disconnect:
            try:
                await self._disconnect_callback(connection_id)
            except Exception as e:
                logger.error(f"Erro ao desconectar {connection_id}: {e}")
            
            async with self._lock:
                self._connections.pop(connection_id, None)
    
    # =========================================================================
    # API PÚBLICA
    # =========================================================================
    
    async def register(self, connection_id: str) -> None:
        """
        Registra uma nova conexão para heartbeat.
        
        Args:
            connection_id: ID único da conexão
        """
        async with self._lock:
            self._connections[connection_id] = HeartbeatInfo(
                connection_id=connection_id,
                last_pong_received=time.time(),
            )
        logger.debug(f"Conexão {connection_id} registrada para heartbeat")
    
    async def unregister(self, connection_id: str) -> None:
        """
        Remove uma conexão do heartbeat.
        
        Args:
            connection_id: ID único da conexão
        """
        async with self._lock:
            self._connections.pop(connection_id, None)
            self._pending_disconnects.discard(connection_id)
        logger.debug(f"Conexão {connection_id} removida do heartbeat")
    
    async def handle_pong(self, connection_id: str) -> None:
        """
        Processa recebimento de pong.
        
        Args:
            connection_id: ID da conexão que enviou pong
        """
        async with self._lock:
            if connection_id in self._connections:
                info = self._connections[connection_id]
                info.last_pong_received = time.time()
                info.missed_pongs = 0
                info.is_alive = True
    
    async def is_alive(self, connection_id: str) -> bool:
        """
        Verifica se uma conexão está viva.
        
        Args:
            connection_id: ID da conexão
            
        Retorna:
            True se viva, False se morta ou não existe
        """
        async with self._lock:
            if connection_id not in self._connections:
                return False
            return self._connections[connection_id].is_alive
    
    async def get_latency(self, connection_id: str) -> Optional[float]:
        """
        Retorna a latência estimada de uma conexão.
        
        Args:
            connection_id: ID da conexão
            
        Retorna:
            Latência em segundos ou None se não disponível
        """
        async with self._lock:
            if connection_id not in self._connections:
                return None
            
            info = self._connections[connection_id]
            if info.last_ping_sent > 0 and info.last_pong_received > info.last_ping_sent:
                return info.last_pong_received - info.last_ping_sent
            
            return None
    
    async def get_stats(self) -> dict:
        """
        Retorna estatísticas do heartbeat.
        
        Retorna:
            Dicionário com estatísticas
        """
        async with self._lock:
            total = len(self._connections)
            alive = sum(1 for c in self._connections.values() if c.is_alive)
            pending = len(self._pending_disconnects)
            
            return {
                "total_connections": total,
                "alive_connections": alive,
                "dead_connections": total - alive,
                "pending_disconnects": pending,
            }


# =============================================================================
# INSTÂNCIA GLOBAL
# =============================================================================

_heartbeat_manager: Optional[HeartbeatManager] = None


async def get_heartbeat_manager() -> HeartbeatManager:
    """
    Retorna a instância global do heartbeat manager.
    
    Retorna:
        Instância do HeartbeatManager
    """
    global _heartbeat_manager
    if _heartbeat_manager is None:
        _heartbeat_manager = HeartbeatManager()
    return _heartbeat_manager
