import ipaddress
import json
import uuid
from datetime import UTC
from typing import Any

from core.report.models import Report
from core.tools.domains.domain import is_domain


# The namespace of the ids of observables, fixed by STIX 2.1.
OBSERVABLE_NAMESPACE = uuid.UUID("00abedb4-aa42-466c-9c01-fed23315a9b7")

# The same author in every report, so that the tools that import them see
# one EvINT.
IDENTITY_ID = f"identity--{uuid.uuid5(uuid.NAMESPACE_DNS, 'everythint')}"
IDENTITY_CREATED = "2026-11-28T00:00:00Z"

# Results that say what a name resolves to.
RESOLVES_TO = ("a", "aaaa", "cname")

# Results that are another name related to a name or to an address.
RELATED = ("mx", "ns", "subdomain", "related_domain", "hostname")

StixObject = dict[str, Any]


def render(report: Report) -> str:
    """What the agents found as a STIX 2.1 bundle, with a report that points
    at all of it. The planner and the steps are only in the JSON."""
    created = report.created_at.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    report_id = _random_id("report")
    observables: dict[str, StixObject] = {}
    others: list[StixObject] = []

    for agent in report.agents.values():
        for name, types in agent.found.items():
            for type_, values in types.items():
                for value in values:
                    other = _convert_result(
                        observables,
                        name,
                        type_,
                        value,
                        report_id,
                    )
                    if other is not None:
                        others.append(_stamp(other, created))

    refs = list(observables)
    for other in others:
        refs.append(other["id"])

    objects = [_build_identity()]
    objects.append(_stamp(_build_report(report, report_id, refs), created))
    objects += observables.values()
    objects += others

    bundle = {"type": "bundle", "id": _random_id("bundle"), "objects": objects}
    return json.dumps(bundle, indent=2, ensure_ascii=False) + "\n"


def _convert_result(
    observables: dict[str, StixObject],
    name: str,
    type_: str,
    value: str,
    report_id: str,
) -> StixObject | None:
    """A resolution goes inside the domain, and then there is no object. A
    result that is another name becomes a relationship, and the rest a
    note."""
    source = _add_observable(observables, name)
    if _add_resolution(observables, source, type_, value):
        return None

    relationship = _build_relationship(observables, source, type_, value)
    if relationship is not None:
        return relationship

    text = f"{type_}: {value}"
    if source is None:
        text = f"{name}: {text}"
    return _build_note(source, text, report_id)


def _add_observable(
    observables: dict[str, StixObject],
    value: str,
) -> StixObject | None:
    """Its object, added once, or None if it is no IP, domain or web
    address."""
    stix_type = _find_observable_type(value)
    if stix_type is None:
        return None

    # Its id comes from its value, so that the same domain has the same id
    # in every report.
    canonical = json.dumps({"value": value}, separators=(",", ":"))
    object_id = f"{stix_type}--{uuid.uuid5(OBSERVABLE_NAMESPACE, canonical)}"
    if object_id not in observables:
        observables[object_id] = {
            "type": stix_type,
            "spec_version": "2.1",
            "id": object_id,
            "value": value,
        }

    return observables[object_id]


def _find_observable_type(value: str) -> str | None:
    # With spaces it is one that the search engine cut.
    if value.startswith(("https://", "http://")) and " " not in value:
        return "url"

    try:
        address = ipaddress.ip_address(value)
    except ValueError:
        if is_domain(value):
            return "domain-name"
        return None

    if address.version == 4:
        return "ipv4-addr"
    return "ipv6-addr"


def _add_resolution(
    observables: dict[str, StixObject],
    source: StixObject | None,
    type_: str,
    value: str,
) -> bool:
    """An A, AAAA or CNAME goes inside the domain, in resolves_to_refs.
    Whether the result was one."""
    if source is None or source["type"] != "domain-name":
        return False
    if type_ not in RESOLVES_TO:
        return False

    target = _add_observable(observables, value)
    if target is None:
        return False

    if "resolves_to_refs" not in source:
        source["resolves_to_refs"] = []
    if target["id"] not in source["resolves_to_refs"]:
        source["resolves_to_refs"].append(target["id"])
    return True


def _build_relationship(
    observables: dict[str, StixObject],
    source: StixObject | None,
    type_: str,
    value: str,
) -> StixObject | None:
    """related-to from what was looked up to another name, such as its mail
    server, or None if the result is not another name."""
    if source is None or type_ not in RELATED:
        return None

    # The value of an MX starts with its priority.
    name = value.split()[-1] if type_ == "mx" else value
    target = _add_observable(observables, name)
    if target is None:
        return None

    return {
        "type": "relationship",
        "id": _random_id("relationship"),
        "relationship_type": "related-to",
        "source_ref": source["id"],
        "target_ref": target["id"],
        "description": type_,
    }


def _build_note(
    source: StixObject | None,
    text: str,
    report_id: str,
) -> StixObject:
    """About its name, or about the report when the name is no object."""
    about = report_id if source is None else source["id"]

    return {
        "type": "note",
        "id": _random_id("note"),
        "content": text,
        "object_refs": [about],
    }


def _build_identity() -> StixObject:
    return {
        "type": "identity",
        "spec_version": "2.1",
        "id": IDENTITY_ID,
        "created": IDENTITY_CREATED,
        "modified": IDENTITY_CREATED,
        "name": "EverythINT",
        "identity_class": "system",
    }


def _build_report(
    report: Report,
    report_id: str,
    refs: list[str],
) -> StixObject:
    # STIX asks for at least one reference.
    if not refs:
        refs = [IDENTITY_ID]

    return {
        "type": "report",
        "id": report_id,
        "name": report.request,
        "description": _describe_answer(report),
        "report_types": ["observed-data"],
        "object_refs": refs,
    }


def _describe_answer(report: Report) -> str:
    if report.answer.checked:
        return report.answer.text

    return f"Not checked, from what a model knows: {report.answer.text}"


def _stamp(stix_object: StixObject, created: str) -> StixObject:
    """With the fields of every object EvINT makes: version, dates and
    author. A report is published when it is made."""
    stamped = {
        "type": stix_object["type"],
        "spec_version": "2.1",
        "id": stix_object["id"],
        "created": created,
        "modified": created,
        "created_by_ref": IDENTITY_ID,
    }
    if stix_object["type"] == "report":
        stamped["published"] = created

    stamped.update(stix_object)
    return stamped


def _random_id(stix_type: str) -> str:
    return f"{stix_type}--{uuid.uuid4()}"
