from core.ai.agents.registry import AGENTS
from tests.support.builders import load_defaults


class TestAgents:
    def test_each_has_its_section_in_the_defaults(self) -> None:
        # Arrange
        sections = load_defaults().agents

        # Act
        names = [agent.name for agent in AGENTS]

        # Assert
        assert sorted(names) == sorted(sections)
