"""
Componente de botão para interface Pygame.

Implementa botões com estados (normal, hover, pressionado, desabilitado),
animações suaves e suporte a callback.
"""

import pygame
from typing import Optional, Callable, Tuple
from dataclasses import dataclass, field
from enum import Enum, auto

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from shared.game_config import Colors, DEFAULT_COLORS


class ButtonState(Enum):
    """Estados possíveis do botão."""
    NORMAL = auto()
    HOVER = auto()
    PRESSED = auto()
    DISABLED = auto()


@dataclass
class ButtonStyle:
    """
    Estilo visual de um botão.
    
    Atributos:
        bg_normal: Cor de fundo normal
        bg_hover: Cor de fundo no hover
        bg_pressed: Cor de fundo pressionado
        bg_disabled: Cor de fundo desabilitado
        text_color: Cor do texto
        text_disabled: Cor do texto desabilitado
        border_radius: Raio das bordas arredondadas
        border_width: Largura da borda
        border_color: Cor da borda
        font_size: Tamanho da fonte
        padding_x: Padding horizontal
        padding_y: Padding vertical
    """
    bg_normal: Tuple[int, int, int] = DEFAULT_COLORS.BUTTON_NORMAL
    bg_hover: Tuple[int, int, int] = DEFAULT_COLORS.BUTTON_HOVER
    bg_pressed: Tuple[int, int, int] = DEFAULT_COLORS.BUTTON_ACTIVE
    bg_disabled: Tuple[int, int, int] = DEFAULT_COLORS.BUTTON_DISABLED
    text_color: Tuple[int, int, int] = DEFAULT_COLORS.TEXT_PRIMARY
    text_disabled: Tuple[int, int, int] = DEFAULT_COLORS.TEXT_SECONDARY
    border_radius: int = 8
    border_width: int = 0
    border_color: Tuple[int, int, int] = DEFAULT_COLORS.INPUT_BORDER
    font_size: int = 24
    padding_x: int = 20
    padding_y: int = 12


class Button:
    """
    Botão clicável com estados e animações.
    
    Uso:
        button = Button(
            rect=pygame.Rect(100, 100, 200, 50),
            text="Clique aqui",
            on_click=lambda: print("Clicado!")
        )
        
        # No loop principal:
        button.handle_event(event)
        button.update(dt)
        button.draw(screen)
    """
    
    def __init__(
        self,
        rect: pygame.Rect,
        text: str,
        on_click: Optional[Callable[[], None]] = None,
        style: Optional[ButtonStyle] = None,
        disabled: bool = False,
        font: Optional[pygame.font.Font] = None,
    ):
        """
        Inicializa o botão.
        
        Args:
            rect: Retângulo com posição e tamanho
            text: Texto do botão
            on_click: Função callback ao clicar
            style: Estilo visual
            disabled: Se começa desabilitado
            font: Fonte para o texto (usa padrão se None)
        """
        self.rect = rect
        self.text = text
        self.on_click = on_click
        self.style = style or ButtonStyle()
        self._disabled = disabled
        
        # Estado atual
        self._state = ButtonState.DISABLED if disabled else ButtonState.NORMAL
        
        # Animação
        self._hover_progress = 0.0
        self._press_progress = 0.0
        
        # Fonte
        if font:
            self._font = font
        else:
            pygame.font.init()
            self._font = pygame.font.Font(None, self.style.font_size)
        
        # Pré-renderiza texto
        self._render_text()
    
    def _render_text(self) -> None:
        """Pré-renderiza o texto do botão."""
        text_color = (
            self.style.text_disabled if self._disabled 
            else self.style.text_color
        )
        self._text_surface = self._font.render(self.text, True, text_color)
        self._text_rect = self._text_surface.get_rect(center=self.rect.center)
    
    @property
    def disabled(self) -> bool:
        """Retorna se o botão está desabilitado."""
        return self._disabled
    
    @disabled.setter
    def disabled(self, value: bool) -> None:
        """Define se o botão está desabilitado."""
        self._disabled = value
        self._state = ButtonState.DISABLED if value else ButtonState.NORMAL
        self._render_text()
    
    def set_text(self, text: str) -> None:
        """Altera o texto do botão."""
        self.text = text
        self._render_text()
    
    def handle_event(self, event: pygame.event.Event) -> bool:
        """
        Processa um evento.
        
        Args:
            event: Evento Pygame
            
        Retorna:
            True se o evento foi consumido
        """
        if self._disabled:
            return False
        
        if event.type == pygame.MOUSEMOTION:
            if self.rect.collidepoint(event.pos):
                if self._state != ButtonState.PRESSED:
                    self._state = ButtonState.HOVER
            else:
                self._state = ButtonState.NORMAL
            return False
        
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1 and self.rect.collidepoint(event.pos):
                self._state = ButtonState.PRESSED
                return True
        
        elif event.type == pygame.MOUSEBUTTONUP:
            if event.button == 1:
                was_pressed = self._state == ButtonState.PRESSED
                
                if self.rect.collidepoint(event.pos):
                    self._state = ButtonState.HOVER
                    if was_pressed and self.on_click:
                        self.on_click()
                        return True
                else:
                    self._state = ButtonState.NORMAL
        
        return False
    
    def update(self, dt: float) -> None:
        """
        Atualiza animações do botão.
        
        Args:
            dt: Delta time em segundos
        """
        # Animação de hover
        target_hover = 1.0 if self._state == ButtonState.HOVER else 0.0
        self._hover_progress += (target_hover - self._hover_progress) * min(1.0, dt * 10)
        
        # Animação de press
        target_press = 1.0 if self._state == ButtonState.PRESSED else 0.0
        self._press_progress += (target_press - self._press_progress) * min(1.0, dt * 15)
    
    def _lerp_color(
        self,
        color1: Tuple[int, int, int],
        color2: Tuple[int, int, int],
        t: float,
    ) -> Tuple[int, int, int]:
        """Interpola entre duas cores."""
        return (
            int(color1[0] + (color2[0] - color1[0]) * t),
            int(color1[1] + (color2[1] - color1[1]) * t),
            int(color1[2] + (color2[2] - color1[2]) * t),
        )
    
    def draw(self, surface: pygame.Surface) -> None:
        """
        Desenha o botão.
        
        Args:
            surface: Superfície onde desenhar
        """
        # Determina cor de fundo
        if self._disabled:
            bg_color = self.style.bg_disabled
        else:
            bg_color = self._lerp_color(
                self.style.bg_normal,
                self.style.bg_hover,
                self._hover_progress,
            )
            bg_color = self._lerp_color(
                bg_color,
                self.style.bg_pressed,
                self._press_progress,
            )
        
        # Desenha fundo
        pygame.draw.rect(
            surface,
            bg_color,
            self.rect,
            border_radius=self.style.border_radius,
        )
        
        # Desenha borda se necessário
        if self.style.border_width > 0:
            pygame.draw.rect(
                surface,
                self.style.border_color,
                self.rect,
                width=self.style.border_width,
                border_radius=self.style.border_radius,
            )
        
        # Offset quando pressionado
        text_rect = self._text_rect.copy()
        if self._state == ButtonState.PRESSED:
            text_rect.y += 2
        
        # Desenha texto
        surface.blit(self._text_surface, text_rect)
    
    def is_hovered(self) -> bool:
        """Retorna se o mouse está sobre o botão."""
        return self._state in (ButtonState.HOVER, ButtonState.PRESSED)


