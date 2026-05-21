"""
Sistema de modais/diálogos para o cliente.

Inclui modais de confirmação, alerta e entrada de dados.
"""

from dataclasses import dataclass
from typing import Optional, Callable, List, Tuple
from enum import Enum, auto
import pygame

from client.ui.button import Button, ButtonStyle
from client.ui.panel import Panel, PanelStyle
from client.ui.text_input import TextInput


class ModalType(Enum):
    """Tipos de modal disponíveis."""
    INFO = auto()
    WARNING = auto()
    ERROR = auto()
    CONFIRM = auto()
    INPUT = auto()
    CUSTOM = auto()


class ModalResult(Enum):
    """Resultados possíveis de um modal."""
    NONE = auto()
    OK = auto()
    CANCEL = auto()
    YES = auto()
    NO = auto()


@dataclass
class ModalStyle:
    """
    Estilo visual do modal.
    
    Attributes:
        overlay_color: Cor do overlay de fundo
        panel_style: Estilo do painel do modal
        title_color: Cor do título
        message_color: Cor da mensagem
        button_spacing: Espaçamento entre botões
    """
    overlay_color: Tuple[int, int, int, int] = (0, 0, 0, 180)
    panel_style: Optional[PanelStyle] = None
    title_color: Tuple[int, int, int] = (255, 255, 255)
    message_color: Tuple[int, int, int] = (200, 200, 200)
    button_spacing: int = 16


