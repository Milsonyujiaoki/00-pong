"""
Classe base para todas as telas do jogo.

Define a interface comum e funcionalidades compartilhadas.
"""

from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, TYPE_CHECKING
import pygame

if TYPE_CHECKING:
    from client.game_app import GameApp


class BaseScreen(ABC):
    """
    Classe base abstrata para telas do jogo.
    
    Todas as telas devem herdar desta classe e implementar
    os métodos abstratos.
    """
    
    def __init__(self, app: "GameApp"):
        """
        Inicializa a tela.
        
        Args:
            app: Referência à aplicação principal
        """
        self.app = app
        self.screen_width = app.screen_width
        self.screen_height = app.screen_height
        
        # Estado
        self.active = False
        self.initialized = False
        
        # Transições
        self.transition_in = False
        self.transition_out = False
        self.transition_progress = 0.0
        self.transition_speed = 0.1
        self.next_screen: Optional[str] = None
        self.next_screen_data: Optional[Dict[str, Any]] = None
        
        # Fontes comuns
        self.font_title = pygame.font.Font(None, 64)
        self.font_subtitle = pygame.font.Font(None, 36)
        self.font_body = pygame.font.Font(None, 24)
        self.font_small = pygame.font.Font(None, 20)
    
    def initialize(self) -> None:
        """
        Inicializa recursos da tela.
        
        Chamado uma vez quando a tela é criada.
        Sobrescreva este método para inicialização personalizada.
        """
        self.initialized = True
    
    def enter(self, data: Optional[Dict[str, Any]] = None) -> None:
        """
        Chamado quando a tela se torna ativa.
        
        Args:
            data: Dados opcionais passados da tela anterior
        """
        self.active = True
        self.transition_in = True
        self.transition_progress = 0.0
        
        if not self.initialized:
            self.initialize()
        
        self.on_enter(data)
    
    def exit(self) -> None:
        """Chamado quando a tela deixa de ser ativa."""
        self.active = False
        self.on_exit()
    
    def on_enter(self, data: Optional[Dict[str, Any]] = None) -> None:
        """
        Hook chamado ao entrar na tela.
        
        Args:
            data: Dados opcionais
        """
        pass
    
    def on_exit(self) -> None:
        """Hook chamado ao sair da tela."""
        pass
    
    @abstractmethod
    def handle_event(self, event: pygame.event.Event) -> bool:
        """
        Processa eventos do pygame.
        
        Args:
            event: Evento a processar
            
        Returns:
            True se o evento foi consumido
        """
        pass
    
    @abstractmethod
    def update(self, dt: float) -> None:
        """
        Atualiza a lógica da tela.
        
        Args:
            dt: Delta time em segundos
        """
        pass
    
    @abstractmethod
    def draw(self, screen: pygame.Surface) -> None:
        """
        Desenha a tela.
        
        Args:
            screen: Surface de destino
        """
        pass
    
    def update_transition(self, dt: float) -> None:
        """
        Atualiza animações de transição.
        
        Args:
            dt: Delta time em segundos
        """
        if self.transition_in:
            self.transition_progress += self.transition_speed
            if self.transition_progress >= 1.0:
                self.transition_progress = 1.0
                self.transition_in = False
        
        elif self.transition_out:
            self.transition_progress -= self.transition_speed
            if self.transition_progress <= 0.0:
                self.transition_progress = 0.0
                self.transition_out = False
                
                # Muda para próxima tela
                if self.next_screen:
                    self.app.change_screen(self.next_screen, self.next_screen_data)
    
    def goto(self, screen_name: str, data: Optional[Dict[str, Any]] = None) -> None:
        """
        Inicia transição para outra tela.
        
        Args:
            screen_name: Nome da tela de destino
            data: Dados a passar para a próxima tela
        """
        self.next_screen = screen_name
        self.next_screen_data = data
        self.transition_out = True
    
    def goto_immediate(self, screen_name: str, data: Optional[Dict[str, Any]] = None) -> None:
        """
        Muda imediatamente para outra tela.
        
        Args:
            screen_name: Nome da tela de destino
            data: Dados a passar para a próxima tela
        """
        self.app.change_screen(screen_name, data)
    
    def draw_background(self, screen: pygame.Surface) -> None:
        """
        Desenha o fundo padrão da tela.
        
        Args:
            screen: Surface de destino
        """
        # Gradiente vertical escuro
        for y in range(self.screen_height):
            ratio = y / self.screen_height
            color = (
                int(15 + 10 * ratio),
                int(15 + 10 * ratio),
                int(25 + 15 * ratio)
            )
            pygame.draw.line(screen, color, (0, y), (self.screen_width, y))
    
    def draw_title(
        self,
        screen: pygame.Surface,
        title: str,
        subtitle: Optional[str] = None,
        y_offset: int = 50
    ) -> int:
        """
        Desenha título e subtítulo centralizados.
        
        Args:
            screen: Surface de destino
            title: Título principal
            subtitle: Subtítulo opcional
            y_offset: Offset Y do topo
            
        Returns:
            Posição Y após o título
        """
        # Título
        title_surface = self.font_title.render(title, True, (255, 255, 255))
        title_rect = title_surface.get_rect(
            centerx=self.screen_width // 2,
            top=y_offset
        )
        screen.blit(title_surface, title_rect)
        
        current_y = title_rect.bottom + 10
        
        # Subtítulo
        if subtitle:
            subtitle_surface = self.font_subtitle.render(subtitle, True, (150, 150, 170))
            subtitle_rect = subtitle_surface.get_rect(
                centerx=self.screen_width // 2,
                top=current_y
            )
            screen.blit(subtitle_surface, subtitle_rect)
            current_y = subtitle_rect.bottom + 20
        
        return current_y
    
    def draw_centered_text(
        self,
        screen: pygame.Surface,
        text: str,
        y: int,
        font: Optional[pygame.font.Font] = None,
        color: tuple = (255, 255, 255)
    ) -> pygame.Rect:
        """
        Desenha texto centralizado.
        
        Args:
            screen: Surface de destino
            text: Texto a desenhar
            y: Posição Y
            font: Fonte (padrão: font_body)
            color: Cor do texto
            
        Returns:
            Retângulo do texto
        """
        font = font or self.font_body
        surface = font.render(text, True, color)
        rect = surface.get_rect(centerx=self.screen_width // 2, top=y)
        screen.blit(surface, rect)
        return rect
    
    def draw_transition_overlay(self, screen: pygame.Surface) -> None:
        """
        Desenha overlay de transição.
        
        Args:
            screen: Surface de destino
        """
        if self.transition_in or self.transition_out:
            alpha = int(255 * (1 - self.transition_progress))
            overlay = pygame.Surface((self.screen_width, self.screen_height))
            overlay.fill((0, 0, 0))
            overlay.set_alpha(alpha)
            screen.blit(overlay, (0, 0))
    
    def show_loading(self, screen: pygame.Surface, message: str = "Carregando...") -> None:
        """
        Mostra indicador de carregamento.
        
        Args:
            screen: Surface de destino
            message: Mensagem de carregamento
        """
        overlay = pygame.Surface((self.screen_width, self.screen_height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))
        
        text_surface = self.font_subtitle.render(message, True, (255, 255, 255))
        text_rect = text_surface.get_rect(center=(self.screen_width // 2, self.screen_height // 2))
        screen.blit(text_surface, text_rect)
    
    def play_sound(self, sound_name: str) -> None:
        """
        Reproduz um efeito sonoro.
        
        Args:
            sound_name: Nome do som a reproduzir
        """
        self.app.audio.play_sfx(sound_name)
    
    def show_notification(self, message: str, notification_type: str = "info") -> None:
        """
        Mostra uma notificação.
        
        Args:
            message: Mensagem da notificação
            notification_type: Tipo (info, success, warning, error)
        """
        self.app.show_notification(message, notification_type)