class IconButton(Button):
    """
    Botão com ícone ao invés de texto.
    
    O ícone pode ser uma superfície Pygame ou um caractere.
    """
    
    def __init__(
        self,
        rect: pygame.Rect,
        icon: pygame.Surface,
        on_click: Optional[Callable[[], None]] = None,
        style: Optional[ButtonStyle] = None,
        disabled: bool = False,
    ):
        """
        Inicializa o botão de ícone.
        
        Args:
            rect: Retângulo com posição e tamanho
            icon: Superfície com o ícone
            on_click: Função callback ao clicar
            style: Estilo visual
            disabled: Se começa desabilitado
        """
        super().__init__(rect, "", on_click, style, disabled)
        self._icon = icon
        self._icon_rect = self._icon.get_rect(center=self.rect.center)
    
    def _render_text(self) -> None:
        """Override - não renderiza texto."""
        pass
    
    def draw(self, surface: pygame.Surface) -> None:
        """Desenha o botão com ícone."""
        # Desenha fundo
        if self._disabled:
            bg_color = self.style.bg_disabled
        else:
            bg_color = self._lerp_color(
                self.style.bg_normal,
                self.style.bg_hover,
                self._hover_progress,
            )
            bg_color = self._lerp_color(
                bg_color,
                self.style.bg_pressed,
                self._press_progress,
            )
        
        pygame.draw.rect(
            surface,
            bg_color,
            self.rect,
            border_radius=self.style.border_radius,
        )
        
        if self.style.border_width > 0:
            pygame.draw.rect(
                surface,
                self.style.border_color,
                self.rect,
                width=self.style.border_width,
                border_radius=self.style.border_radius,
            )
        
        # Desenha ícone
        icon_rect = self._icon_rect.copy()
        if self._state == ButtonState.PRESSED:
            icon_rect.y += 2
        
        # Aplica opacidade se desabilitado
        if self._disabled:
            icon = self._icon.copy()
            icon.set_alpha(128)
            surface.blit(icon, icon_rect)
        else:
            surface.blit(self._icon, icon_rect)
