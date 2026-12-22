"""DNS fixtures exercise all supported record types and bounded transport behavior."""

import dns.exception
import dns.flags
import dns.message
import dns.rcode
import dns.rrset
import pytest

from netatlas import dns_protocol
from netatlas.interfaces import DiagnosticsError
from netatlas.protocol_support import Deadline

VALUES = {
    "A": "192.0.2.10",
    "AAAA": "2001:db8::10",
    "CNAME": "alias.example.test.",
    "MX": "10 mail.example.test.",
    "TXT": '"synthetic text"',
}


def response_for(domain, kind, value=None):
    request = dns.message.make_query(domain, kind)
    reply = dns.message.make_response(request)
    reply.answer.append(
        dns.rrset.from_text(domain, 60, "IN", kind, value or VALUES[kind])
    )
    return reply


def test_dns_all_record_types_and_search_disabled(monkeypatch):
    calls = []

    def udp(request, server, **kwargs):
        kind = str(request.question[0].rdtype.name)
        calls.append((request, server, kwargs))
        return response_for("example.test.", kind)

    monkeypatch.setattr(dns_protocol.dns.query, "udp", udp)
    result = dns_protocol.dns_check("example.test", authorized=True, server="127.0.0.1")
    assert result["status"] == "ok"
    assert set(result["queries"]) == set(VALUES)
    assert len(calls) == 5
    for kind, item in result["queries"].items():
        assert item["records"][0]["value"] == VALUES[kind]
        assert item["elapsed_ms"] >= 0
    assert all(item[0].question[0].name.is_absolute() for item in calls)
    assert all(item[2]["raise_on_truncation"] for item in calls)
    assert all(0 < item[2]["timeout"] <= 5 for item in calls)


def test_dns_tcp_fallback_has_same_query_and_remaining_deadline(monkeypatch):
    requests = []

    def truncated(query, server, **kwargs):
        requests.append(query)
        raise dns.message.Truncated

    def tcp(query, server, **kwargs):
        assert query is requests[0]
        assert kwargs["timeout"] <= 5
        return response_for("example.test", "A")

    monkeypatch.setattr(dns_protocol.dns.query, "udp", truncated)
    monkeypatch.setattr(dns_protocol.dns.query, "tcp", tcp)
    result = dns_protocol.dns_check(
        "example.test", authorized=True, record_types=["A"], server="127.0.0.1"
    )
    assert result["queries"]["A"]["status"] == "ok"


@pytest.mark.parametrize(
    ("code", "status"),
    [
        (dns.rcode.NXDOMAIN, "nxdomain"),
        (dns.rcode.SERVFAIL, "servfail"),
        (dns.rcode.REFUSED, "refused"),
        (dns.rcode.NOERROR, "no_data"),
    ],
)
def test_dns_response_errors_are_distinct(code, status, monkeypatch):
    def exchange(domain, kind, *args):
        reply = dns.message.make_response(dns.message.make_query(domain, kind))
        reply.set_rcode(code)
        return reply

    monkeypatch.setattr(dns_protocol, "exchange", exchange)
    result = dns_protocol.dns_check(
        "example.test", authorized=True, record_types=["A"], server="127.0.0.1"
    )
    assert result["queries"]["A"]["status"] == status


def test_dns_timeout_and_no_implicit_retry(monkeypatch):
    calls = []

    def timeout(*args, **kwargs):
        calls.append(args)
        raise dns.exception.Timeout

    monkeypatch.setattr(dns_protocol, "exchange", timeout)
    report = dns_protocol.dns_check(
        "example.test", authorized=True, record_types=["A"], server="127.0.0.1"
    )
    assert report["status"] == "timeout"
    assert len(calls) == 1


def test_dns_response_limit_and_resolution_filters_unusable_ips(monkeypatch):
    reply = response_for("example.test", "A")
    for index in range(11, 60):
        reply.answer[0].add(dns.rdata.from_text("IN", "A", f"192.0.2.{index}"))
    monkeypatch.setattr(dns_protocol, "exchange", lambda *args: reply)
    report = dns_protocol.dns_check(
        "example.test", authorized=True, record_types=["A"], server="127.0.0.1"
    )
    assert report["queries"]["A"]["records_limited"]
    assert len(report["queries"]["A"]["records"]) == 32
    monkeypatch.setattr(
        dns_protocol,
        "query_records",
        lambda *args: {
            "status": "ok",
            "queries": {
                "A": {"records": [{"value": "224.0.0.1"}, {"value": "192.0.2.1"}]}
            },
        },
    )
    assert dns_protocol.resolve_host("example.test", Deadline(1))["addresses"] == [
        "192.0.2.1"
    ]


def test_dns_requires_authorization_and_validated_inputs():
    with pytest.raises(DiagnosticsError, match="autorização"):
        dns_protocol.dns_check("example.test")
    with pytest.raises(DiagnosticsError):
        dns_protocol.dns_check("bad name", authorized=True)
    with pytest.raises(DiagnosticsError):
        dns_protocol.dns_check("example.test", authorized=True, record_types=["AXFR"])
    with pytest.raises(DiagnosticsError):
        dns_protocol.dns_check("example.test", authorized=True, record_types=["A", "A"])
    result = dns_protocol.dns_check(
        "example.test", authorized=True, server="resolver.test"
    )
    assert result["status"] == "error"


def test_literal_and_localhost_do_not_require_dns():
    assert dns_protocol.resolve_host("::1", Deadline(1))["addresses"] == ["::1"]
    assert dns_protocol.resolve_host("localhost", Deadline(1))["source"] == "localhost"
