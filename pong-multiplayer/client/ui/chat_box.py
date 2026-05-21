"""
Componente de caixa de chat.

Exibe mensagens de chat com scroll, input e suporte a menções.
"""

from dataclasses import dataclass, field
from typing import Optional, List, Callable, Tuple
from datetime import datetime
from enum import Enum, auto
import pygame

from client.ui.panel import ScrollablePanel, PanelStyle
from client.ui.text_input import TextInput


class ChatMessageType(Enum):
    """Tipos de mensagem de chat."""
    NORMAL = auto()
    SYSTEM = auto()
    WHISPER = auto()
    MENTION = auto()


@dataclass
class ChatMessage:
    """
    Mensagem de chat.
    
    Attributes:
        author: Nome do autor
        content: Conteúdo da mensagem
        timestamp: Data/hora da mensagem
        message_type: Tipo da mensagem
        target: Destinatário (para whispers)
    """
    author: str
    content: str
    timestamp: datetime = field(default_factory=datetime.now)
    message_type: ChatMessageType = ChatMessageType.NORMAL
    target: Optional[str] = None
    
    def format_time(self) -> str:
        """Retorna o timestamp formatado."""
        return self.timestamp.strftime("%H:%M")


@dataclass
class ChatBoxStyle:
    """
    Estilo visual da caixa de chat.
    
    Attributes:
        panel_style: Estilo do painel
        message_font_size: Tamanho da fonte das mensagens
        author_color: Cor do nome do autor
        message_color: Cor do texto da mensagem
        system_color: Cor das mensagens de sistema
        whisper_color: Cor das mensagens privadas
        mention_color: Cor das menções
        mention_highlight: Cor de fundo das menções
        timestamp_color: Cor do timestamp
        line_spacing: Espaçamento entre linhas
    """
    panel_style: Optional[PanelStyle] = None
    message_font_size: int = 18
    author_color: Tuple[int, int, int] = (100, 200, 255)
    message_color: Tuple[int, int, int] = (220, 220, 220)
    system_color: Tuple[int, int, int] = (255, 200, 100)
    whisper_color: Tuple[int, int, int] = (200, 150, 255)
    mention_color: Tuple[int, int, int] = (255, 255, 100)
    mention_highlight: Tuple[int, int, int, int] = (80, 60, 20, 100)
    timestamp_color: Tuple[int, int, int] = (120, 120, 120)
    line_spacing: int = 4


