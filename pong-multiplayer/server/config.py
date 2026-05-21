"""
Configurações do servidor carregadas via variáveis de ambiente.

Este módulo carrega todas as configurações do servidor a partir
de um arquivo .env ou variáveis de ambiente do sistema.
"""

import os
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional

# Tenta carregar dotenv se disponível
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


@dataclass
class ServerConfig:
    """Configurações do servidor WebSocket."""
    host: str = "0.0.0.0"
    port: int = 8765
    
    @classmethod
    def from_env(cls) -> "ServerConfig":
        """Carrega configurações do ambiente."""
        return cls(
            host=os.getenv("SERVER_HOST", "0.0.0.0"),
            port=int(os.getenv("SERVER_PORT", "8765")),
        )


@dataclass
class JWTConfig:
    """Configurações de JWT."""
    secret: str = "dev-secret-change-in-production"
    algorithm: str = "HS256"
    expiration_hours: int = 24
    refresh_days: int = 7
    
    @classmethod
    def from_env(cls) -> "JWTConfig":
        """Carrega configurações do ambiente."""
        return cls(
            secret=os.getenv("JWT_SECRET", "dev-secret-change-in-production"),
            algorithm=os.getenv("JWT_ALGORITHM", "HS256"),
            expiration_hours=int(os.getenv("JWT_EXPIRATION_HOURS", "24")),
            refresh_days=int(os.getenv("JWT_REFRESH_DAYS", "7")),
        )


@dataclass
class DatabaseConfig:
    """Configurações do banco de dados."""
    path: str = "pong.db"
    
    @classmethod
    def from_env(cls) -> "DatabaseConfig":
        """Carrega configurações do ambiente."""
        return cls(
            path=os.getenv("DATABASE_PATH", "pong.db"),
        )
    
    @property
    def full_path(self) -> Path:
        """Caminho completo do banco de dados."""
        return Path(self.path).resolve()


@dataclass
class RateLimitConfig:
    """Configurações de rate limiting."""
    messages_per_window: int = 5
    window_seconds: float = 5.0
    max_connections_per_ip: int = 5
    max_login_attempts: int = 5
    login_window_seconds: float = 60.0
    room_create_cooldown: float = 10.0
    
    @classmethod
    def from_env(cls) -> "RateLimitConfig":
        """Carrega configurações do ambiente."""
        return cls(
            messages_per_window=int(os.getenv("RATE_LIMIT_MESSAGES", "5")),
            window_seconds=float(os.getenv("RATE_LIMIT_WINDOW", "5")),
            max_connections_per_ip=int(os.getenv("MAX_CONNECTIONS_PER_IP", "5")),
            max_login_attempts=int(os.getenv("MAX_LOGIN_ATTEMPTS", "5")),
            login_window_seconds=float(os.getenv("LOGIN_WINDOW_SECONDS", "60")),
            room_create_cooldown=float(os.getenv("ROOM_CREATE_COOLDOWN", "10")),
        )


@dataclass
class EloConfig:
    """Configurações do sistema Elo."""
    initial: int = 1000
    k_factor: int = 32
    tournament_bonus: int = 50
    
    @classmethod
    def from_env(cls) -> "EloConfig":
        """Carrega configurações do ambiente."""
        return cls(
            initial=int(os.getenv("ELO_INITIAL", "1000")),
            k_factor=int(os.getenv("ELO_K_FACTOR", "32")),
            tournament_bonus=int(os.getenv("TOURNAMENT_ELO_BONUS", "50")),
        )


@dataclass
class HeartbeatConfig:
    """Configurações de heartbeat."""
    interval: float = 10.0
    timeout: float = 30.0
    
    @classmethod
    def from_env(cls) -> "HeartbeatConfig":
        """Carrega configurações do ambiente."""
        return cls(
            interval=float(os.getenv("HEARTBEAT_INTERVAL", "10")),
            timeout=float(os.getenv("HEARTBEAT_TIMEOUT", "30")),
        )


@dataclass
class LoggingConfig:
    """Configurações de logging."""
    level: str = "INFO"
    file: Optional[str] = "server.log"
    format: str = "%(asctime)s - %(levelname)s - %(name)s - %(message)s"
    
    @classmethod
    def from_env(cls) -> "LoggingConfig":
        """Carrega configurações do ambiente."""
        return cls(
            level=os.getenv("LOG_LEVEL", "INFO"),
            file=os.getenv("LOG_FILE", "server.log"),
            format=os.getenv("LOG_FORMAT", "%(asctime)s - %(levelname)s - %(name)s - %(message)s"),
        )


@dataclass
class Config:
    """
    Configuração principal do servidor.
    
    Agrupa todas as configurações individuais.
    """
    server: ServerConfig = field(default_factory=ServerConfig)
    jwt: JWTConfig = field(default_factory=JWTConfig)
    database: DatabaseConfig = field(default_factory=DatabaseConfig)
    rate_limit: RateLimitConfig = field(default_factory=RateLimitConfig)
    elo: EloConfig = field(default_factory=EloConfig)
    heartbeat: HeartbeatConfig = field(default_factory=HeartbeatConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    
    @classmethod
    def from_env(cls) -> "Config":
        """Carrega todas as configurações do ambiente."""
        return cls(
            server=ServerConfig.from_env(),
            jwt=JWTConfig.from_env(),
            database=DatabaseConfig.from_env(),
            rate_limit=RateLimitConfig.from_env(),
            elo=EloConfig.from_env(),
            heartbeat=HeartbeatConfig.from_env(),
            logging=LoggingConfig.from_env(),
        )
    
    def validate(self) -> list[str]:
        """
        Valida as configurações e retorna lista de avisos.
        
        Retorna:
            Lista de strings com avisos (vazia se tudo ok)
        """
        warnings = []
        
        # Verifica se está usando secret padrão
        if self.jwt.secret == "dev-secret-change-in-production":
            warnings.append(
                "AVISO: Usando JWT_SECRET padrão. "
                "Defina uma chave segura em produção!"
            )
        
        # Verifica se a porta está em range válido
        if not (1 <= self.server.port <= 65535):
            warnings.append(
                f"AVISO: Porta {self.server.port} fora do range válido (1-65535)"
            )
        
        return warnings


# Instância global de configuração
config = Config.from_env()


def get_config() -> Config:
    """
    Retorna a configuração global do servidor.
    
    Retorna:
        Instância de Config carregada do ambiente
    """
    return config


def reload_config() -> Config:
    """
    Recarrega as configurações do ambiente.
    
    Útil para testes ou mudanças em runtime.
    
    Retorna:
        Nova instância de Config carregada do ambiente
    """
    global config
    config = Config.from_env()
    return config
