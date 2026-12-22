"""Protocol and web integration checks use fake sockets, never real traffic."""

import io
import json
import socket
import ssl

import dns.exception
import dns.message
import dns.rcode
import dns.rrset
import pytest

from netatlas import dns_protocol, protocols
from netatlas.cli import main
from netatlas.interfaces import DiagnosticsError
from netatlas.protocol_support import Deadline, connect, validate_host, web_target


class FakeSocket:
    def __init__(self, response=b"", error=None):
        self.input = io.BytesIO(response)
        self.error = error
        self.sent = b""
        self.closed = False
        self.timeouts = []
        self.endpoint = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def close(self):
        self.closed = True

    def settimeout(self, timeout):
        self.timeouts.append(timeout)

    def connect(self, endpoint):
        self.endpoint = endpoint
        if self.error:
            raise self.error

    def sendall(self, data):
        self.sent += data

    def send(self, data):
        self.sent += data
        return len(data)

    def recv(self, size):
        if self.error:
            raise self.error
        return self.input.read(size)

    def recv_into(self, buffer):
        if self.error:
            raise self.error
        data = self.input.read(len(buffer))
        buffer[: len(data)] = data
        return len(data)

    def do_handshake(self):
        if self.error:
            raise self.error

    def getpeercert(self):
        return {
            "notBefore": "Jan  1 00:00:00 2025 GMT",
            "notAfter": "Jan  1 00:00:00 2030 GMT",
        }

    def version(self):
        return "TLSv1.3"


@pytest.mark.parametrize(
    "host",
    [
        "",
        "-option",
        "host name",
        "a\r\nb",
        "0.0.0.0",
        "ff02::1",
        "999.1.1.1",
        "::ffff:224.0.0.1",
        "fe80::1%eth0",
    ],
)
def test_invalid_hosts(host):
    with pytest.raises(DiagnosticsError):
        validate_host(host)


@pytest.mark.parametrize(
    "url",
    [
        "ftp://example.test",
        "http://user:pass@example.test",
        "https://example.test:0",
        "http://example.test:bad",
        "http://example.test/a\r\nX: y",
        "https://",
        "http://[::",
        "http://example.test/" + "x" * 2048,
    ],
)
def test_invalid_urls(url):
    with pytest.raises(DiagnosticsError):
        web_target(url)


def test_ipv6_url_host_header_and_fragment():
    target = web_target("http://[::1]:8080/a?x=1#local")
    assert target.host == "::1"
    assert target.host_header == "[::1]:8080"
    assert target.path == "/a?x=1"


@pytest.mark.parametrize("timeout", [0, 11, float("nan"), float("inf")])
def test_invalid_timeout(timeout):
    with pytest.raises(DiagnosticsError):
        Deadline(timeout)


