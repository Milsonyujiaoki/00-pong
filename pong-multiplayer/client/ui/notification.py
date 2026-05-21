"""
Sistema de notificações para interface Pygame.

Implementa notificações toast que aparecem temporariamente
na tela com animações de entrada/saída.
"""

import pygame
from typing import Optional, List, Tuple
from dataclasses import dataclass, field
from enum import Enum, auto
import time

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from shared.game_config import DEFAULT_COLORS


class NotificationType(Enum):
    """Tipos de notificação."""
    INFO = auto()
    SUCCESS = auto()
    WARNING = auto()
    ERROR = auto()


@dataclass
class NotificationStyle:
    """Estilo de notificação por tipo."""
    bg_color: Tuple[int, int, int]
    text_color: Tuple[int, int, int] = DEFAULT_COLORS.TEXT_PRIMARY
    border_color: Optional[Tuple[int, int, int]] = None


# Estilos padrão por tipo
NOTIFICATION_STYLES = {
    NotificationType.INFO: NotificationStyle(
        bg_color=(60, 60, 80),
        border_color=(100, 149, 237),
    ),
    NotificationType.SUCCESS: NotificationStyle(
        bg_color=(40, 80, 40),
        border_color=DEFAULT_COLORS.SUCCESS,
    ),
    NotificationType.WARNING: NotificationStyle(
        bg_color=(80, 60, 30),
        border_color=DEFAULT_COLORS.WARNING,
    ),
    NotificationType.ERROR: NotificationStyle(
        bg_color=(80, 40, 40),
        border_color=DEFAULT_COLORS.ERROR,
    ),
}


@dataclass
class Notification:
    """
    Uma notificação individual.
    
    Atributos:
        message: Texto da notificação
        type: Tipo (info, success, warning, error)
        duration: Duração em segundos
        created_at: Timestamp de criação
        y_position: Posição Y atual (para animação)
        target_y: Posição Y alvo
        alpha: Opacidade atual (0-255)
    """
    message: str
    type: NotificationType = NotificationType.INFO
    duration: float = 3.0
    created_at: float = field(default_factory=time.time)
    y_position: float = -100
    target_y: float = 0
    alpha: int = 255
    _state: str = "entering"  # entering, visible, exiting
    
    @property
    def is_expired(self) -> bool:
        """Verifica se a notificação expirou."""
        return time.time() - self.created_at > self.duration
    
    @property
    def style(self) -> NotificationStyle:
        """Retorna o estilo baseado no tipo."""
        return NOTIFICATION_STYLES[self.type]


