from pydantic import SecretStr

from config.sections.base import SettingsSection


DEFAULT_URI = "bolt://localhost:7687"
DEFAULT_USER = "neo4j"
DEFAULT_DATABASE = "neo4j"


class Neo4jSettings(SettingsSection):
    uri: str = DEFAULT_URI
    user: str = DEFAULT_USER
    password: SecretStr | None = None
    database: str = DEFAULT_DATABASE
