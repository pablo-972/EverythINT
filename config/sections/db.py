from pydantic import SecretStr

from config.sections.base import SettingsSection


# [neo4j]
DEFAULT_NEO4J_URI = "bolt://localhost:7687"
DEFAULT_NEO4J_USER = "neo4j"
DEFAULT_NEO4J_DATABASE = "neo4j"


class Neo4jSettings(SettingsSection):
    uri: str = DEFAULT_NEO4J_URI
    """Bolt URI of the Neo4j server."""

    user: str = DEFAULT_NEO4J_USER
    """Neo4j user."""

    password: SecretStr | None = None
    """Neo4j password. Set it from the environment."""

    database: str = DEFAULT_NEO4J_DATABASE
    """Neo4j database name."""
