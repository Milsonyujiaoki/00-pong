"""
Gerenciador de áudio do jogo.

Controla músicas de fundo e efeitos sonoros.
"""

import os
from typing import Optional, Dict
from dataclasses import dataclass
import pygame


@dataclass
class AudioSettings:
    """
    Configurações de áudio.
    
    Attributes:
        master_volume: Volume principal (0.0 - 1.0)
        music_volume: Volume da música (0.0 - 1.0)
        sfx_volume: Volume dos efeitos (0.0 - 1.0)
        muted: Se está mutado
    """
    master_volume: float = 0.8
    music_volume: float = 0.5
    sfx_volume: float = 0.7
    muted: bool = False


class AudioManager:
    """
    Gerenciador de áudio do jogo.
    
    Carrega e reproduz músicas e efeitos sonoros.
    Suporta controle de volume independente para música e SFX.
    """
    
    # Mapeamento de nomes de áudio para arquivos
    MUSIC_FILES = {
        "menu": "menu_theme.ogg",
        "game": "game_intense.ogg",
        "victory": "victory.ogg",
        "defeat": "defeat.ogg",
        "tournament": "tournament.ogg"
    }
    
    SFX_FILES = {
        "click": "click.wav",
        "paddle_hit": "paddle_hit.wav",
        "wall_hit": "wall_hit.wav",
        "goal": "goal.wav",
        "countdown": "countdown.wav",
        "ready": "ready.wav",
        "success": "success.wav",
        "error": "error.wav",
        "notification": "notification.wav",
        "player_join": "player_join.wav",
        "player_leave": "player_leave.wav",
        "game_start": "game_start.wav",
        "powerup": "powerup.wav",
        "chat": "chat.wav"
    }
    
    def __init__(self, assets_path: str = "client/assets/sounds"):
        """
        Inicializa o gerenciador de áudio.
        
        Args:
            assets_path: Caminho para os arquivos de áudio
        """
        self.assets_path = assets_path
        self.settings = AudioSettings()
        
        # Caches de áudio carregado
        self.music_loaded: Dict[str, str] = {}
        self.sfx_loaded: Dict[str, pygame.mixer.Sound] = {}
        
        # Estado
        self.current_music: Optional[str] = None
        self.initialized = False
        
        # Fila de sons para evitar sobreposição
        self.sound_queue: list = []
        self.max_simultaneous_sounds = 8
    
    def initialize(self) -> bool:
        """
        Inicializa o sistema de áudio.
        
        Returns:
            True se inicializado com sucesso
        """
        try:
            pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            pygame.mixer.set_num_channels(16)
            self.initialized = True
            
            # Carrega todos os efeitos sonoros
            self._preload_sfx()
            
            return True
        except Exception as e:
            print(f"Erro ao inicializar áudio: {e}")
            self.initialized = False
            return False
    
    def _preload_sfx(self) -> None:
        """Pré-carrega todos os efeitos sonoros."""
        for name, filename in self.SFX_FILES.items():
            self.load_sfx(name, filename)
    
    def load_sfx(self, name: str, filename: str) -> bool:
        """
        Carrega um efeito sonoro.
        
        Args:
            name: Nome identificador do som
            filename: Nome do arquivo
            
        Returns:
            True se carregado com sucesso
        """
        if not self.initialized:
            return False
        
        filepath = os.path.join(self.assets_path, "sfx", filename)
        
        if not os.path.exists(filepath):
            # Cria um som silencioso como fallback
            # Em produção, os arquivos reais devem existir
            return False
        
        try:
            sound = pygame.mixer.Sound(filepath)
            self.sfx_loaded[name] = sound
            return True
        except Exception as e:
            print(f"Erro ao carregar SFX {name}: {e}")
            return False
    
    def play_sfx(
        self,
        name: str,
        volume_modifier: float = 1.0,
        pitch_variation: float = 0.0
    ) -> None:
        """
        Reproduz um efeito sonoro.
        
        Args:
            name: Nome do efeito
            volume_modifier: Modificador de volume (0.0 - 2.0)
            pitch_variation: Variação de pitch (-0.5 a 0.5)
        """
        if not self.initialized or self.settings.muted:
            return
        
        if name not in self.sfx_loaded:
            return
        
        sound = self.sfx_loaded[name]
        
        # Calcula volume final
        final_volume = (
            self.settings.master_volume *
            self.settings.sfx_volume *
            volume_modifier
        )
        final_volume = max(0.0, min(1.0, final_volume))
        
        sound.set_volume(final_volume)
        
        # Reproduz o som
        channel = sound.play()
        
        # Aplica variação de pitch se suportado
        # Nota: pygame não suporta pitch nativamente,
        # mas podemos usar diferentes samples para simular
    
    def play_paddle_hit(self, ball_speed: float) -> None:
        """
        Reproduz som de colisão com raquete com pitch variável.
        
        Args:
            ball_speed: Velocidade da bola (afeta o pitch)
        """
        # Normaliza velocidade para variação de pitch
        pitch_variation = (ball_speed - 7.0) / 15.0 * 0.3
        self.play_sfx("paddle_hit", pitch_variation=pitch_variation)
    
    def play_music(self, name: str, loops: int = -1, fade_ms: int = 1000) -> None:
        """
        Reproduz uma música de fundo.
        
        Args:
            name: Nome da música
            loops: Número de repetições (-1 = infinito)
            fade_ms: Tempo de fade in em ms
        """
        if not self.initialized or self.settings.muted:
            return
        
        if name not in self.MUSIC_FILES:
            return
        
        # Se já está tocando essa música, ignora
        if self.current_music == name and pygame.mixer.music.get_busy():
            return
        
        filename = self.MUSIC_FILES[name]
        filepath = os.path.join(self.assets_path, "music", filename)
        
        if not os.path.exists(filepath):
            return
        
        try:
            # Fade out da música atual
            if pygame.mixer.music.get_busy():
                pygame.mixer.music.fadeout(fade_ms // 2)
                pygame.time.wait(fade_ms // 2)
            
            pygame.mixer.music.load(filepath)
            pygame.mixer.music.set_volume(
                self.settings.master_volume * self.settings.music_volume
            )
            pygame.mixer.music.play(loops, fade_ms=fade_ms)
            
            self.current_music = name
        except Exception as e:
            print(f"Erro ao reproduzir música {name}: {e}")
    
    def stop_music(self, fade_ms: int = 500) -> None:
        """
        Para a música atual.
        
        Args:
            fade_ms: Tempo de fade out em ms
        """
        if not self.initialized:
            return
        
        pygame.mixer.music.fadeout(fade_ms)
        self.current_music = None
    
    def pause_music(self) -> None:
        """Pausa a música atual."""
        if self.initialized:
            pygame.mixer.music.pause()
    
    def unpause_music(self) -> None:
        """Retoma a música pausada."""
        if self.initialized:
            pygame.mixer.music.unpause()
    
    def set_master_volume(self, volume: float) -> None:
        """
        Define o volume principal.
        
        Args:
            volume: Volume (0.0 - 1.0)
        """
        self.settings.master_volume = max(0.0, min(1.0, volume))
        self._update_music_volume()
    
    def set_music_volume(self, volume: float) -> None:
        """
        Define o volume da música.
        
        Args:
            volume: Volume (0.0 - 1.0)
        """
        self.settings.music_volume = max(0.0, min(1.0, volume))
        self._update_music_volume()
    
    def set_sfx_volume(self, volume: float) -> None:
        """
        Define o volume dos efeitos.
        
        Args:
            volume: Volume (0.0 - 1.0)
        """
        self.settings.sfx_volume = max(0.0, min(1.0, volume))
    
    def _update_music_volume(self) -> None:
        """Atualiza o volume da música sendo reproduzida."""
        if self.initialized:
            pygame.mixer.music.set_volume(
                self.settings.master_volume * self.settings.music_volume
            )
    
    def toggle_mute(self) -> bool:
        """
        Alterna o estado de mudo.
        
        Returns:
            Novo estado de mudo
        """
        self.settings.muted = not self.settings.muted
        
        if self.settings.muted:
            pygame.mixer.music.set_volume(0)
        else:
            self._update_music_volume()
        
        return self.settings.muted
    
    def is_muted(self) -> bool:
        """
        Verifica se está mutado.
        
        Returns:
            True se mutado
        """
        return self.settings.muted
    
    def stop_all(self) -> None:
        """Para todos os sons."""
        if self.initialized:
            pygame.mixer.stop()
            pygame.mixer.music.stop()
    
    def cleanup(self) -> None:
        """Limpa recursos de áudio."""
        self.stop_all()
        self.sfx_loaded.clear()
        self.music_loaded.clear()
        
        if self.initialized:
            pygame.mixer.quit()
            self.initialized = False
    
    def get_settings(self) -> AudioSettings:
        """
        Retorna as configurações atuais.
        
        Returns:
            Configurações de áudio
        """
        return self.settings
    
    def load_settings(self, settings: AudioSettings) -> None:
        """
        Carrega configurações.
        
        Args:
            settings: Configurações a carregar
        """
        self.settings = settings
        self._update_music_volume()
