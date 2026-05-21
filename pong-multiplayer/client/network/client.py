"""
Cliente de rede WebSocket.

Gerencia a conexão com o servidor, envio e recebimento de mensagens.
Suporta reconexão automática e session resume.
"""

import asyncio
import json
import websockets
import threading
import queue
from typing import Optional, Callable, Dict, Any, List
from dataclasses import dataclass, field
from enum import Enum, auto
import time
import logging

# Configura logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ConnectionState(Enum):
    """Estados possíveis da conexão."""
    DISCONNECTED = auto()
    CONNECTING = auto()
    CONNECTED = auto()
    RECONNECTING = auto()
    ERROR = auto()


@dataclass
class ConnectionConfig:
    """
    Configuração de conexão.
    
    Attributes:
        server_url: URL do servidor WebSocket
        reconnect_attempts: Número de tentativas de reconexão
        reconnect_delay: Delay entre tentativas (segundos)
        heartbeat_interval: Intervalo de heartbeat (segundos)
        connection_timeout: Timeout de conexão (segundos)
    """
    server_url: str = "ws://localhost:8765"
    reconnect_attempts: int = 5
    reconnect_delay: float = 2.0
    heartbeat_interval: float = 15.0
    connection_timeout: float = 10.0


class NetworkClient:
    """
    Cliente de rede assíncrono com suporte a reconexão.
    
    Exemplo:
        client = NetworkClient(config)
        client.on_message = handle_message
        client.connect()
    """
    
    def __init__(self, config: Optional[ConnectionConfig] = None):
        """
        Inicializa o cliente de rede.
        
        Args:
            config: Configuração de conexão
        """
        self.config = config or ConnectionConfig()
        
        # Estado
        self.state = ConnectionState.DISCONNECTED
        self.websocket: Optional[websockets.WebSocketClientProtocol] = None
        self.session_token: Optional[str] = None
        self.user_id: Optional[int] = None
        self.nickname: Optional[str] = None
        
        # Filas de mensagens
        self.outgoing_queue: queue.Queue = queue.Queue()
        self.incoming_queue: queue.Queue = queue.Queue()
        
        # Callbacks
        self.on_connect: Optional[Callable[[], None]] = None
        self.on_disconnect: Optional[Callable[[str], None]] = None
        self.on_message: Optional[Callable[[Dict[str, Any]], None]] = None
        self.on_error: Optional[Callable[[str], None]] = None
        self.on_state_change: Optional[Callable[[ConnectionState], None]] = None
        
        # Handlers por tipo de mensagem
        self._message_handlers: Dict[str, List[Callable[[Dict[str, Any]], None]]] = {}
        
        # Thread de rede
        self._network_thread: Optional[threading.Thread] = None
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._running = False
        
        # Reconexão
        self._reconnect_count = 0
        self._last_heartbeat = 0
        
        # Estatísticas
        self.stats = {
            "messages_sent": 0,
            "messages_received": 0,
            "reconnections": 0,
            "last_ping": 0
        }
    
    def _set_state(self, state: ConnectionState) -> None:
        """
        Define o estado da conexão.
        
        Args:
            state: Novo estado
        """
        old_state = self.state
        self.state = state
        
        if self.on_state_change and old_state != state:
            self.on_state_change(state)
        
        logger.info(f"Estado da conexão: {old_state.name} -> {state.name}")
    
    def connect(self) -> None:
        """Inicia a conexão com o servidor."""
        if self._running:
            logger.warning("Cliente já está conectado ou conectando")
            return
        
        self._running = True
        self._reconnect_count = 0
        
        # Inicia thread de rede
        self._network_thread = threading.Thread(target=self._run_network_loop, daemon=True)
        self._network_thread.start()
    
    def disconnect(self) -> None:
        """Desconecta do servidor."""
        self._running = False
        
        if self._loop:
            self._loop.call_soon_threadsafe(self._loop.stop)
        
        if self._network_thread:
            self._network_thread.join(timeout=2.0)
        
        self._set_state(ConnectionState.DISCONNECTED)
    
    def _run_network_loop(self) -> None:
        """Executa o loop de rede em uma thread separada."""
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        
        try:
            self._loop.run_until_complete(self._connection_loop())
        except Exception as e:
            logger.error(f"Erro no loop de rede: {e}")
        finally:
            self._loop.close()
    
    async def _connection_loop(self) -> None:
        """Loop principal de conexão com reconexão automática."""
        while self._running:
            try:
                self._set_state(ConnectionState.CONNECTING)
                
                async with websockets.connect(
                    self.config.server_url,
                    ping_interval=self.config.heartbeat_interval,
                    ping_timeout=self.config.connection_timeout
                ) as websocket:
                    self.websocket = websocket
                    self._set_state(ConnectionState.CONNECTED)
                    self._reconnect_count = 0
                    
                    if self.on_connect:
                        self.on_connect()
                    
                    # Tenta resumir sessão
                    if self.session_token:
                        await self._resume_session()
                    
                    # Loop de comunicação
                    await self._communication_loop()
                
            except websockets.exceptions.ConnectionClosed as e:
                logger.warning(f"Conexão fechada: {e}")
                self._handle_disconnection(str(e))
            
            except Exception as e:
                logger.error(f"Erro de conexão: {e}")
                self._set_state(ConnectionState.ERROR)
                
                if self.on_error:
                    self.on_error(str(e))
            
            # Tenta reconectar
            if self._running and self._should_reconnect():
                self._set_state(ConnectionState.RECONNECTING)
                self._reconnect_count += 1
                self.stats["reconnections"] += 1
                
                delay = self.config.reconnect_delay * (2 ** min(self._reconnect_count - 1, 4))
                logger.info(f"Tentativa de reconexão {self._reconnect_count} em {delay:.1f}s")
                await asyncio.sleep(delay)
            else:
                break
        
        self._set_state(ConnectionState.DISCONNECTED)
    
    def _should_reconnect(self) -> bool:
        """
        Verifica se deve tentar reconectar.
        
        Returns:
            True se deve tentar reconectar
        """
        return self._reconnect_count < self.config.reconnect_attempts
    
    def _handle_disconnection(self, reason: str) -> None:
        """
        Trata a desconexão.
        
        Args:
            reason: Motivo da desconexão
        """
        if self.on_disconnect:
            self.on_disconnect(reason)
    
    async def _resume_session(self) -> None:
        """Tenta resumir uma sessão anterior."""
        await self._send_message_async({
            "type": "session_resume",
            "session_token": self.session_token
        })
    
    async def _communication_loop(self) -> None:
        """Loop de envio e recebimento de mensagens."""
        receive_task = asyncio.create_task(self._receive_loop())
        send_task = asyncio.create_task(self._send_loop())
        
        try:
            await asyncio.gather(receive_task, send_task)
        except Exception as e:
            logger.error(f"Erro no loop de comunicação: {e}")
            receive_task.cancel()
            send_task.cancel()
    
    async def _receive_loop(self) -> None:
        """Loop de recebimento de mensagens."""
        while self._running and self.websocket:
            try:
                message = await self.websocket.recv()
                data = json.loads(message)
                
                self.stats["messages_received"] += 1
                
                # Processa mensagem
                self._process_message(data)
                
                # Adiciona à fila para processamento no thread principal
                self.incoming_queue.put(data)
                
            except websockets.exceptions.ConnectionClosed:
                break
            except json.JSONDecodeError as e:
                logger.warning(f"Mensagem inválida recebida: {e}")
            except Exception as e:
                logger.error(f"Erro ao receber mensagem: {e}")
    
    async def _send_loop(self) -> None:
        """Loop de envio de mensagens da fila."""
        while self._running and self.websocket:
            try:
                # Tenta pegar mensagem da fila com timeout
                try:
                    message = self.outgoing_queue.get(timeout=0.1)
                except queue.Empty:
                    await asyncio.sleep(0.01)
                    continue
                
                await self._send_message_async(message)
                
            except websockets.exceptions.ConnectionClosed:
                break
            except Exception as e:
                logger.error(f"Erro ao enviar mensagem: {e}")
    
    async def _send_message_async(self, message: Dict[str, Any]) -> None:
        """
        Envia uma mensagem de forma assíncrona.
        
        Args:
            message: Mensagem a enviar
        """
        if self.websocket:
            await self.websocket.send(json.dumps(message))
            self.stats["messages_sent"] += 1
    
    def _process_message(self, data: Dict[str, Any]) -> None:
        """
        Processa uma mensagem recebida.
        
        Args:
            data: Dados da mensagem
        """
        message_type = data.get("type", "")
        
        # Atualiza tokens de sessão
        if message_type == "auth_success":
            self.session_token = data.get("session_token")
            self.user_id = data.get("user_id")
            self.nickname = data.get("nickname")
        
        # Chama handlers específicos
        if message_type in self._message_handlers:
            for handler in self._message_handlers[message_type]:
                try:
                    handler(data)
                except Exception as e:
                    logger.error(f"Erro em handler de {message_type}: {e}")
    
    def send(self, message: Dict[str, Any]) -> None:
        """
        Envia uma mensagem para o servidor.
        
        Args:
            message: Mensagem a enviar
        """
        if self.state != ConnectionState.CONNECTED:
            logger.warning("Tentativa de enviar mensagem sem conexão")
            return
        
        self.outgoing_queue.put(message)
    
    def send_auth(self, nickname: str, password: str) -> None:
        """
        Envia solicitação de autenticação.
        
        Args:
            nickname: Nome do usuário
            password: Senha
        """
        self.send({
            "type": "auth_login",
            "nickname": nickname,
            "password": password
        })
    
    def send_register(self, nickname: str, password: str) -> None:
        """
        Envia solicitação de registro.
        
        Args:
            nickname: Nome do usuário
            password: Senha
        """
        self.send({
            "type": "auth_register",
            "nickname": nickname,
            "password": password
        })
    
    def register_handler(
        self,
        message_type: str,
        handler: Callable[[Dict[str, Any]], None]
    ) -> None:
        """
        Registra um handler para um tipo de mensagem.
        
        Args:
            message_type: Tipo da mensagem
            handler: Função handler
        """
        if message_type not in self._message_handlers:
            self._message_handlers[message_type] = []
        self._message_handlers[message_type].append(handler)
    
    def unregister_handler(
        self,
        message_type: str,
        handler: Callable[[Dict[str, Any]], None]
    ) -> None:
        """
        Remove um handler de um tipo de mensagem.
        
        Args:
            message_type: Tipo da mensagem
            handler: Função handler a remover
        """
        if message_type in self._message_handlers:
            try:
                self._message_handlers[message_type].remove(handler)
            except ValueError:
                pass
    
    def process_incoming(self) -> Optional[Dict[str, Any]]:
        """
        Processa mensagens da fila de entrada.
        
        Returns:
            Próxima mensagem ou None se a fila estiver vazia
        """
        try:
            message = self.incoming_queue.get_nowait()
            
            if self.on_message:
                self.on_message(message)
            
            return message
        except queue.Empty:
            return None
    
    def process_all_incoming(self) -> List[Dict[str, Any]]:
        """
        Processa todas as mensagens pendentes.
        
        Returns:
            Lista de mensagens processadas
        """
        messages = []
        while True:
            message = self.process_incoming()
            if message is None:
                break
            messages.append(message)
        return messages
    
    def is_connected(self) -> bool:
        """
        Verifica se está conectado.
        
        Returns:
            True se conectado
        """
        return self.state == ConnectionState.CONNECTED
    
    def is_authenticated(self) -> bool:
        """
        Verifica se está autenticado.
        
        Returns:
            True se autenticado
        """
        return self.session_token is not None
    
    def get_latency(self) -> float:
        """
        Retorna a latência estimada.
        
        Returns:
            Latência em milissegundos
        """
        return self.stats["last_ping"]


