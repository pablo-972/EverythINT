from pydantic import SecretStr

from config.db import (
    DEFAULT_NEO4J_DATABASE,
    DEFAULT_NEO4J_URI,
    DEFAULT_NEO4J_USER,
)
from core.settings.base import SettingsSection


class Neo4jSettings(SettingsSection):
    uri: str = DEFAULT_NEO4J_URI
    """Bolt URI of the Neo4j server."""

    user: str = DEFAULT_NEO4J_USER
    """Neo4j user."""

    password: SecretStr | None = None
    """Neo4j password. Set it from the environment."""

    database: str = DEFAULT_NEO4J_DATABASE
    """Neo4j database name."""
