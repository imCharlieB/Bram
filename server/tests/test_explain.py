"""Why a finding happened and what to do: fixed words, and BRAM's own record."""
from bram.explain import WHY, cause_of, explain
from bram.findings import Findings


def test_every_kind_of_finding_has_a_cause_and_steps():
    for (source, kind), (cause, steps) in WHY.items():
        assert cause.endswith(".") and steps, (source, kind)


def test_explain_from_its_record():
    now = [1_000_000.0]
    found = Findings(":memory:", lambda: now[0])
    for _ in range(3):
        found.note("h", "security:offline:Car", "open", "Offline: Car", "security", "medium")
        now[0] += 600
        found.note("h", "security:offline:Car", "closed", "Over", "security", "low")
        now[0] += 86400
    found.note("h", "problems:gone:zha", "open", "Every Zigbee device stopped", "problems",
               "medium")
    now[0] += 120
    found.note("h", "security:offline:Car", "open", "Offline: Car", "security", "medium")
    car = next(r for r in found.list("open") if r["key"].startswith("security"))
    story = found.story(car["id"])
    latest = max(s["at"] for s in story if s["what"] == "open")
    why = explain(car, story, found.near("h", latest, 900), now[0])
    assert why["cause"].startswith("These devices have been unavailable")
    assert why["pattern"] == ("It happened 4 times in two weeks. It ended after about 10 "
                              "minutes each time.")
    assert why["before"] == ["Every Zigbee device stopped"]
    assert cause_of({"source": "cameras", "key": "cameras:x"}) == ""  # nothing made up
    found.close()