class ChatBox:
    """
    Caixa de chat com mensagens e input.
    
    Exemplo:
        chat = ChatBox(10, 400, 300, 200)
        chat.add_message(ChatMessage("Jogador1", "Olá!"))
    """
    
    def __init__(
        self,
        x: int,
        y: int,
        width: int,
        height: int,
        style: Optional[ChatBoxStyle] = None,
        title: str = "Chat",
        title_font: Optional[pygame.font.Font] = None,
        on_send: Optional[Callable[[str], None]] = None,
        max_messages: int = 100,
        my_nickname: str = ""
    ):
        """
        Inicializa a caixa de chat.
        
        Args:
            x: Posição X
            y: Posição Y
            width: Largura
            height: Altura
            style: Estilo visual
            title: Título do chat
            title_font: Fonte do título
            on_send: Callback ao enviar mensagem
            max_messages: Máximo de mensagens armazenadas
            my_nickname: Nickname do usuário atual (para destacar menções)
        """
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.style = style or ChatBoxStyle()
        self.on_send = on_send
        self.max_messages = max_messages
        self.my_nickname = my_nickname
        
        # Fontes
        self.title_font = title_font or pygame.font.Font(None, 24)
        self.message_font = pygame.font.Font(None, self.style.message_font_size)
        
        # Mensagens
        self.messages: List[ChatMessage] = []
        
        # Altura do input
        input_height = 35
        
        # Painel de mensagens
        panel_style = self.style.panel_style or PanelStyle(
            background_color=(20, 20, 30, 220),
            border_color=(50, 50, 70, 255),
            border_width=1,
            border_radius=8,
            padding=(8, 8, 8, 8)
        )
        
        self.messages_panel = ScrollablePanel(
            x, y,
            width, height - input_height - 8,
            content_height=100,
            style=panel_style,
            title=title,
            title_font=self.title_font
        )
        
        # Input de mensagem
        self.input = TextInput(
            x, y + height - input_height,
            width, input_height,
            font=self.message_font,
            placeholder="Digite uma mensagem...",
            max_length=200
        )
        
        # Estado
        self.visible = True
        self.auto_scroll = True
        self._needs_update = True
    
    def add_message(self, message: ChatMessage) -> None:
        """
        Adiciona uma mensagem ao chat.
        
        Args:
            message: Mensagem a adicionar
        """
        self.messages.append(message)
        
        # Remove mensagens antigas
        if len(self.messages) > self.max_messages:
            self.messages = self.messages[-self.max_messages:]
        
        self._needs_update = True
        
        if self.auto_scroll:
            self.messages_panel.scroll_to_bottom()
    
    def add_system_message(self, content: str) -> None:
        """
        Adiciona uma mensagem de sistema.
        
        Args:
            content: Conteúdo da mensagem
        """
        self.add_message(ChatMessage(
            author="Sistema",
            content=content,
            message_type=ChatMessageType.SYSTEM
        ))
    
    def _send_message(self) -> None:
        """Envia a mensagem atual."""
        text = self.input.text.strip()
        if not text:
            return
        
        if self.on_send:
            self.on_send(text)
        
        self.input.text = ""
    
    def _render_messages(self) -> None:
        """Renderiza as mensagens no painel."""
        self.messages_panel.content_surface.fill((0, 0, 0, 0))
        
        y_offset = 0
        line_height = self.message_font.get_height() + self.style.line_spacing
        
        for msg in self.messages:
            # Verifica se é uma menção ao usuário atual
            is_mentioned = (
                self.my_nickname and 
                f"@{self.my_nickname}" in msg.content
            )
            
            # Determina cores baseado no tipo
            if msg.message_type == ChatMessageType.SYSTEM:
                author_color = self.style.system_color
                message_color = self.style.system_color
            elif msg.message_type == ChatMessageType.WHISPER:
                author_color = self.style.whisper_color
                message_color = self.style.whisper_color
            elif is_mentioned:
                author_color = self.style.mention_color
                message_color = self.style.mention_color
            else:
                author_color = self.style.author_color
                message_color = self.style.message_color
            
            # Background para menções
            if is_mentioned:
                highlight_rect = pygame.Rect(
                    0, y_offset,
                    self.messages_panel.content_surface.get_width(),
                    line_height
                )
                pygame.draw.rect(
                    self.messages_panel.content_surface,
                    self.style.mention_highlight,
                    highlight_rect
                )
            
            # Timestamp
            time_text = f"[{msg.format_time()}] "
            time_surface = self.message_font.render(
                time_text,
                True,
                self.style.timestamp_color
            )
            self.messages_panel.content_surface.blit(time_surface, (0, y_offset))
            x_offset = time_surface.get_width()
            
            # Autor
            if msg.message_type == ChatMessageType.WHISPER:
                author_text = f"[{msg.author} -> {msg.target}]: "
            else:
                author_text = f"{msg.author}: "
            
            author_surface = self.message_font.render(
                author_text,
                True,
                author_color
            )
            self.messages_panel.content_surface.blit(author_surface, (x_offset, y_offset))
            x_offset += author_surface.get_width()
            
            # Mensagem (com quebra de linha se necessário)
            remaining_width = (
                self.messages_panel.content_surface.get_width() - x_offset
            )
            
            content = msg.content
            
            # Renderiza menções com cor diferente
            if self.my_nickname and f"@{self.my_nickname}" in content:
                parts = content.split(f"@{self.my_nickname}")
                for i, part in enumerate(parts):
                    if part:
                        part_surface = self.message_font.render(
                            part, True, message_color
                        )
                        self.messages_panel.content_surface.blit(
                            part_surface, (x_offset, y_offset)
                        )
                        x_offset += part_surface.get_width()
                    
                    if i < len(parts) - 1:
                        mention_surface = self.message_font.render(
                            f"@{self.my_nickname}",
                            True,
                            self.style.mention_color
                        )
                        self.messages_panel.content_surface.blit(
                            mention_surface, (x_offset, y_offset)
                        )
                        x_offset += mention_surface.get_width()
            else:
                message_surface = self.message_font.render(
                    content, True, message_color
                )
                self.messages_panel.content_surface.blit(
                    message_surface, (x_offset, y_offset)
                )
            
            y_offset += line_height
        
        # Atualiza altura do conteúdo
        total_height = max(
            line_height * len(self.messages),
            self.messages_panel.get_content_rect().height
        )
        self.messages_panel.set_content_height(total_height)
    
    def handle_event(self, event: pygame.event.Event) -> bool:
        """
        Processa eventos do chat.
        
        Args:
            event: Evento do pygame
            
        Returns:
            True se o evento foi consumido
        """
        if not self.visible:
            return False
        
        # Enter envia mensagem
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_RETURN and self.input.focused:
                self._send_message()
                return True
        
        # Scroll nas mensagens
        if self.messages_panel.handle_event(event):
            # Se o usuário scrollou manualmente, desativa auto-scroll
            if event.type == pygame.MOUSEWHEEL:
                content_rect = self.messages_panel.get_content_rect()
                if self.messages_panel.scroll_y < self.messages_panel.max_scroll:
                    self.auto_scroll = False
                else:
                    self.auto_scroll = True
            return True
        
        # Input de texto
        if self.input.handle_event(event):
            return True
        
        return False
    
    def update(self, dt: float) -> None:
        """
        Atualiza o chat.
        
        Args:
            dt: Delta time em segundos
        """
        if not self.visible:
            return
        
        if self._needs_update:
            self._render_messages()
            self._needs_update = False
        
        self.input.update(dt)
    
    def draw(self, screen: pygame.Surface) -> None:
        """
        Desenha o chat.
        
        Args:
            screen: Surface de destino
        """
        if not self.visible:
            return
        
        self.messages_panel.draw(screen)
        self.input.draw(screen)
    
    def set_position(self, x: int, y: int) -> None:
        """
        Define a posição do chat.
        
        Args:
            x: Nova posição X
            y: Nova posição Y
        """
        self.x = x
        self.y = y
        
        input_height = 35
        self.messages_panel.set_position(x, y)
        self.input.x = x
        self.input.y = y + self.height - input_height
        self.input.rect.x = self.input.x
        self.input.rect.y = self.input.y
    
    def set_my_nickname(self, nickname: str) -> None:
        """
        Define o nickname do usuário atual.
        
        Args:
            nickname: Nickname do usuário
        """
        self.my_nickname = nickname
        self._needs_update = True
    
    def clear(self) -> None:
        """Limpa todas as mensagens."""
        self.messages.clear()
        self._needs_update = True
    
    def focus_input(self) -> None:
        """Foca o campo de input."""
        self.input.focused = True
    
    def unfocus_input(self) -> None:
        """Remove o foco do campo de input."""
        self.input.focused = False