class Modal:
    """
    Modal/diálogo genérico.
    
    Exemplo:
        modal = Modal(
            screen_width, screen_height,
            title="Confirmar",
            message="Deseja sair?",
            modal_type=ModalType.CONFIRM
        )
        result = modal.show()
    """
    
    # Cores padrão por tipo de modal
    TYPE_COLORS = {
        ModalType.INFO: (70, 130, 180),      # Azul
        ModalType.WARNING: (255, 165, 0),     # Laranja
        ModalType.ERROR: (220, 53, 69),       # Vermelho
        ModalType.CONFIRM: (70, 130, 180),    # Azul
        ModalType.INPUT: (70, 130, 180),      # Azul
        ModalType.CUSTOM: (100, 100, 100),    # Cinza
    }
    
    def __init__(
        self,
        screen_width: int,
        screen_height: int,
        title: str,
        message: str = "",
        modal_type: ModalType = ModalType.INFO,
        style: Optional[ModalStyle] = None,
        width: int = 400,
        height: int = 200,
        title_font: Optional[pygame.font.Font] = None,
        message_font: Optional[pygame.font.Font] = None,
        button_font: Optional[pygame.font.Font] = None,
        on_close: Optional[Callable[[ModalResult], None]] = None,
        input_placeholder: str = "",
        input_password: bool = False
    ):
        """
        Inicializa o modal.
        
        Args:
            screen_width: Largura da tela
            screen_height: Altura da tela
            title: Título do modal
            message: Mensagem do modal
            modal_type: Tipo do modal
            style: Estilo visual
            width: Largura do modal
            height: Altura do modal
            title_font: Fonte do título
            message_font: Fonte da mensagem
            button_font: Fonte dos botões
            on_close: Callback chamado ao fechar
            input_placeholder: Placeholder para modal de input
            input_password: Se o input é senha
        """
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.title = title
        self.message = message
        self.modal_type = modal_type
        self.style = style or ModalStyle()
        self.on_close = on_close
        
        # Fontes
        self.title_font = title_font or pygame.font.Font(None, 32)
        self.message_font = message_font or pygame.font.Font(None, 24)
        self.button_font = button_font or pygame.font.Font(None, 24)
        
        # Estado
        self.visible = False
        self.result = ModalResult.NONE
        self.input_value = ""
        
        # Calcula dimensões
        self.width = width
        self.height = height
        self.x = (screen_width - width) // 2
        self.y = (screen_height - height) // 2
        
        # Cria o painel
        panel_style = self.style.panel_style or PanelStyle(
            background_color=(30, 30, 40, 250),
            border_color=(*self.TYPE_COLORS[modal_type], 255),
            border_width=2,
            border_radius=12
        )
        
        self.panel = Panel(
            self.x, self.y, width, height,
            style=panel_style,
            title=title,
            title_font=self.title_font
        )
        
        # Surface do overlay
        self.overlay = pygame.Surface((screen_width, screen_height), pygame.SRCALPHA)
        self.overlay.fill(self.style.overlay_color)
        
        # Cria botões e input baseado no tipo
        self.buttons: List[Button] = []
        self.text_input: Optional[TextInput] = None
        self._create_controls(input_placeholder, input_password)
        
        # Animação
        self.animation_progress = 0.0
        self.animation_speed = 0.1
    
    def _create_controls(self, input_placeholder: str, input_password: bool) -> None:
        """
        Cria os controles do modal baseado no tipo.
        
        Args:
            input_placeholder: Placeholder do input
            input_password: Se é campo de senha
        """
        button_y = self.y + self.height - 50
        button_height = 36
        
        if self.modal_type == ModalType.INFO:
            self._add_button("OK", ModalResult.OK, button_y, button_height)
        
        elif self.modal_type == ModalType.WARNING:
            self._add_button("OK", ModalResult.OK, button_y, button_height)
        
        elif self.modal_type == ModalType.ERROR:
            self._add_button("Fechar", ModalResult.OK, button_y, button_height)
        
        elif self.modal_type == ModalType.CONFIRM:
            self._add_button_pair(
                "Sim", ModalResult.YES,
                "Não", ModalResult.NO,
                button_y, button_height
            )
        
        elif self.modal_type == ModalType.INPUT:
            # Campo de entrada
            input_y = self.y + 90
            input_width = self.width - 60
            
            self.text_input = TextInput(
                self.x + 30,
                input_y,
                input_width,
                40,
                font=self.message_font,
                placeholder=input_placeholder,
                is_password=input_password
            )
            
            self._add_button_pair(
                "Confirmar", ModalResult.OK,
                "Cancelar", ModalResult.CANCEL,
                button_y, button_height
            )
    
    def _add_button(
        self,
        text: str,
        result: ModalResult,
        y: int,
        height: int
    ) -> None:
        """
        Adiciona um botão centralizado.
        
        Args:
            text: Texto do botão
            result: Resultado ao clicar
            y: Posição Y
            height: Altura do botão
        """
        button_width = 120
        button_x = self.x + (self.width - button_width) // 2
        
        def on_click():
            self._close(result)
        
        button = Button(
            button_x, y, button_width, height,
            text=text,
            font=self.button_font,
            on_click=on_click
        )
        self.buttons.append(button)
    
    def _add_button_pair(
        self,
        text1: str,
        result1: ModalResult,
        text2: str,
        result2: ModalResult,
        y: int,
        height: int
    ) -> None:
        """
        Adiciona um par de botões.
        
        Args:
            text1: Texto do primeiro botão
            result1: Resultado do primeiro botão
            text2: Texto do segundo botão
            result2: Resultado do segundo botão
            y: Posição Y
            height: Altura dos botões
        """
        button_width = 120
        spacing = self.style.button_spacing
        total_width = button_width * 2 + spacing
        start_x = self.x + (self.width - total_width) // 2
        
        def on_click1():
            self._close(result1)
        
        def on_click2():
            self._close(result2)
        
        # Botão primário
        button1 = Button(
            start_x, y, button_width, height,
            text=text1,
            font=self.button_font,
            on_click=on_click1
        )
        
        # Botão secundário
        secondary_style = ButtonStyle(
            background_color=(60, 60, 70, 255),
            hover_color=(80, 80, 90, 255),
            text_color=(200, 200, 200)
        )
        
        button2 = Button(
            start_x + button_width + spacing, y, button_width, height,
            text=text2,
            font=self.button_font,
            on_click=on_click2,
            style=secondary_style
        )
        
        self.buttons.extend([button1, button2])
    
    def _close(self, result: ModalResult) -> None:
        """
        Fecha o modal com um resultado.
        
        Args:
            result: Resultado do modal
        """
        self.result = result
        self.visible = False
        
        if self.text_input:
            self.input_value = self.text_input.text
        
        if self.on_close:
            self.on_close(result)
    
    def show(self) -> None:
        """Mostra o modal."""
        self.visible = True
        self.result = ModalResult.NONE
        self.animation_progress = 0.0
        
        if self.text_input:
            self.text_input.text = ""
            self.text_input.focused = True
    
    def hide(self) -> None:
        """Esconde o modal."""
        self._close(ModalResult.CANCEL)
    
    def handle_event(self, event: pygame.event.Event) -> bool:
        """
        Processa eventos do modal.
        
        Args:
            event: Evento do pygame
            
        Returns:
            True se o evento foi consumido
        """
        if not self.visible:
            return False
        
        # Tecla ESC fecha o modal
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self._close(ModalResult.CANCEL)
                return True
            
            # Enter confirma
            if event.key == pygame.K_RETURN:
                if self.modal_type == ModalType.CONFIRM:
                    self._close(ModalResult.YES)
                else:
                    self._close(ModalResult.OK)
                return True
        
        # Input de texto
        if self.text_input:
            if self.text_input.handle_event(event):
                return True
        
        # Botões
        for button in self.buttons:
            if button.handle_event(event):
                return True
        
        # Consome todos os eventos quando visível
        return True
    
    def update(self, dt: float) -> None:
        """
        Atualiza o modal.
        
        Args:
            dt: Delta time em segundos
        """
        if not self.visible:
            return
        
        # Animação de entrada
        if self.animation_progress < 1.0:
            self.animation_progress = min(1.0, self.animation_progress + self.animation_speed)
        
        # Atualiza input
        if self.text_input:
            self.text_input.update(dt)
        
        # Atualiza botões
        for button in self.buttons:
            button.update(dt)
    
    def draw(self, screen: pygame.Surface) -> None:
        """
        Desenha o modal.
        
        Args:
            screen: Surface de destino
        """
        if not self.visible:
            return
        
        # Overlay com fade
        overlay_alpha = int(self.style.overlay_color[3] * self.animation_progress)
        overlay = self.overlay.copy()
        overlay.set_alpha(overlay_alpha)
        screen.blit(overlay, (0, 0))
        
        # Escala e posição com animação
        scale = 0.8 + 0.2 * self.animation_progress
        
        if self.animation_progress < 1.0:
            # Cria surface temporária para animação
            temp_surface = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            
            # Desenha painel no temp
            temp_panel = Panel(
                0, 0, self.width, self.height,
                style=self.panel.style,
                title=self.title,
                title_font=self.title_font
            )
            temp_panel.draw(temp_surface)
            
            # Escala
            scaled_size = (int(self.width * scale), int(self.height * scale))
            scaled_surface = pygame.transform.smoothscale(temp_surface, scaled_size)
            
            # Centraliza
            pos_x = self.x + (self.width - scaled_size[0]) // 2
            pos_y = self.y + (self.height - scaled_size[1]) // 2
            
            scaled_surface.set_alpha(int(255 * self.animation_progress))
            screen.blit(scaled_surface, (pos_x, pos_y))
        else:
            # Desenha painel
            self.panel.draw(screen)
            
            # Desenha mensagem
            if self.message:
                message_y = self.y + 60
                if self.modal_type == ModalType.INPUT:
                    message_y = self.y + 55
                
                message_surface = self.message_font.render(
                    self.message,
                    True,
                    self.style.message_color
                )
                message_rect = message_surface.get_rect(
                    centerx=self.x + self.width // 2,
                    top=message_y
                )
                screen.blit(message_surface, message_rect)
            
            # Desenha input
            if self.text_input:
                self.text_input.draw(screen)
            
            # Desenha botões
            for button in self.buttons:
                button.draw(screen)


