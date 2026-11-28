from pydantic import BaseModel, ConfigDict


class SettingsSection(BaseModel):
    """Base of every settings section: frozen, rejects unknown keys."""

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
        use_attribute_docstrings=True,
    )
