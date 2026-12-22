from config.paths import CONFIG_FILES, DEFAULTS_PATH, ROOT_PATH


class TestPaths:
    def test_the_root_is_the_folder_of_the_project(self) -> None:
        # Act
        names = {path.name for path in ROOT_PATH.iterdir()}

        # Assert
        assert {"main.py", "cli", "config", "core"} <= names

    def test_the_defaults_have_every_file(self) -> None:
        # Act
        missing = [
            name
            for name in CONFIG_FILES
            if not (DEFAULTS_PATH / name).is_file()
        ]

        # Assert
        assert missing == []
