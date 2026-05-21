"""
Painel de interface do usuário.

Componente de container para agrupar outros elementos de UI.
Suporta bordas arredondadas, cores de fundo e sombras.
"""

from dataclasses import dataclass, field
from typing import Optional, Tuple, List, Any
import pygame


@dataclass
class PanelStyle:
    """
    Estilo visual do painel.
    
    Attributes:
        background_color: Cor de fundo do painel (RGBA)
        border_color: Cor da borda (RGBA)
        border_width: Largura da borda em pixels
        border_radius: Raio dos cantos arredondados
        shadow_color: Cor da sombra (RGBA)
        shadow_offset: Offset da sombra (x, y)
        shadow_blur: Quantidade de blur na sombra
        padding: Padding interno (top, right, bottom, left)
    """
    background_color: Tuple[int, int, int, int] = (30, 30, 40, 230)
    border_color: Tuple[int, int, int, int] = (60, 60, 80, 255)
    border_width: int = 2
    border_radius: int = 12
    shadow_color: Tuple[int, int, int, int] = (0, 0, 0, 100)
    shadow_offset: Tuple[int, int] = (4, 4)
    shadow_blur: int = 8
    padding: Tuple[int, int, int, int] = (16, 16, 16, 16)  # top, right, bottom, left


class Panel:
    """
    Painel de interface para agrupar elementos.
    
    Exemplo:
        panel = Panel(100, 100, 300, 200)
        panel.draw(screen)
    """
    
    def __init__(
        self,
        x: int,
        y: int,
        width: int,
        height: int,
        style: Optional[PanelStyle] = None,
        title: Optional[str] = None,
        title_font: Optional[pygame.font.Font] = None
    ):
        """
        Inicializa o painel.
        
        Args:
            x: Posição X do painel
            y: Posição Y do painel
            width: Largura do painel
            height: Altura do painel
            style: Estilo visual do painel
            title: Título opcional do painel
            title_font: Fonte para o título
        """
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.style = style or PanelStyle()
        self.title = title
        self.title_font = title_font
        
        self.rect = pygame.Rect(x, y, width, height)
        self.visible = True
        self.alpha = 255
        
        # Cria surfaces para renderização
        self._create_surfaces()
    
    def _create_surfaces(self) -> None:
        """Cria as surfaces de renderização."""
        # Surface principal com alpha
        self.surface = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        
        # Surface da sombra
        shadow_size = (
            self.width + self.style.shadow_blur * 2,
            self.height + self.style.shadow_blur * 2
        )
        self.shadow_surface = pygame.Surface(shadow_size, pygame.SRCALPHA)
    
    def _draw_shadow(self, screen: pygame.Surface) -> None:
        """
        Desenha a sombra do painel.
        
        Args:
            screen: Surface de destino
        """
        if self.style.shadow_color[3] == 0:
            return
        
        self.shadow_surface.fill((0, 0, 0, 0))
        
        # Desenha múltiplos retângulos para simular blur
        for i in range(self.style.shadow_blur):
            alpha = int(self.style.shadow_color[3] * (1 - i / self.style.shadow_blur))
            color = (*self.style.shadow_color[:3], alpha)
            
            shadow_rect = pygame.Rect(
                self.style.shadow_blur - i,
                self.style.shadow_blur - i,
                self.width + i * 2,
                self.height + i * 2
            )
            
            pygame.draw.rect(
                self.shadow_surface,
                color,
                shadow_rect,
                border_radius=self.style.border_radius + i
            )
        
        shadow_pos = (
            self.x + self.style.shadow_offset[0] - self.style.shadow_blur,
            self.y + self.style.shadow_offset[1] - self.style.shadow_blur
        )
        screen.blit(self.shadow_surface, shadow_pos)
    
    def _draw_background(self) -> None:
        """Desenha o fundo do painel."""
        self.surface.fill((0, 0, 0, 0))
        
        # Fundo
        pygame.draw.rect(
            self.surface,
            self.style.background_color,
            (0, 0, self.width, self.height),
            border_radius=self.style.border_radius
        )
        
        # Borda
        if self.style.border_width > 0:
            pygame.draw.rect(
                self.surface,
                self.style.border_color,
                (0, 0, self.width, self.height),
                width=self.style.border_width,
                border_radius=self.style.border_radius
            )
    
    def _draw_title(self) -> None:
        """Desenha o título do painel."""
        if not self.title or not self.title_font:
            return
        
        title_surface = self.title_font.render(self.title, True, (255, 255, 255))
        title_rect = title_surface.get_rect(
            centerx=self.width // 2,
            top=self.style.padding[0]
        )
        self.surface.blit(title_surface, title_rect)
    
    def draw(self, screen: pygame.Surface) -> None:
        """
        Desenha o painel na tela.
        
        Args:
            screen: Surface de destino
        """
        if not self.visible:
            return
        
        # Sombra
        self._draw_shadow(screen)
        
        # Fundo e borda
        self._draw_background()
        
        # Título
        self._draw_title()
        
        # Aplica alpha global
        if self.alpha < 255:
            self.surface.set_alpha(self.alpha)
        
        screen.blit(self.surface, (self.x, self.y))
    
    def get_content_rect(self) -> pygame.Rect:
        """
        Retorna o retângulo da área de conteúdo (sem padding).
        
        Returns:
            Retângulo da área de conteúdo
        """
        padding = self.style.padding
        title_offset = 0
        
        if self.title and self.title_font:
            title_offset = self.title_font.get_height() + 8
        
        return pygame.Rect(
            self.x + padding[3],
            self.y + padding[0] + title_offset,
            self.width - padding[1] - padding[3],
            self.height - padding[0] - padding[2] - title_offset
        )
    
    def set_position(self, x: int, y: int) -> None:
        """
        Define a posição do painel.
        
        Args:
            x: Nova posição X
            y: Nova posição Y
        """
        self.x = x
        self.y = y
        self.rect.x = x
        self.rect.y = y
    
    def set_size(self, width: int, height: int) -> None:
        """
        Define o tamanho do painel.
        
        Args:
            width: Nova largura
            height: Nova altura
        """
        self.width = width
        self.height = height
        self.rect.width = width
        self.rect.height = height
        self._create_surfaces()
    
    def center_on_screen(self, screen_width: int, screen_height: int) -> None:
        """
        Centraliza o painel na tela.
        
        Args:
            screen_width: Largura da tela
            screen_height: Altura da tela
        """
        self.set_position(
            (screen_width - self.width) // 2,
            (screen_height - self.height) // 2
        )
    
    def contains_point(self, x: int, y: int) -> bool:
        """
        Verifica se um ponto está dentro do painel.
        
        Args:
            x: Coordenada X do ponto
            y: Coordenada Y do ponto
            
        Returns:
            True se o ponto está dentro do painel
        """
        return self.rect.collidepoint(x, y)
    
    def fade_in(self, duration_ms: int, current_time: int, start_time: int) -> bool:
        """
        Aplica efeito de fade in.
        
        Args:
            duration_ms: Duração do fade em milissegundos
            current_time: Tempo atual
            start_time: Tempo de início do fade
            
        Returns:
            True se o fade está completo
        """
        elapsed = current_time - start_time
        progress = min(1.0, elapsed / duration_ms)
        self.alpha = int(255 * progress)
        return progress >= 1.0
    
    def fade_out(self, duration_ms: int, current_time: int, start_time: int) -> bool:
        """
        Aplica efeito de fade out.
        
        Args:
            duration_ms: Duração do fade em milissegundos
            current_time: Tempo atual
            start_time: Tempo de início do fade
            
        Returns:
            True se o fade está completo
        """
        elapsed = current_time - start_time
        progress = min(1.0, elapsed / duration_ms)
        self.alpha = int(255 * (1 - progress))
        return progress >= 1.0


