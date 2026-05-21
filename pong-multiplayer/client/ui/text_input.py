"""
Componente de input de texto para interface Pygame.

Implementa campo de texto com cursor, seleção, validação
e suporte a senha (caracteres ocultos).
"""

import pygame
from typing import Optional, Callable, Tuple
from dataclasses import dataclass
import time

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from shared.game_config import DEFAULT_COLORS


@dataclass
class TextInputStyle:
    """
    Estilo visual de um input de texto.
    
    Atributos:
        bg_color: Cor de fundo
        bg_focus: Cor de fundo quando focado
        text_color: Cor do texto
        placeholder_color: Cor do placeholder
        border_color: Cor da borda normal
        border_focus: Cor da borda quando focado
        border_error: Cor da borda em erro
        border_radius: Raio das bordas
        border_width: Largura da borda
        cursor_color: Cor do cursor
        font_size: Tamanho da fonte
        padding: Padding interno
    """
    bg_color: Tuple[int, int, int] = DEFAULT_COLORS.INPUT_BACKGROUND
    bg_focus: Tuple[int, int, int] = (50, 50, 65)
    text_color: Tuple[int, int, int] = DEFAULT_COLORS.TEXT_PRIMARY
    placeholder_color: Tuple[int, int, int] = DEFAULT_COLORS.TEXT_SECONDARY
    border_color: Tuple[int, int, int] = DEFAULT_COLORS.INPUT_BORDER
    border_focus: Tuple[int, int, int] = DEFAULT_COLORS.INPUT_FOCUS
    border_error: Tuple[int, int, int] = DEFAULT_COLORS.ERROR
    border_radius: int = 6
    border_width: int = 2
    cursor_color: Tuple[int, int, int] = DEFAULT_COLORS.TEXT_PRIMARY
    font_size: int = 24
    padding: int = 12