class NotificationManager:
    """
    Gerenciador de notificações.
    
    Exibe notificações toast no topo da tela com animações.
    
    Uso:
        manager = NotificationManager(screen_width=1024)
        
        # Adicionar notificação
        manager.show("Bem-vindo!", NotificationType.SUCCESS)
        manager.show_error("Erro de conexão!")
        
        # No loop principal:
        manager.update(dt)
        manager.draw(screen)
    """
    
    def __init__(
        self,
        screen_width: int,
        max_notifications: int = 5,
        padding: int = 20,
        spacing: int = 10,
        notification_width: int = 400,
        notification_height: int = 60,
        font: Optional[pygame.font.Font] = None,
    ):
        """
        Inicializa o gerenciador.
        
        Args:
            screen_width: Largura da tela
            max_notifications: Máximo de notificações simultâneas
            padding: Padding da borda da tela
            spacing: Espaçamento entre notificações
            notification_width: Largura das notificações
            notification_height: Altura das notificações
            font: Fonte para o texto
        """
        self.screen_width = screen_width
        self.max_notifications = max_notifications
        self.padding = padding
        self.spacing = spacing
        self.notification_width = notification_width
        self.notification_height = notification_height
        
        # Lista de notificações ativas
        self._notifications: List[Notification] = []
        
        # Fonte
        if font:
            self._font = font
        else:
            pygame.font.init()
            self._font = pygame.font.Font(None, 24)
        
        # Velocidade de animação
        self._animation_speed = 8.0
    
    def show(
        self,
        message: str,
        type: NotificationType = NotificationType.INFO,
        duration: float = 3.0,
    ) -> None:
        """
        Mostra uma notificação.
        
        Args:
            message: Texto da notificação
            type: Tipo (info, success, warning, error)
            duration: Duração em segundos
        """
        # Remove notificações antigas se exceder limite
        while len(self._notifications) >= self.max_notifications:
            oldest = self._notifications[0]
            oldest._state = "exiting"
        
        # Calcula posição Y alvo
        target_y = self.padding
        for notif in self._notifications:
            if notif._state != "exiting":
                target_y += self.notification_height + self.spacing
        
        notification = Notification(
            message=message,
            type=type,
            duration=duration,
            target_y=target_y,
        )
        
        self._notifications.append(notification)
    
    def show_info(self, message: str, duration: float = 3.0) -> None:
        """Atalho para notificação de info."""
        self.show(message, NotificationType.INFO, duration)
    
    def show_success(self, message: str, duration: float = 3.0) -> None:
        """Atalho para notificação de sucesso."""
        self.show(message, NotificationType.SUCCESS, duration)
    
    def show_warning(self, message: str, duration: float = 3.0) -> None:
        """Atalho para notificação de aviso."""
        self.show(message, NotificationType.WARNING, duration)
    
    def show_error(self, message: str, duration: float = 4.0) -> None:
        """Atalho para notificação de erro."""
        self.show(message, NotificationType.ERROR, duration)
    
    def update(self, dt: float) -> None:
        """
        Atualiza estado das notificações.
        
        Args:
            dt: Delta time em segundos
        """
        to_remove = []
        
        for i, notif in enumerate(self._notifications):
            # Transição de estado
            if notif._state == "entering":
                # Anima entrada
                notif.y_position += (notif.target_y - notif.y_position) * min(1.0, dt * self._animation_speed)
                
                if abs(notif.y_position - notif.target_y) < 1:
                    notif.y_position = notif.target_y
                    notif._state = "visible"
            
            elif notif._state == "visible":
                # Verifica expiração
                if notif.is_expired:
                    notif._state = "exiting"
            
            elif notif._state == "exiting":
                # Anima saída (fade out + move up)
                notif.alpha = max(0, notif.alpha - int(500 * dt))
                notif.y_position -= 50 * dt
                
                if notif.alpha <= 0:
                    to_remove.append(notif)
        
        # Remove notificações finalizadas
        for notif in to_remove:
            self._notifications.remove(notif)
        
        # Recalcula posições Y após remoção
        target_y = self.padding
        for notif in self._notifications:
            if notif._state != "exiting":
                notif.target_y = target_y
                target_y += self.notification_height + self.spacing
    
    def draw(self, surface: pygame.Surface) -> None:
        """
        Desenha todas as notificações.
        
        Args:
            surface: Superfície onde desenhar
        """
        for notif in self._notifications:
            self._draw_notification(surface, notif)
    
    def _draw_notification(
        self,
        surface: pygame.Surface,
        notif: Notification,
    ) -> None:
        """Desenha uma notificação individual."""
        # Calcula posição X (centralizado ou à direita)
        x = self.screen_width - self.notification_width - self.padding
        y = int(notif.y_position)
        
        # Cria superfície com alpha
        notif_surface = pygame.Surface(
            (self.notification_width, self.notification_height),
            pygame.SRCALPHA,
        )
        
        style = notif.style
        
        # Desenha fundo
        bg_color = (*style.bg_color, notif.alpha)
        pygame.draw.rect(
            notif_surface,
            bg_color,
            (0, 0, self.notification_width, self.notification_height),
            border_radius=8,
        )
        
        # Desenha borda
        if style.border_color:
            border_color = (*style.border_color, notif.alpha)
            pygame.draw.rect(
                notif_surface,
                border_color,
                (0, 0, self.notification_width, self.notification_height),
                width=2,
                border_radius=8,
            )
            
            # Barra lateral colorida
            pygame.draw.rect(
                notif_surface,
                border_color,
                (0, 0, 4, self.notification_height),
                border_radius=2,
            )
        
        # Renderiza texto
        text_color = (*style.text_color, notif.alpha)
        
        # Quebra texto se necessário
        max_width = self.notification_width - 30
        words = notif.message.split(' ')
        lines = []
        current_line = ""
        
        for word in words:
            test_line = current_line + " " + word if current_line else word
            if self._font.size(test_line)[0] <= max_width:
                current_line = test_line
            else:
                if current_line:
                    lines.append(current_line)
                current_line = word
        
        if current_line:
            lines.append(current_line)
        
        # Desenha linhas de texto
        total_height = len(lines) * self._font.get_linesize()
        start_y = (self.notification_height - total_height) // 2
        
        for i, line in enumerate(lines[:2]):  # Máximo 2 linhas
            text_surface = self._font.render(line, True, style.text_color)
            text_surface.set_alpha(notif.alpha)
            
            text_y = start_y + i * self._font.get_linesize()
            notif_surface.blit(text_surface, (15, text_y))
        
        # Desenha na tela principal
        surface.blit(notif_surface, (x, y))
    
    def clear(self) -> None:
        """Remove todas as notificações."""
        for notif in self._notifications:
            notif._state = "exiting"
