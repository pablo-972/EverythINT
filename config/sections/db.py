from pydantic import SecretStr

from config.sections.base import SettingsSection


DEFAULT_NEO4J_URI = "bolt://localhost:7687"
DEFAULT_NEO4J_USER = "neo4j"
DEFAULT_NEO4J_DATABASE = "neo4j"


class Neo4jSettings(SettingsSection):
    uri: str = DEFAULT_NEO4J_URI
    user: str = DEFAULT_NEO4J_USER
    password: SecretStr | None = None
    database: str = DEFAULT_NEO4J_DATABASE