class TextInput:
    """
    Campo de input de texto.
    
    Suporta:
    - Digitação de texto
    - Cursor piscando
    - Seleção de texto (básica)
    - Modo senha (caracteres ocultos)
    - Validação em tempo real
    - Limite de caracteres
    
    Uso:
        input = TextInput(
            rect=pygame.Rect(100, 100, 300, 50),
            placeholder="Digite seu nome...",
            on_change=lambda text: print(f"Texto: {text}")
        )
        
        # No loop principal:
        input.handle_event(event)
        input.update(dt)
        input.draw(screen)
    """
    
    def __init__(
        self,
        rect: pygame.Rect,
        placeholder: str = "",
        text: str = "",
        password: bool = False,
        max_length: int = 100,
        validator: Optional[Callable[[str], bool]] = None,
        on_change: Optional[Callable[[str], None]] = None,
        on_submit: Optional[Callable[[str], None]] = None,
        style: Optional[TextInputStyle] = None,
        font: Optional[pygame.font.Font] = None,
    ):
        """
        Inicializa o campo de texto.
        
        Args:
            rect: Retângulo com posição e tamanho
            placeholder: Texto de placeholder
            text: Texto inicial
            password: Se é campo de senha
            max_length: Máximo de caracteres
            validator: Função de validação
            on_change: Callback quando texto muda
            on_submit: Callback ao pressionar Enter
            style: Estilo visual
            font: Fonte para o texto
        """
        self.rect = rect
        self.placeholder = placeholder
        self._text = text
        self.password = password
        self.max_length = max_length
        self.validator = validator
        self.on_change = on_change
        self.on_submit = on_submit
        self.style = style or TextInputStyle()
        
        # Estado
        self._focused = False
        self._cursor_pos = len(text)
        self._cursor_visible = True
        self._cursor_timer = 0.0
        self._error = False
        
        # Scroll horizontal para textos longos
        self._scroll_offset = 0
        
        # Fonte
        if font:
            self._font = font
        else:
            pygame.font.init()
            self._font = pygame.font.Font(None, self.style.font_size)
    
    @property
    def text(self) -> str:
        """Retorna o texto atual."""
        return self._text
    
    @text.setter
    def text(self, value: str) -> None:
        """Define o texto."""
        self._text = value[:self.max_length]
        self._cursor_pos = min(self._cursor_pos, len(self._text))
        self._update_scroll()
        
        if self.on_change:
            self.on_change(self._text)
    
    @property
    def focused(self) -> bool:
        """Retorna se está focado."""
        return self._focused
    
    @focused.setter
    def focused(self, value: bool) -> None:
        """Define foco."""
        self._focused = value
        if value:
            self._cursor_visible = True
            self._cursor_timer = 0.0
    
    def set_error(self, error: bool) -> None:
        """Define estado de erro."""
        self._error = error
    
    def _update_scroll(self) -> None:
        """Atualiza scroll horizontal para manter cursor visível."""
        # Área de texto disponível
        text_area_width = self.rect.width - self.style.padding * 2
        
        # Texto até o cursor
        display_text = self._get_display_text()
        text_before_cursor = display_text[:self._cursor_pos]
        cursor_x = self._font.size(text_before_cursor)[0]
        
        # Ajusta scroll
        if cursor_x - self._scroll_offset > text_area_width:
            self._scroll_offset = cursor_x - text_area_width
        elif cursor_x - self._scroll_offset < 0:
            self._scroll_offset = cursor_x
    
    def _get_display_text(self) -> str:
        """Retorna texto para exibição (oculto se senha)."""
        if self.password:
            return "*" * len(self._text)
        return self._text
    
    def handle_event(self, event: pygame.event.Event) -> bool:
        """
        Processa um evento.
        
        Args:
            event: Evento Pygame
            
        Retorna:
            True se o evento foi consumido
        """
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                # Verifica se clicou no input
                if self.rect.collidepoint(event.pos):
                    self.focused = True
                    
                    # Posiciona cursor no clique
                    rel_x = event.pos[0] - self.rect.x - self.style.padding + self._scroll_offset
                    display_text = self._get_display_text()
                    
                    # Encontra posição do cursor
                    for i in range(len(display_text) + 1):
                        char_width = self._font.size(display_text[:i])[0]
                        if char_width >= rel_x:
                            self._cursor_pos = i
                            break
                    else:
                        self._cursor_pos = len(display_text)
                    
                    self._update_scroll()
                    return True
                else:
                    self.focused = False
        
        elif event.type == pygame.KEYDOWN and self._focused:
            if event.key == pygame.K_BACKSPACE:
                if self._cursor_pos > 0:
                    self._text = self._text[:self._cursor_pos-1] + self._text[self._cursor_pos:]
                    self._cursor_pos -= 1
                    self._validate_and_notify()
                return True
            
            elif event.key == pygame.K_DELETE:
                if self._cursor_pos < len(self._text):
                    self._text = self._text[:self._cursor_pos] + self._text[self._cursor_pos+1:]
                    self._validate_and_notify()
                return True
            
            elif event.key == pygame.K_LEFT:
                if self._cursor_pos > 0:
                    self._cursor_pos -= 1
                    self._update_scroll()
                return True
            
            elif event.key == pygame.K_RIGHT:
                if self._cursor_pos < len(self._text):
                    self._cursor_pos += 1
                    self._update_scroll()
                return True
            
            elif event.key == pygame.K_HOME:
                self._cursor_pos = 0
                self._update_scroll()
                return True
            
            elif event.key == pygame.K_END:
                self._cursor_pos = len(self._text)
                self._update_scroll()
                return True
            
            elif event.key == pygame.K_RETURN or event.key == pygame.K_KP_ENTER:
                if self.on_submit:
                    self.on_submit(self._text)
                return True
            
            elif event.key == pygame.K_ESCAPE:
                self.focused = False
                return True
            
            elif event.unicode and len(self._text) < self.max_length:
                # Ignora caracteres de controle
                if ord(event.unicode) >= 32:
                    self._text = (
                        self._text[:self._cursor_pos] + 
                        event.unicode + 
                        self._text[self._cursor_pos:]
                    )
                    self._cursor_pos += 1
                    self._validate_and_notify()
                    return True
        
        return False
    
    def _validate_and_notify(self) -> None:
        """Valida texto e notifica mudança."""
        self._update_scroll()
        
        if self.validator:
            self._error = not self.validator(self._text)
        
        if self.on_change:
            self.on_change(self._text)
    
    def update(self, dt: float) -> None:
        """
        Atualiza estado do input.
        
        Args:
            dt: Delta time em segundos
        """
        if self._focused:
            self._cursor_timer += dt
            if self._cursor_timer >= 0.5:
                self._cursor_visible = not self._cursor_visible
                self._cursor_timer = 0.0
    
    def draw(self, surface: pygame.Surface) -> None:
        """
        Desenha o input.
        
        Args:
            surface: Superfície onde desenhar
        """
        # Cor de fundo
        bg_color = self.style.bg_focus if self._focused else self.style.bg_color
        
        # Desenha fundo
        pygame.draw.rect(
            surface,
            bg_color,
            self.rect,
            border_radius=self.style.border_radius,
        )
        
        # Cor da borda
        if self._error:
            border_color = self.style.border_error
        elif self._focused:
            border_color = self.style.border_focus
        else:
            border_color = self.style.border_color
        
        # Desenha borda
        pygame.draw.rect(
            surface,
            border_color,
            self.rect,
            width=self.style.border_width,
            border_radius=self.style.border_radius,
        )
        
        # Área de clipping para texto
        text_area = pygame.Rect(
            self.rect.x + self.style.padding,
            self.rect.y,
            self.rect.width - self.style.padding * 2,
            self.rect.height,
        )
        
        # Cria superfície de clipping
        clip_surface = surface.subsurface(text_area)
        
        # Texto a exibir
        if self._text:
            display_text = self._get_display_text()
            text_surface = self._font.render(
                display_text, True, self.style.text_color
            )
            
            # Posição do texto (com scroll)
            text_x = -self._scroll_offset
            text_y = (text_area.height - text_surface.get_height()) // 2
            
            clip_surface.blit(text_surface, (text_x, text_y))
        elif not self._focused:
            # Placeholder
            placeholder_surface = self._font.render(
                self.placeholder, True, self.style.placeholder_color
            )
            text_y = (text_area.height - placeholder_surface.get_height()) // 2
            clip_surface.blit(placeholder_surface, (0, text_y))
        
        # Cursor
        if self._focused and self._cursor_visible:
            display_text = self._get_display_text()
            text_before_cursor = display_text[:self._cursor_pos]
            cursor_x = self._font.size(text_before_cursor)[0] - self._scroll_offset
            cursor_y = (text_area.height - self.style.font_size) // 2
            cursor_height = self.style.font_size
            
            # Só desenha se estiver visível na área de clipping
            if 0 <= cursor_x <= text_area.width:
                pygame.draw.rect(
                    clip_surface,
                    self.style.cursor_color,
                    (cursor_x, cursor_y, 2, cursor_height),
                )
    
    def is_valid(self) -> bool:
        """Retorna se o texto atual é válido."""
        if self.validator:
            return self.validator(self._text)
        return True
    
    def clear(self) -> None:
        """Limpa o texto."""
        self.text = ""
        self._cursor_pos = 0
        self._scroll_offset = 0
