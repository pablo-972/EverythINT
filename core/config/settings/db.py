from pydantic import SecretStr

from core.config.base import SettingsSection


class Neo4jSettings(SettingsSection):
    uri: str = "bolt://localhost:7687"
    """Bolt URI of the Neo4j server."""

    user: str = "neo4j"
    """Neo4j user."""

    password: SecretStr | None = None
    """Neo4j password. Set it from the environment."""

    database: str = "neo4j"
    """Neo4j database name."""