class ScrollablePanel(Panel):
    """
    Painel com suporte a scroll para conteúdo maior que a área visível.
    """
    
    def __init__(
        self,
        x: int,
        y: int,
        width: int,
        height: int,
        content_height: int,
        style: Optional[PanelStyle] = None,
        title: Optional[str] = None,
        title_font: Optional[pygame.font.Font] = None,
        scroll_speed: int = 20
    ):
        """
        Inicializa o painel scrollável.
        
        Args:
            x: Posição X
            y: Posição Y
            width: Largura
            height: Altura visível
            content_height: Altura total do conteúdo
            style: Estilo visual
            title: Título do painel
            title_font: Fonte do título
            scroll_speed: Velocidade do scroll em pixels
        """
        super().__init__(x, y, width, height, style, title, title_font)
        
        self.content_height = content_height
        self.scroll_speed = scroll_speed
        self.scroll_y = 0
        self.max_scroll = max(0, content_height - self.get_content_rect().height)
        
        # Surface do conteúdo
        self.content_surface = pygame.Surface(
            (self.width - self.style.padding[1] - self.style.padding[3], content_height),
            pygame.SRCALPHA
        )
        
        # Scrollbar
        self.scrollbar_width = 8
        self.scrollbar_color = (100, 100, 120, 200)
        self.scrollbar_hover_color = (130, 130, 150, 255)
        self.scrollbar_dragging = False
        self.scrollbar_hovered = False
    
    def handle_event(self, event: pygame.event.Event) -> bool:
        """
        Processa eventos do painel.
        
        Args:
            event: Evento do pygame
            
        Returns:
            True se o evento foi consumido
        """
        if not self.visible:
            return False
        
        if event.type == pygame.MOUSEWHEEL:
            if self.contains_point(*pygame.mouse.get_pos()):
                self.scroll_y = max(0, min(
                    self.max_scroll,
                    self.scroll_y - event.y * self.scroll_speed
                ))
                return True
        
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                scrollbar_rect = self._get_scrollbar_rect()
                if scrollbar_rect and scrollbar_rect.collidepoint(event.pos):
                    self.scrollbar_dragging = True
                    return True
        
        elif event.type == pygame.MOUSEBUTTONUP:
            if event.button == 1:
                self.scrollbar_dragging = False
        
        elif event.type == pygame.MOUSEMOTION:
            if self.scrollbar_dragging:
                content_rect = self.get_content_rect()
                relative_y = event.pos[1] - content_rect.y
                scroll_ratio = relative_y / content_rect.height
                self.scroll_y = int(scroll_ratio * self.max_scroll)
                self.scroll_y = max(0, min(self.max_scroll, self.scroll_y))
                return True
            
            scrollbar_rect = self._get_scrollbar_rect()
            self.scrollbar_hovered = scrollbar_rect and scrollbar_rect.collidepoint(event.pos)
        
        return False
    
    def _get_scrollbar_rect(self) -> Optional[pygame.Rect]:
        """
        Calcula o retângulo da scrollbar.
        
        Returns:
            Retângulo da scrollbar ou None se não necessário
        """
        if self.max_scroll <= 0:
            return None
        
        content_rect = self.get_content_rect()
        scrollbar_height = max(30, int(
            (content_rect.height / self.content_height) * content_rect.height
        ))
        
        scroll_ratio = self.scroll_y / self.max_scroll if self.max_scroll > 0 else 0
        scrollbar_y = content_rect.y + int(
            scroll_ratio * (content_rect.height - scrollbar_height)
        )
        
        return pygame.Rect(
            content_rect.right - self.scrollbar_width - 2,
            scrollbar_y,
            self.scrollbar_width,
            scrollbar_height
        )
    
    def draw(self, screen: pygame.Surface) -> None:
        """
        Desenha o painel com scroll.
        
        Args:
            screen: Surface de destino
        """
        if not self.visible:
            return
        
        # Desenha o painel base
        super().draw(screen)
        
        # Desenha o conteúdo com clip
        content_rect = self.get_content_rect()
        
        # Cria uma surface de clip para o conteúdo
        clip_surface = pygame.Surface(
            (content_rect.width, content_rect.height),
            pygame.SRCALPHA
        )
        
        # Copia a parte visível do conteúdo
        clip_surface.blit(
            self.content_surface,
            (0, -self.scroll_y)
        )
        
        screen.blit(clip_surface, (content_rect.x, content_rect.y))
        
        # Desenha a scrollbar
        scrollbar_rect = self._get_scrollbar_rect()
        if scrollbar_rect:
            color = self.scrollbar_hover_color if (
                self.scrollbar_hovered or self.scrollbar_dragging
            ) else self.scrollbar_color
            pygame.draw.rect(screen, color, scrollbar_rect, border_radius=4)
    
    def set_content_height(self, height: int) -> None:
        """
        Define a altura do conteúdo.
        
        Args:
            height: Nova altura do conteúdo
        """
        self.content_height = height
        self.max_scroll = max(0, height - self.get_content_rect().height)
        self.scroll_y = min(self.scroll_y, self.max_scroll)
        
        self.content_surface = pygame.Surface(
            (self.width - self.style.padding[1] - self.style.padding[3], height),
            pygame.SRCALPHA
        )
    
    def scroll_to_top(self) -> None:
        """Rola para o topo do conteúdo."""
        self.scroll_y = 0
    
    def scroll_to_bottom(self) -> None:
        """Rola para o final do conteúdo."""
        self.scroll_y = self.max_scroll