class ModalManager:
    """
    Gerenciador de modais para permitir múltiplos modais empilhados.
    """
    
    def __init__(self):
        """Inicializa o gerenciador."""
        self.modals: List[Modal] = []
    
    def push(self, modal: Modal) -> None:
        """
        Adiciona um modal à pilha.
        
        Args:
            modal: Modal a adicionar
        """
        modal.show()
        self.modals.append(modal)
    
    def pop(self) -> Optional[Modal]:
        """
        Remove o modal do topo da pilha.
        
        Returns:
            Modal removido ou None
        """
        if self.modals:
            modal = self.modals.pop()
            modal.hide()
            return modal
        return None
    
    def handle_event(self, event: pygame.event.Event) -> bool:
        """
        Processa eventos no modal do topo.
        
        Args:
            event: Evento do pygame
            
        Returns:
            True se um evento foi consumido
        """
        if self.modals:
            return self.modals[-1].handle_event(event)
        return False
    
    def update(self, dt: float) -> None:
        """
        Atualiza todos os modais.
        
        Args:
            dt: Delta time em segundos
        """
        # Remove modais fechados
        self.modals = [m for m in self.modals if m.visible]
        
        for modal in self.modals:
            modal.update(dt)
    
    def draw(self, screen: pygame.Surface) -> None:
        """
        Desenha todos os modais.
        
        Args:
            screen: Surface de destino
        """
        for modal in self.modals:
            modal.draw(screen)
    
    def has_modal(self) -> bool:
        """
        Verifica se há algum modal aberto.
        
        Returns:
            True se há modais abertos
        """
        return len(self.modals) > 0
    
    def clear(self) -> None:
        """Remove todos os modais."""
        for modal in self.modals:
            modal.hide()
        self.modals.clear()


