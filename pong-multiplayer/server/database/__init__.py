"""
Módulo de banco de dados.

Contém conexão, migrations e modelos de dados.
"""

from .connection import (
    DatabaseConnection,
    get_db,
    init_db,
    close_db,
)

from .models import (
    User,
    Match,
    Badge,
    Friendship,
    FriendshipStatus,
    Block,
    Tournament,
    TournamentStatus,
    TournamentFormat,
    TournamentParticipant,
    TournamentMatch,
    MatchStatus,
    Session,
)

from .migrations import run_migrations, reset_database

__all__ = [
    # Connection
    "DatabaseConnection",
    "get_db",
    "init_db",
    "close_db",
    
    # Migrations
    "run_migrations",
    "reset_database",
    
    # Models
    "User",
    "Match",
    "Badge",
    "Friendship",
    "FriendshipStatus",
    "Block",
    "Tournament",
    "TournamentStatus",
    "TournamentFormat",
    "TournamentParticipant",
    "TournamentMatch",
    "MatchStatus",
    "Session",
]
