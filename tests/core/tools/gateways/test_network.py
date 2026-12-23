import httpx2
import pytest

from core.exceptions import NetworkError
from core.tools.gateways.network import describe_failure
from tests.conftest import NetworkFactory


class TestNetwork:
    async def test_sends_its_user_agent(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        def echo(request: httpx2.Request) -> httpx2.Response:
            return httpx2.Response(200, text=request.headers["User-Agent"])

        network = make_network(echo)

        # Act
        response = await network.get("https://a.test/", timeout_seconds=5)

        # Assert
        assert response.text == "test/1"

    async def test_follows_a_redirect(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        def move(request: httpx2.Request) -> httpx2.Response:
            if request.url.host == "old.test":
                headers = {"Location": "https://new.test/"}
                return httpx2.Response(302, headers=headers)

            return httpx2.Response(200, text="found")

        network = make_network(move)

        # Act
        response = await network.get("https://old.test/", timeout_seconds=5)

        # Assert
        assert response.text == "found"

    async def test_an_error_code_is_a_network_error(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        network = make_network(lambda request: httpx2.Response(503))

        # Act
        with pytest.raises(NetworkError) as raised:
            await network.get("https://a.test/", timeout_seconds=5)

        # Assert
        assert str(raised.value) == "HTTP 503"
        assert raised.value.status_code == 503

    async def test_no_answer_is_a_network_error_without_code(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        def fail(request: httpx2.Request) -> httpx2.Response:
            raise httpx2.ConnectError("no route")

        network = make_network(fail)

        # Act
        with pytest.raises(NetworkError) as raised:
            await network.get("https://a.test/", timeout_seconds=5)

        # Assert
        assert str(raised.value) == "no route"
        assert raised.value.status_code is None


class TestDescribeFailure:
    def test_names_a_failure_without_message(self) -> None:
        # Arrange
        failure = httpx2.ReadTimeout("")

        # Act
        text = describe_failure(failure)

        # Assert
        assert text == "ReadTimeout"