def show_info(
    screen_width: int,
    screen_height: int,
    title: str,
    message: str,
    **kwargs
) -> Modal:
    """
    Cria e mostra um modal de informação.
    
    Args:
        screen_width: Largura da tela
        screen_height: Altura da tela
        title: Título do modal
        message: Mensagem
        **kwargs: Argumentos adicionais para o Modal
        
    Returns:
        Modal criado
    """
    modal = Modal(
        screen_width, screen_height,
        title, message,
        modal_type=ModalType.INFO,
        **kwargs
    )
    modal.show()
    return modal


def show_error(
    screen_width: int,
    screen_height: int,
    title: str,
    message: str,
    **kwargs
) -> Modal:
    """
    Cria e mostra um modal de erro.
    
    Args:
        screen_width: Largura da tela
        screen_height: Altura da tela
        title: Título do modal
        message: Mensagem
        **kwargs: Argumentos adicionais para o Modal
        
    Returns:
        Modal criado
    """
    modal = Modal(
        screen_width, screen_height,
        title, message,
        modal_type=ModalType.ERROR,
        **kwargs
    )
    modal.show()
    return modal


def show_confirm(
    screen_width: int,
    screen_height: int,
    title: str,
    message: str,
    on_confirm: Optional[Callable[[], None]] = None,
    on_cancel: Optional[Callable[[], None]] = None,
    **kwargs
) -> Modal:
    """
    Cria e mostra um modal de confirmação.
    
    Args:
        screen_width: Largura da tela
        screen_height: Altura da tela
        title: Título do modal
        message: Mensagem
        on_confirm: Callback se confirmado
        on_cancel: Callback se cancelado
        **kwargs: Argumentos adicionais para o Modal
        
    Returns:
        Modal criado
    """
    def on_close(result: ModalResult):
        if result == ModalResult.YES and on_confirm:
            on_confirm()
        elif result in (ModalResult.NO, ModalResult.CANCEL) and on_cancel:
            on_cancel()
    
    modal = Modal(
        screen_width, screen_height,
        title, message,
        modal_type=ModalType.CONFIRM,
        on_close=on_close,
        **kwargs
    )
    modal.show()
    return modal
