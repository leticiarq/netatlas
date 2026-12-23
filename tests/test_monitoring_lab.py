"""Check invariants in the finite, offline network-controls laboratory."""

import runpy
from pathlib import Path


def test_segmentation_pat_and_finite_qos():
    module = runpy.run_path(
        str(Path(__file__).parents[1] / "labs" / "network_controls.py")
    )
    result = module["demonstrate"]()
    assert result["vlan_broadcast_recipients"] == ["staff-b"]
    assert len({item["outside"] for item in result["pat_examples"]}) == 2
    order = result["qos_service_order"]
    assert len(order) == 12
    assert [item["class"] for item in order[:3]] == [
        "interactive",
        "interactive",
        "bulk",
    ]
    assert {item["unit"] for item in order if item["class"] == "bulk"} == set(range(6))