class MessageBuilder:
    """
    Helper para construir mensagens de rede.
    
    Exemplo:
        msg = MessageBuilder.room_create("Minha Sala", is_private=True)
        client.send(msg)
    """
    
    @staticmethod
    def room_create(
        name: str,
        is_private: bool = False,
        password: Optional[str] = None,
        max_spectators: int = 8
    ) -> Dict[str, Any]:
        """
        Cria mensagem para criar sala.
        
        Args:
            name: Nome da sala
            is_private: Se é privada
            password: Senha (opcional)
            max_spectators: Máximo de espectadores
            
        Returns:
            Mensagem formatada
        """
        return {
            "type": "room_create",
            "name": name,
            "is_private": is_private,
            "password": password,
            "max_spectators": max_spectators
        }
    
    @staticmethod
    def room_join(room_id: str, password: Optional[str] = None) -> Dict[str, Any]:
        """
        Cria mensagem para entrar em sala.
        
        Args:
            room_id: ID da sala
            password: Senha (se necessário)
            
        Returns:
            Mensagem formatada
        """
        return {
            "type": "room_join",
            "room_id": room_id,
            "password": password
        }
    
    @staticmethod
    def room_leave() -> Dict[str, Any]:
        """
        Cria mensagem para sair da sala.
        
        Returns:
            Mensagem formatada
        """
        return {"type": "room_leave"}
    
    @staticmethod
    def ready_toggle() -> Dict[str, Any]:
        """
        Cria mensagem para alternar status de pronto.
        
        Returns:
            Mensagem formatada
        """
        return {"type": "player_ready_toggle"}
    
    @staticmethod
    def game_input(paddle_y: float, timestamp: float) -> Dict[str, Any]:
        """
        Cria mensagem de input do jogo.
        
        Args:
            paddle_y: Posição Y da raquete
            timestamp: Timestamp do input
            
        Returns:
            Mensagem formatada
        """
        return {
            "type": "game_input",
            "paddle_y": paddle_y,
            "timestamp": timestamp
        }
    
    @staticmethod
    def chat_message(content: str, channel: str = "room") -> Dict[str, Any]:
        """
        Cria mensagem de chat.
        
        Args:
            content: Conteúdo da mensagem
            channel: Canal (room, global, tournament)
            
        Returns:
            Mensagem formatada
        """
        return {
            "type": "chat_message",
            "content": content,
            "channel": channel
        }
    
    @staticmethod
    def private_message(target_nickname: str, content: str) -> Dict[str, Any]:
        """
        Cria mensagem privada.
        
        Args:
            target_nickname: Nickname do destinatário
            content: Conteúdo da mensagem
            
        Returns:
            Mensagem formatada
        """
        return {
            "type": "chat_whisper",
            "target": target_nickname,
            "content": content
        }
    
    @staticmethod
    def friend_request(target_nickname: str) -> Dict[str, Any]:
        """
        Cria solicitação de amizade.
        
        Args:
            target_nickname: Nickname do alvo
            
        Returns:
            Mensagem formatada
        """
        return {
            "type": "friend_request",
            "target": target_nickname
        }
    
    @staticmethod
    def friend_response(request_id: int, accept: bool) -> Dict[str, Any]:
        """
        Responde a solicitação de amizade.
        
        Args:
            request_id: ID da solicitação
            accept: Se aceita
            
        Returns:
            Mensagem formatada
        """
        return {
            "type": "friend_response",
            "request_id": request_id,
            "accept": accept
        }
    
    @staticmethod
    def skin_update(paddle_skin: str, ball_skin: str) -> Dict[str, Any]:
        """
        Atualiza skins do jogador.
        
        Args:
            paddle_skin: ID da skin da raquete
            ball_skin: ID da skin da bola
            
        Returns:
            Mensagem formatada
        """
        return {
            "type": "skin_update",
            "paddle_skin": paddle_skin,
            "ball_skin": ball_skin
        }