class TabChatBox:
    """
    Caixa de chat com múltiplas abas (Global, Sala, Privado).
    """
    
    def __init__(
        self,
        x: int,
        y: int,
        width: int,
        height: int,
        tabs: List[str] = None,
        style: Optional[ChatBoxStyle] = None,
        on_send: Optional[Callable[[str, str], None]] = None,
        my_nickname: str = ""
    ):
        """
        Inicializa o chat com abas.
        
        Args:
            x: Posição X
            y: Posição Y
            width: Largura
            height: Altura
            tabs: Lista de nomes das abas
            style: Estilo visual
            on_send: Callback ao enviar (mensagem, aba_atual)
            my_nickname: Nickname do usuário
        """
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.tabs = tabs or ["Global", "Sala"]
        self.style = style or ChatBoxStyle()
        self.on_send_callback = on_send
        self.my_nickname = my_nickname
        
        # Estado
        self.current_tab = 0
        self.visible = True
        
        # Fontes
        self.tab_font = pygame.font.Font(None, 20)
        
        # Dimensões das abas
        self.tab_height = 28
        
        # Cria caixas de chat para cada aba
        self.chat_boxes: List[ChatBox] = []
        for tab_name in self.tabs:
            chat = ChatBox(
                x, y + self.tab_height,
                width, height - self.tab_height,
                style=style,
                title="",  # Sem título, usamos abas
                on_send=lambda msg, t=tab_name: self._on_send(msg, t),
                my_nickname=my_nickname
            )
            self.chat_boxes.append(chat)
        
        # Notificações não lidas por aba
        self.unread: List[int] = [0] * len(self.tabs)
    
    def _on_send(self, message: str, tab_name: str) -> None:
        """
        Handler interno de envio de mensagem.
        
        Args:
            message: Mensagem enviada
            tab_name: Nome da aba
        """
        if self.on_send_callback:
            self.on_send_callback(message, tab_name)
    
    def add_message(self, tab_index: int, message: ChatMessage) -> None:
        """
        Adiciona mensagem a uma aba específica.
        
        Args:
            tab_index: Índice da aba
            message: Mensagem a adicionar
        """
        if 0 <= tab_index < len(self.chat_boxes):
            self.chat_boxes[tab_index].add_message(message)
            
            # Marca como não lida se não for a aba atual
            if tab_index != self.current_tab:
                self.unread[tab_index] += 1
    
    def add_message_to_tab(self, tab_name: str, message: ChatMessage) -> None:
        """
        Adiciona mensagem a uma aba pelo nome.
        
        Args:
            tab_name: Nome da aba
            message: Mensagem a adicionar
        """
        try:
            index = self.tabs.index(tab_name)
            self.add_message(index, message)
        except ValueError:
            pass
    
    def switch_tab(self, index: int) -> None:
        """
        Muda para uma aba específica.
        
        Args:
            index: Índice da aba
        """
        if 0 <= index < len(self.tabs):
            self.current_tab = index
            self.unread[index] = 0
    
    def handle_event(self, event: pygame.event.Event) -> bool:
        """
        Processa eventos.
        
        Args:
            event: Evento do pygame
            
        Returns:
            True se consumido
        """
        if not self.visible:
            return False
        
        # Clique nas abas
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                mouse_x, mouse_y = event.pos
                
                if self.y <= mouse_y <= self.y + self.tab_height:
                    tab_width = self.width // len(self.tabs)
                    
                    for i in range(len(self.tabs)):
                        tab_x = self.x + i * tab_width
                        if tab_x <= mouse_x <= tab_x + tab_width:
                            self.switch_tab(i)
                            return True
        
        # Eventos do chat atual
        return self.chat_boxes[self.current_tab].handle_event(event)
    
    def update(self, dt: float) -> None:
        """
        Atualiza o chat.
        
        Args:
            dt: Delta time
        """
        if not self.visible:
            return
        
        self.chat_boxes[self.current_tab].update(dt)
    
    def draw(self, screen: pygame.Surface) -> None:
        """
        Desenha o chat com abas.
        
        Args:
            screen: Surface de destino
        """
        if not self.visible:
            return
        
        # Desenha abas
        tab_width = self.width // len(self.tabs)
        
        for i, tab_name in enumerate(self.tabs):
            tab_x = self.x + i * tab_width
            tab_rect = pygame.Rect(tab_x, self.y, tab_width, self.tab_height)
            
            # Cor da aba
            if i == self.current_tab:
                bg_color = (50, 50, 70)
                text_color = (255, 255, 255)
            else:
                bg_color = (30, 30, 45)
                text_color = (150, 150, 150)
            
            pygame.draw.rect(screen, bg_color, tab_rect)
            pygame.draw.rect(screen, (60, 60, 80), tab_rect, 1)
            
            # Nome da aba
            tab_text = tab_name
            if self.unread[i] > 0:
                tab_text = f"{tab_name} ({self.unread[i]})"
            
            text_surface = self.tab_font.render(tab_text, True, text_color)
            text_rect = text_surface.get_rect(center=tab_rect.center)
            screen.blit(text_surface, text_rect)
        
        # Desenha chat atual
        self.chat_boxes[self.current_tab].draw(screen)
    
    def set_my_nickname(self, nickname: str) -> None:
        """
        Define o nickname do usuário.
        
        Args:
            nickname: Nickname
        """
        self.my_nickname = nickname
        for chat in self.chat_boxes:
            chat.set_my_nickname(nickname)