def test_deadline_and_direct_ipv6_connect(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr("netatlas.protocol_support.time.monotonic", lambda: clock[0])
    budget = Deadline(2)
    channel = FakeSocket()
    monkeypatch.setattr(socket, "socket", lambda *args: channel)
    assert connect("::1", 8080, budget) is channel
    assert channel.endpoint == ("::1", 8080, 0, 0)
    clock[0] = 103
    with pytest.raises(TimeoutError):
        budget.remaining()


@pytest.mark.parametrize(
    ("error", "status"),
    [
        (None, "connected"),
        (ConnectionRefusedError("refused"), "refused"),
        (TimeoutError("expired"), "timeout"),
    ],
)
def test_tcp_outcomes_and_resource_cleanup(error, status, monkeypatch):
    channel = FakeSocket(error=error)
    monkeypatch.setattr(socket, "socket", lambda *args: channel)
    result = protocols.tcp_check("127.0.0.1", 8080, authorized=True)
    assert result["status"] == status
    assert result["connect_ms"] >= 0
    assert channel.closed
    assert channel.sent == b""


def test_http_redirect_response_limit_and_header_filter(monkeypatch):
    channel = FakeSocket(
        b"HTTP/1.1 302 Found\r\nLocation: https://other.test/\r\nContent-Length: 10\r\n"
        b"Set-Cookie: private-value\r\nServer: Example\r\n\r\n0123456789"
    )
    monkeypatch.setattr(socket, "socket", lambda *args: channel)
    result = protocols.http_check(
        "http://127.0.0.1:8080/a", authorized=True, max_bytes=4
    )
    assert result["http"]["http_status"] == 302
    assert result["http"]["redirect"] and not result["http"]["redirect_followed"]
    assert result["http"]["body_limited"]
    assert result["http"]["body_bytes_sampled"] == 4
    assert "set-cookie" not in result["http"]["headers"]
    assert channel.sent.count(b"GET ") == 1
    assert b"Host: 127.0.0.1:8080" in channel.sent
    assert channel.closed


@pytest.mark.parametrize(
    ("response", "status"),
    [
        (b"HTTP/1.1 503 Unavailable\r\nContent-Length: 0\r\n\r\n", "responded"),
        (b"not http\r\n", "error"),
        (b"HTTP/1.1 200 OK\r\nX-Large: " + b"x" * 17000 + b"\r\n\r\n", "error"),
        (
            b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n"
            b"3\r\nabc\r\n0\r\n\r\n",
            "responded",
        ),
    ],
)
def test_http_protocol_and_header_bounds(response, status, monkeypatch):
    channel = FakeSocket(response)
    monkeypatch.setattr(socket, "socket", lambda *args: channel)
    report = protocols.http_check("http://localhost:8080", authorized=True)
    assert report["http"]["status"] == status
    assert channel.closed


def test_slow_response_cannot_extend_total_deadline(monkeypatch):
    clock = [0.0]
    monkeypatch.setattr("netatlas.protocol_support.time.monotonic", lambda: clock[0])

    class SlowSocket(FakeSocket):
        def recv_into(self, buffer):
            clock[0] += 0.3
            data = self.input.read(1)
            buffer[: len(data)] = data
            return len(data)

    channel = SlowSocket(b"HTTP/1.1 200 OK\r\n\r\nbody")
    monkeypatch.setattr(socket, "socket", lambda *args: channel)
    result = protocols.http_check("http://127.0.0.1", authorized=True, timeout=0.5)
    assert result["http"]["status"] == "timeout"
    assert channel.closed


def test_tls_keeps_default_chain_and_hostname_validation(monkeypatch):
    context = ssl.create_default_context()
    assert context.check_hostname is True
    assert context.verify_mode == ssl.CERT_REQUIRED
    secured, raw = FakeSocket(), FakeSocket()
    seen = []

    def wrap(channel, **kwargs):
        seen.append(kwargs)
        return secured

    monkeypatch.setattr(context, "wrap_socket", wrap)
    monkeypatch.setattr(protocols.ssl, "create_default_context", lambda: context)
    monkeypatch.setattr(socket, "socket", lambda *args: raw)
    result = protocols.tls_check("127.0.0.1", authorized=True)
    assert result["status"] == "verified"
    assert result["hostname_verified"] and result["chain_verified"]
    assert result["version"] == "TLSv1.3"
    assert result["not_after"] == "2030-01-01T00:00:00+00:00"
    assert seen == [{"server_hostname": "127.0.0.1", "do_handshake_on_connect": False}]
    assert secured.closed and raw.closed


def certificate_error(code, message):
    error = ssl.SSLCertVerificationError(1, message)
    error.verify_code, error.verify_message = code, message
    return error


@pytest.mark.parametrize(
    ("code", "message"),
    [
        (10, "certificate has expired"),
        (62, "hostname mismatch"),
        (18, "self-signed certificate"),
    ],
)
def test_invalid_certificate_never_sends_http(code, message, monkeypatch):
    raw = FakeSocket()
    monkeypatch.setattr(socket, "socket", lambda *args: raw)

    def invalid(*args):
        raise certificate_error(code, message)

    monkeypatch.setattr(protocols, "_tls_session", invalid)
    result = protocols.http_check("https://127.0.0.1", authorized=True)
    assert result["tls"]["status"] == "certificate_invalid"
    assert result["tls"]["verify_code"] == code
    assert result["http"]["status"] == "skipped"
    assert raw.sent == b"" and raw.closed


@pytest.mark.parametrize(
    ("response", "status"), [(b"x" * 16, "confirmed"), (b"wrong", "inconclusive")]
)
def test_udp_echo_requires_correlated_response(response, status, monkeypatch):
    channel = FakeSocket(response)
    monkeypatch.setattr(socket, "socket", lambda *args: channel)
    monkeypatch.setattr(protocols.secrets, "token_bytes", lambda count: b"x" * count)
    result = protocols.udp_check("127.0.0.1", 9999, protocol="echo", authorized=True)
    assert result["status"] == status
    assert len(channel.sent) == 16
    assert channel.closed


def test_udp_dns_confirmation_and_silence(monkeypatch):
    request = dns.message.make_query("example.test", "A")
    response = dns.message.make_response(request)
    response.set_rcode(dns.rcode.NXDOMAIN)
    monkeypatch.setattr(dns_protocol, "exchange", lambda *args, **kwargs: response)
    assert (
        protocols.udp_check("127.0.0.1", 53, authorized=True)["status"] == "confirmed"
    )

    def no_reply(*args, **kwargs):
        raise dns.exception.Timeout

    monkeypatch.setattr(dns_protocol, "exchange", no_reply)
    assert (
        protocols.udp_check("127.0.0.1", 53, authorized=True)["status"]
        == "inconclusive"
    )


def test_integrated_icmp_silence_does_not_block_http(monkeypatch):
    raw = FakeSocket(b"HTTP/1.1 200 OK\r\nContent-Length: 0\r\n\r\n")
    monkeypatch.setattr(socket, "socket", lambda *args: raw)
    monkeypatch.setattr(protocols, "ping", lambda *args, **kwargs: {"received": 0})
    result = protocols.web_check("http://127.0.0.1", authorized=True)
    stages = result["stages"]
    assert stages["connectivity"]["status"] == "inconclusive"
    assert stages["tcp"]["status"] == "connected"
    assert stages["tls"]["status"] == "not_applicable"
    assert stages["http"]["http_status"] == 200
    assert result["possible_causes"]


def test_integrated_dns_failure_skips_dependent_steps(monkeypatch):
    monkeypatch.setattr(
        dns_protocol,
        "resolve_host",
        lambda *args: {"addresses": [], "status": "nxdomain"},
    )
    report = protocols.web_check("https://example.test", authorized=True)
    assert report["stages"]["tcp"]["status"] == "skipped"
    assert report["stages"]["tls"]["status"] == "skipped"
    assert report["stages"]["http"]["status"] == "skipped"
    assert report["possible_causes"]


@pytest.mark.parametrize(
    "arguments",
    [
        ["protocols", "tcp", "127.0.0.1", "80"],
        ["protocols", "udp", "127.0.0.1", "53"],
        ["protocols", "dns", "example.test"],
        ["protocols", "http", "https://example.test"],
        ["protocols", "tls", "example.test"],
        ["diagnostics", "web", "https://example.test"],
    ],
)
def test_cli_requires_authorization(arguments):
    with pytest.raises(SystemExit) as error:
        main(arguments)
    assert error.value.code == 2


def test_cli_returns_json_and_validates_ports(monkeypatch, capsys):
    channel = FakeSocket()
    monkeypatch.setattr(socket, "socket", lambda *args: channel)
    assert main(["protocols", "tcp", "127.0.0.1", "8080", "--authorized"]) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "connected"
    with pytest.raises(SystemExit) as error:
        main(["protocols", "tcp", "127.0.0.1", "0", "--authorized"])
    assert error.value.code == 1


def test_http_body_failure_preserves_received_status(monkeypatch):
    class BodyTimeout(FakeSocket):
        def recv_into(self, buffer):
            if not self.input.getbuffer().nbytes:
                raise TimeoutError("body timed out")
            data = self.input.read()
            buffer[: len(data)] = data
            self.input = io.BytesIO()
            return len(data)

    channel = BodyTimeout(b"HTTP/1.1 200 OK\r\nContent-Length: 10\r\n\r\n")
    monkeypatch.setattr(socket, "socket", lambda *args: channel)
    report = protocols.http_check("http://127.0.0.1", authorized=True)
    assert report["http"]["status"] == "timeout"
    assert report["http"]["http_status"] == 200
    assert report["http"]["body_incomplete"]


def test_http_short_body_is_identified(monkeypatch):
    channel = FakeSocket(b"HTTP/1.1 200 OK\r\nContent-Length: 10\r\n\r\nhi")
    monkeypatch.setattr(socket, "socket", lambda *args: channel)
    report = protocols.http_check("http://127.0.0.1", authorized=True)
    assert report["http"]["body_incomplete"]


def test_integrated_https_and_missing_icmp_tool(monkeypatch):
    raw = FakeSocket()
    secure = FakeSocket(b"HTTP/1.1 200 OK\r\nContent-Length: 0\r\n\r\n")
    monkeypatch.setattr(socket, "socket", lambda *args: raw)
    monkeypatch.setattr(protocols, "_tls_session", lambda *args: secure)

    def unavailable(*args, **kwargs):
        raise DiagnosticsError("ping indisponível")

    monkeypatch.setattr(protocols, "ping", unavailable)
    report = protocols.web_check("https://127.0.0.1", authorized=True)
    assert report["stages"]["connectivity"]["status"] == "unavailable"
    assert report["stages"]["tls"]["status"] == "verified"
    assert report["stages"]["http"]["http_status"] == 200
    assert not raw.sent and secure.sent
    assert raw.closed and secure.closed


def test_tls_metadata_error_closes_socket_without_http(monkeypatch):
    raw, secure = FakeSocket(), FakeSocket()
    monkeypatch.setattr(socket, "socket", lambda *args: raw)
    monkeypatch.setattr(protocols, "_tls_session", lambda *args: secure)
    monkeypatch.setattr(secure, "getpeercert", lambda: {})
    report = protocols.http_check("https://127.0.0.1", authorized=True)
    assert report["tls"]["status"] == "error"
    assert secure.closed and raw.closed
    assert report["http"]["status"] == "skipped"


def test_failed_handshake_closes_transferred_socket(monkeypatch):
    context = ssl.create_default_context()
    secure = FakeSocket(error=ssl.SSLError("handshake failed"))
    monkeypatch.setattr(context, "wrap_socket", lambda *args, **kwargs: secure)
    monkeypatch.setattr(protocols.ssl, "create_default_context", lambda: context)
    with pytest.raises(ssl.SSLError):
        protocols._tls_session(FakeSocket(), "example.test", Deadline(1))
    assert secure.closed


def test_web_tcp_refusal_does_not_become_tls_failure(monkeypatch):
    channel = FakeSocket(error=ConnectionRefusedError("refused"))
    monkeypatch.setattr(socket, "socket", lambda *args: channel)
    monkeypatch.setattr(protocols, "ping", lambda *args, **kwargs: {"received": 1})
    report = protocols.web_check("https://127.0.0.1", authorized=True)
    assert report["stages"]["tcp"]["status"] == "refused"
    assert report["stages"]["tls"]["status"] == "skipped"
    assert report["stages"]["http"]["status"] == "skipped"
    assert report["possible_causes"]


@pytest.mark.parametrize("max_bytes", [0, -1, 65537])
def test_invalid_http_limits_prevent_connections(max_bytes):
    with pytest.raises(DiagnosticsError, match="max_bytes"):
        protocols.http_check("http://127.0.0.1", authorized=True, max_bytes=max_bytes)


@pytest.mark.parametrize(
    ("arguments", "function_name"),
    [
        (["protocols", "udp", "127.0.0.1", "8765", "--protocol", "echo"], "udp_check"),
        (
            [
                "protocols",
                "dns",
                "example.test",
                "--type",
                "TXT",
                "--server",
                "127.0.0.1",
            ],
            "dns_check",
        ),
        (["protocols", "http", "http://127.0.0.1:8080"], "http_check"),
        (["protocols", "tls", "127.0.0.1"], "tls_check"),
        (["diagnostics", "web", "https://127.0.0.1"], "web_check"),
    ],
)
def test_cli_dispatches_authorized_protocol_options(
    arguments, function_name, monkeypatch, capsys
):
    received = []

    def diagnostic(*args, **kwargs):
        received.append(kwargs)
        return {"status": "fixture"}

    monkeypatch.setattr(f"netatlas.cli.{function_name}", diagnostic)
    assert main([*arguments, "--authorized", "--timeout", "1"]) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "fixture"
    assert received[0]["authorized"] is True
    assert received[0]["timeout"] == 1
