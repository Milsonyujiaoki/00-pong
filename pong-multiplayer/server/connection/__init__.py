"""
Módulo de gerenciamento de conexões.

Contém rate limiting, heartbeat, sessões e o gerenciador central de conexões.
"""

from .rate_limiter import RateLimiter, get_rate_limiter
from .heartbeat import HeartbeatManager, get_heartbeat_manager
from .session import SessionManager, SessionData, get_session_manager
from .connection_manager import (
    ConnectionManager,
    Connection,
    get_connection_manager,
)

__all__ = [
    # Rate Limiter
    "RateLimiter",
    "get_rate_limiter",
    
    # Heartbeat
    "HeartbeatManager",
    "get_heartbeat_manager",
    
    # Session
    "SessionManager",
    "SessionData",
    "get_session_manager",
    
    # Connection Manager
    "ConnectionManager",
    "Connection",
    "get_connection_manager",
]
