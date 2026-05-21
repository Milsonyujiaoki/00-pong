"""
Tela de login e registro.

Permite que o usuário faça login ou crie uma conta.
"""

from typing import Optional, Dict, Any
from enum import Enum, auto
import pygame

from client.screens.base_screen import BaseScreen
from client.ui.button import Button, ButtonStyle
from client.ui.text_input import TextInput
from client.ui.panel import Panel, PanelStyle


class LoginMode(Enum):
    """Modo atual da tela."""
    LOGIN = auto()
    REGISTER = auto()


class LoginScreen(BaseScreen):
    """
    Tela de login e registro do jogo.
    
    Permite autenticação com nickname e senha.
    """
    
    def __init__(self, app):
        """
        Inicializa a tela de login.
        
        Args:
            app: Referência à aplicação principal
        """
        super().__init__(app)
        
        self.mode = LoginMode.LOGIN
        self.loading = False
        self.error_message = ""
        self.success_message = ""
        
        # Inputs e botões serão criados em initialize()
        self.nickname_input: Optional[TextInput] = None
        self.password_input: Optional[TextInput] = None
        self.confirm_password_input: Optional[TextInput] = None
        self.submit_button: Optional[Button] = None
        self.toggle_button: Optional[Button] = None
        self.panel: Optional[Panel] = None
    
    def initialize(self) -> None:
        """Inicializa os elementos da tela."""
        super().initialize()
        
        # Painel central
        panel_width = 400
        panel_height = 350
        
        panel_style = PanelStyle(
            background_color=(25, 25, 35, 240),
            border_color=(60, 100, 150, 255),
            border_width=2,
            border_radius=16,
            padding=(30, 30, 30, 30)
        )
        
        self.panel = Panel(
            (self.screen_width - panel_width) // 2,
            (self.screen_height - panel_height) // 2,
            panel_width,
            panel_height,
            style=panel_style
        )
        
        # Posições relativas ao painel
        content_x = self.panel.x + 30
        content_width = panel_width - 60
        input_height = 45
        
        # Input de nickname
        self.nickname_input = TextInput(
            content_x,
            self.panel.y + 80,
            content_width,
            input_height,
            font=self.font_body,
            placeholder="Nickname",
            max_length=20
        )
        
        # Input de senha
        self.password_input = TextInput(
            content_x,
            self.panel.y + 140,
            content_width,
            input_height,
            font=self.font_body,
            placeholder="Senha",
            is_password=True,
            max_length=50
        )
        
        # Input de confirmação de senha (só para registro)
        self.confirm_password_input = TextInput(
            content_x,
            self.panel.y + 200,
            content_width,
            input_height,
            font=self.font_body,
            placeholder="Confirmar Senha",
            is_password=True,
            max_length=50
        )
        
        # Estilo dos botões
        primary_style = ButtonStyle(
            background_color=(60, 130, 200, 255),
            hover_color=(80, 150, 220, 255),
            press_color=(50, 110, 180, 255),
            text_color=(255, 255, 255),
            border_radius=8
        )
        
        link_style = ButtonStyle(
            background_color=(0, 0, 0, 0),
            hover_color=(40, 40, 60, 255),
            text_color=(150, 180, 220),
            border_radius=4
        )
        
        # Botão de submit
        self.submit_button = Button(
            content_x,
            self.panel.y + 260,
            content_width,
            45,
            text="Entrar",
            font=self.font_body,
            on_click=self._on_submit,
            style=primary_style
        )
        
        # Botão para alternar entre login e registro
        self.toggle_button = Button(
            content_x,
            self.panel.y + 310,
            content_width,
            30,
            text="Não tem conta? Registre-se",
            font=self.font_small,
            on_click=self._on_toggle_mode,
            style=link_style
        )
        
        # Registra handlers de mensagens
        self.app.network.register_handler("auth_success", self._on_auth_success)
        self.app.network.register_handler("auth_error", self._on_auth_error)
        self.app.network.register_handler("register_success", self._on_register_success)
        self.app.network.register_handler("register_error", self._on_register_error)
    
    def on_enter(self, data: Optional[Dict[str, Any]] = None) -> None:
        """
        Chamado ao entrar na tela.
        
        Args:
            data: Dados opcionais
        """
        self.mode = LoginMode.LOGIN
        self.loading = False
        self.error_message = ""
        self.success_message = ""
        
        # Limpa inputs
        if self.nickname_input:
            self.nickname_input.text = ""
        if self.password_input:
            self.password_input.text = ""
        if self.confirm_password_input:
            self.confirm_password_input.text = ""
        
        self._update_ui_for_mode()
        
        # Foca no primeiro input
        if self.nickname_input:
            self.nickname_input.focused = True
    
    def _update_ui_for_mode(self) -> None:
        """Atualiza a UI baseado no modo atual."""
        if self.mode == LoginMode.LOGIN:
            self.submit_button.text = "Entrar"
            self.toggle_button.text = "Não tem conta? Registre-se"
            self.confirm_password_input.visible = False
            
            # Ajusta posições para login
            self.submit_button.y = self.panel.y + 200
            self.submit_button.rect.y = self.submit_button.y
            self.toggle_button.y = self.panel.y + 250
            self.toggle_button.rect.y = self.toggle_button.y
        else:
            self.submit_button.text = "Criar Conta"
            self.toggle_button.text = "Já tem conta? Faça login"
            self.confirm_password_input.visible = True
            
            # Ajusta posições para registro
            self.submit_button.y = self.panel.y + 260
            self.submit_button.rect.y = self.submit_button.y
            self.toggle_button.y = self.panel.y + 310
            self.toggle_button.rect.y = self.toggle_button.y
    
    def _on_toggle_mode(self) -> None:
        """Alterna entre modo login e registro."""
        self.play_sound("click")
        
        if self.mode == LoginMode.LOGIN:
            self.mode = LoginMode.REGISTER
        else:
            self.mode = LoginMode.LOGIN
        
        self.error_message = ""
        self.success_message = ""
        self._update_ui_for_mode()
    
    def _on_submit(self) -> None:
        """Handler do botão de submit."""
        if self.loading:
            return
        
        self.play_sound("click")
        
        nickname = self.nickname_input.text.strip()
        password = self.password_input.text
        
        # Validação básica
        if not nickname:
            self.error_message = "Digite seu nickname"
            return
        
        if len(nickname) < 3:
            self.error_message = "Nickname deve ter pelo menos 3 caracteres"
            return
        
        if not password:
            self.error_message = "Digite sua senha"
            return
        
        if len(password) < 6:
            self.error_message = "Senha deve ter pelo menos 6 caracteres"
            return
        
        if self.mode == LoginMode.REGISTER:
            confirm = self.confirm_password_input.text
            if password != confirm:
                self.error_message = "As senhas não coincidem"
                return
        
        # Verifica conexão
        if not self.app.network.is_connected():
            self.error_message = "Sem conexão com o servidor"
            return
        
        self.loading = True
        self.error_message = ""
        
        if self.mode == LoginMode.LOGIN:
            self.app.network.send_auth(nickname, password)
        else:
            self.app.network.send_register(nickname, password)
    
    def _on_auth_success(self, data: Dict[str, Any]) -> None:
        """
        Handler de sucesso de autenticação.
        
        Args:
            data: Dados da resposta
        """
        self.loading = False
        self.play_sound("success")
        self.goto("menu")
    
    def _on_auth_error(self, data: Dict[str, Any]) -> None:
        """
        Handler de erro de autenticação.
        
        Args:
            data: Dados da resposta
        """
        self.loading = False
        self.error_message = data.get("message", "Erro de autenticação")
        self.play_sound("error")
    
    def _on_register_success(self, data: Dict[str, Any]) -> None:
        """
        Handler de sucesso de registro.
        
        Args:
            data: Dados da resposta
        """
        self.loading = False
        self.success_message = "Conta criada! Faça login."
        self.mode = LoginMode.LOGIN
        self._update_ui_for_mode()
        self.play_sound("success")
    
    def _on_register_error(self, data: Dict[str, Any]) -> None:
        """
        Handler de erro de registro.
        
        Args:
            data: Dados da resposta
        """
        self.loading = False
        self.error_message = data.get("message", "Erro ao criar conta")
        self.play_sound("error")
    
    def handle_event(self, event: pygame.event.Event) -> bool:
        """
        Processa eventos.
        
        Args:
            event: Evento do pygame
            
        Returns:
            True se consumido
        """
        if self.loading:
            return True
        
        # Tab para navegar entre inputs
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_TAB:
                if self.nickname_input.focused:
                    self.nickname_input.focused = False
                    self.password_input.focused = True
                elif self.password_input.focused:
                    self.password_input.focused = False
                    if self.mode == LoginMode.REGISTER:
                        self.confirm_password_input.focused = True
                    else:
                        self.nickname_input.focused = True
                elif self.confirm_password_input.focused:
                    self.confirm_password_input.focused = False
                    self.nickname_input.focused = True
                return True
            
            # Enter para submit
            if event.key == pygame.K_RETURN:
                self._on_submit()
                return True
        
        # Inputs
        if self.nickname_input.handle_event(event):
            return True
        if self.password_input.handle_event(event):
            return True
        if self.mode == LoginMode.REGISTER:
            if self.confirm_password_input.handle_event(event):
                return True
        
        # Botões
        if self.submit_button.handle_event(event):
            return True
        if self.toggle_button.handle_event(event):
            return True
        
        return False
    
    def update(self, dt: float) -> None:
        """
        Atualiza a lógica da tela.
        
        Args:
            dt: Delta time em segundos
        """
        self.update_transition(dt)
        
        # Atualiza inputs
        self.nickname_input.update(dt)
        self.password_input.update(dt)
        self.confirm_password_input.update(dt)
        
        # Atualiza botões
        self.submit_button.update(dt)
        self.toggle_button.update(dt)
    
    def draw(self, screen: pygame.Surface) -> None:
        """
        Desenha a tela.
        
        Args:
            screen: Surface de destino
        """
        # Fundo
        self.draw_background(screen)
        
        # Título do jogo no topo
        title_surface = self.font_title.render("PONG", True, (255, 255, 255))
        title_rect = title_surface.get_rect(
            centerx=self.screen_width // 2,
            top=50
        )
        screen.blit(title_surface, title_rect)
        
        # Painel
        self.panel.draw(screen)
        
        # Título do formulário
        if self.mode == LoginMode.LOGIN:
            form_title = "Entrar"
        else:
            form_title = "Criar Conta"
        
        form_title_surface = self.font_subtitle.render(form_title, True, (255, 255, 255))
        form_title_rect = form_title_surface.get_rect(
            centerx=self.panel.x + self.panel.width // 2,
            top=self.panel.y + 25
        )
        screen.blit(form_title_surface, form_title_rect)
        
        # Inputs
        self.nickname_input.draw(screen)
        self.password_input.draw(screen)
        
        if self.mode == LoginMode.REGISTER:
            self.confirm_password_input.draw(screen)
        
        # Botões
        self.submit_button.draw(screen)
        self.toggle_button.draw(screen)
        
        # Mensagens de erro/sucesso
        if self.error_message:
            error_surface = self.font_small.render(self.error_message, True, (255, 100, 100))
            error_rect = error_surface.get_rect(
                centerx=self.panel.x + self.panel.width // 2,
                bottom=self.submit_button.y - 10
            )
            screen.blit(error_surface, error_rect)
        
        if self.success_message:
            success_surface = self.font_small.render(self.success_message, True, (100, 255, 100))
            success_rect = success_surface.get_rect(
                centerx=self.panel.x + self.panel.width // 2,
                bottom=self.submit_button.y - 10
            )
            screen.blit(success_surface, success_rect)
        
        # Loading
        if self.loading:
            self.show_loading(screen, "Autenticando...")
        
        # Transição
        self.draw_transition_overlay(screen)
