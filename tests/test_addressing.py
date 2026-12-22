"""Deterministic addressing checks against ipaddress and boundary cases."""

import ipaddress
import json

import pytest

from netatlas.addressing import cidr, classify, from_binary, parse_address, subnet, vlsm
from netatlas.cli import main
from netatlas.interfaces import DiagnosticsError


@pytest.mark.parametrize(
    ("network", "hosts", "broadcast"),
    [
        ("0.0.0.0/0", 2**32 - 2, "255.255.255.255"),
        ("192.0.2.0/31", 2, None),
        ("192.0.2.1/32", 1, None),
        ("::/0", 2**128 - 1, None),
        ("2001:db8::/64", 2**64 - 1, None),
        ("2001:db8::/127", 2, None),
        ("2001:db8::1/128", 1, None),
    ],
)
def test_subnet_extreme_prefixes(network, hosts, broadcast):
    result = subnet(network)
    reference = ipaddress.ip_network(network)
    assert result["host_count"] == hosts
    assert result["broadcast"] == broadcast
    assert result["network_address"] == str(reference.network_address)
    assert result["netmask"] == str(reference.netmask)
    assert result["first_host"] == str(next(iter(reference.hosts())))
    assert (
        int(ipaddress.ip_address(result["last_host"]))
        - int(ipaddress.ip_address(result["first_host"]))
        + 1
        == hosts
    )


def test_subnet_normalizes_host_bits_and_mask():
    assert subnet("192.0.2.17/255.255.255.0")["cidr"] == "192.0.2.0/24"
    assert subnet("2001:db8::1234/64")["cidr"] == "2001:db8::/64"


@pytest.mark.parametrize(
    "value",
    ["", "192.168.01.1", "256.1.1.1", "2001:::1", "::1%eth0", "example.test", "-n"],
)
def test_invalid_addresses(value):
    with pytest.raises(DiagnosticsError, match="inválido"):
        parse_address(value)


@pytest.mark.parametrize(
    "value",
    ["192.0.2.1", "0.0.0.0/33", "::/129", "192.0.2.0/255.0.255.0", "::%eth0/64"],
)
def test_invalid_networks(value):
    with pytest.raises(DiagnosticsError, match="rede inválida"):
        subnet(value)


@pytest.mark.parametrize(
    "value",
    [
        "0.0.0.0",
        "255.255.255.255",
        "192.0.2.1",
        "::",
        "::1",
        "ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff",
    ],
)
def test_binary_roundtrip_and_decimal(value):
    data = classify(value)
    reference = ipaddress.ip_address(value)
    assert data["decimal"] == int(reference)
    assert from_binary(data["binary"]) == str(reference)


@pytest.mark.parametrize("bits", ["", "0" * 31, "2" * 32, " " + "0" * 32, "0" * 129])
def test_binary_validation(bits):
    with pytest.raises(DiagnosticsError, match="bits"):
        from_binary(bits)


def test_classification_is_not_just_public_or_private():
    assert classify("127.0.0.1")["is_loopback"]
    assert classify("::1")["is_loopback"]
    assert classify("10.0.0.1")["is_private"]
    assert classify("fe80::1")["is_link_local"]
    assert classify("ff02::1")["is_multicast"]
    shared = classify("100.64.0.1")
    assert not shared["is_private"] and not shared["is_global"]


def test_cidr_collapse_overlap_and_split():
    result = cidr(["192.0.2.0/25", "192.0.2.128/25"])
    assert result == {"collapsed": ["192.0.2.0/24"], "overlaps": []}
    assert len(cidr(["0.0.0.0/0", "192.0.2.0/24"])["overlaps"]) == 1
    assert cidr(["192.0.2.0/24"], new_prefix=25)["subnets"] == [
        "192.0.2.0/25",
        "192.0.2.128/25",
    ]
    assert cidr(["2001:db8::/64"], supernet_prefix=63)["supernet"] == "2001:db8::/63"
    assert cidr(["::/0", "2001:db8::/64"])["collapsed"] == ["::/0"]
    with pytest.raises(DiagnosticsError):
        cidr(["192.0.2.1/24"])
    with pytest.raises(DiagnosticsError):
        cidr(["0.0.0.0/0", "::/0"])
    with pytest.raises(DiagnosticsError, match="256"):
        cidr(["::/0"], new_prefix=128)
    with pytest.raises(DiagnosticsError):
        cidr(["192.0.2.0/24"], new_prefix=23)
    with pytest.raises(DiagnosticsError):
        cidr(["192.0.2.0/24"], supernet_prefix=25)


def test_vlsm_allocation_satisfies_demand_and_preserves_request_indices():
    result = vlsm("192.0.2.0/24", [10, 100, 50])
    allocations = result["allocations"]
    assert [item["request_index"] for item in allocations] == [1, 2, 0]
    assert [item["cidr"] for item in allocations] == [
        "192.0.2.0/25",
        "192.0.2.128/26",
        "192.0.2.192/28",
    ]
    nets = [ipaddress.ip_network(item["cidr"]) for item in allocations]
    assert all(item["host_count"] >= item["requested_hosts"] for item in allocations)
    assert all(
        not a.overlaps(b) for index, a in enumerate(nets) for b in nets[index + 1 :]
    )
    assert all(net.subnet_of(ipaddress.ip_network(result["pool"])) for net in nets)


def test_vlsm_policies_and_exhaustion():
    assert vlsm("192.0.2.0/30", [1])["allocations"][0]["prefix"] == 30
    assert (
        vlsm("192.0.2.0/31", [2], point_to_point=True)["allocations"][0]["prefix"] == 31
    )
    assert (
        vlsm("192.0.2.1/32", [1], point_to_point=True)["allocations"][0]["prefix"] == 32
    )
    assert vlsm("2001:db8::/126", [2, 2])["allocations"][1]["cidr"] == "2001:db8::2/127"
    assert vlsm("2001:db8::1/128", [1])["allocations"][0]["prefix"] == 128
    for requirements in ([0], [-1], [], [1000], [100, 100, 100]):
        with pytest.raises(DiagnosticsError):
            vlsm("192.0.2.0/24", requirements)


def test_cli_addressing_and_clear_errors(capsys):
    assert main(["addressing", "subnet", "192.0.2.10/24"]) == 0
    assert json.loads(capsys.readouterr().out)["cidr"] == "192.0.2.0/24"
    assert (
        main(
            ["addressing", "vlsm", "--network", "192.0.2.0/24", "--hosts", "100", "50"]
        )
        == 0
    )
    assert len(json.loads(capsys.readouterr().out)["allocations"]) == 2
    with pytest.raises(SystemExit) as error:
        main(["addressing", "subnet", "::/129"])
    assert error.value.code == 1
    assert "rede inválida" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("arguments", "key", "expected"),
    [
        (["address", "::1"], "is_loopback", True),
        (["from-binary", "0" * 128], "address", "::"),
        (["cidr", "192.0.2.0/25", "192.0.2.128/25"], "collapsed", ["192.0.2.0/24"]),
    ],
)
def test_cli_addressing_conversion_and_aggregation(arguments, key, expected, capsys):
    assert main(["addressing", *arguments]) == 0
    assert json.loads(capsys.readouterr().out)[key] == expected
