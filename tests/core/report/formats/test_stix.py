import json
from typing import Any

import pytest

from core.report.formats.stix import IDENTITY_ID, render
from core.report.models import Found
from tests.support.builders import make_report


def render_objects(found: Found) -> dict[str, list[dict[str, Any]]]:
    """The objects of the bundle, by type."""
    bundle = json.loads(render(make_report(found)))
    objects: dict[str, list[dict[str, Any]]] = {}
    for stix_object in bundle["objects"]:
        objects.setdefault(stix_object["type"], []).append(stix_object)

    return objects


class TestRender:
    def test_an_address_goes_inside_its_domain(self) -> None:
        # Arrange
        found: Found = {
            "example.com": {"a": ["192.0.2.1"], "aaaa": ["2001:db8::1"]},
        }

        # Act
        objects = render_objects(found)

        # Assert
        [domain] = objects["domain-name"]
        [ipv4] = objects["ipv4-addr"]
        [ipv6] = objects["ipv6-addr"]
        assert domain["resolves_to_refs"] == [ipv4["id"], ipv6["id"]]
        assert "relationship" not in objects

    @pytest.mark.parametrize(
        ("type_", "value"),
        [
            ("subdomain", "mail.example.com"),
            ("mx", "10 mail.example.com"),
        ],
    )
    def test_another_name_is_a_relationship(
        self,
        type_: str,
        value: str,
    ) -> None:
        # Act
        objects = render_objects({"example.com": {type_: [value]}})

        # Assert
        source, target = objects["domain-name"]
        [relationship] = objects["relationship"]
        assert target["value"] == "mail.example.com"
        assert relationship["source_ref"] == source["id"]
        assert relationship["target_ref"] == target["id"]
        assert relationship["description"] == type_

    def test_what_a_web_page_says_is_a_note_about_it(self) -> None:
        # Arrange
        address = "https://example.com/a.pdf"

        # Act
        objects = render_objects({address: {"title": ["A"]}})

        # Assert
        [url] = objects["url"]
        [note] = objects["note"]
        assert url["value"] == address
        assert note["content"] == "title: A"
        assert note["object_refs"] == [url["id"]]

    def test_a_web_address_that_is_cut_goes_in_its_note(self) -> None:
        # Act
        objects = render_objects({"https://a.com > b...": {"title": ["A"]}})

        # Assert
        [note] = objects["note"]
        assert "url" not in objects
        assert note["content"] == "https://a.com > b...: title: A"
        assert note["object_refs"] == [objects["report"][0]["id"]]

    def test_the_hostname_of_an_address_is_a_relationship(self) -> None:
        # Act
        objects = render_objects({"192.0.2.1": {"hostname": ["example.com"]}})

        # Assert
        [address] = objects["ipv4-addr"]
        [domain] = objects["domain-name"]
        [relationship] = objects["relationship"]
        assert relationship["source_ref"] == address["id"]
        assert relationship["target_ref"] == domain["id"]
        assert relationship["description"] == "hostname"

    def test_the_rest_is_a_note_about_the_domain(self) -> None:
        # Act
        objects = render_objects({"example.com": {"txt": ["v=spf1 -all"]}})

        # Assert
        [note] = objects["note"]
        [domain] = objects["domain-name"]
        assert note["content"] == "txt: v=spf1 -all"
        assert note["object_refs"] == [domain["id"]]

    def test_a_domain_has_the_same_id_in_every_report(self) -> None:
        # Arrange
        found: Found = {"example.com": {"txt": ["x"]}}

        # Act
        first = render_objects(found)["domain-name"][0]["id"]
        second = render_objects(found)["domain-name"][0]["id"]

        # Assert
        assert first == second

    def test_the_report_points_at_every_object(self) -> None:
        # Act
        objects = render_objects({"example.com": {"txt": ["x"]}})

        # Assert
        [report] = objects["report"]
        assert report["object_refs"] == [
            objects["domain-name"][0]["id"],
            objects["note"][0]["id"],
        ]
        assert report["published"] == "2026-01-02T03:04:05Z"

    def test_says_when_the_answer_is_not_checked(self) -> None:
        # Act
        bundle = json.loads(render(make_report(checked=False)))

        # Assert
        [report] = [o for o in bundle["objects"] if o["type"] == "report"]
        assert report["description"].startswith("Not checked")

    def test_an_empty_report_points_at_evint(self) -> None:
        # Act
        objects = render_objects({})

        # Assert
        assert objects["report"][0]["object_refs"] == [IDENTITY_ID]
