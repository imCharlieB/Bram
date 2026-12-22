"""Hard rules whose feature is not built yet: A5 (PINs), A9 (automation drafts), and G4 to G6
(the trainer). These are not their proofs, so they are not tagged (the owner's decision on
2026-12-21). Each fails the moment its feature starts to appear, so that its real test, the
one HARD_RULES.md asks for, is written with it."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CODE = sorted([*(ROOT / "server/bram").rglob("*.py"), *(ROOT / "server/bram/static").glob("*.js"),
               *(ROOT / "custom_components/bram").rglob("*.py"),
               *(ROOT / "custom_components/bram").rglob("*.js")])
# Everything the server may ask of Home Assistant. A new kind of request is a new power.
ASKS = {"action", "answer", "asked", "belief", "camera", "camera_judged", "camera_quiet",
        "camera_setup", "camera_zones", "cameras", "hello", "learned", "mood", "network", "noted",
        "oven", "page", "patterns", "press", "printer_seen", "query", "settings", "suggest",
        "suggestion_answer", "thought", "unusual"}


def _found(pattern: str) -> list[str]:
    return [p.relative_to(ROOT).as_posix() for p in CODE
            if re.search(pattern, p.read_text(encoding="utf-8", errors="ignore"))]


def test_there_are_no_pins_yet():
    """A5: when a PIN is added to approvals, write A5's test: never in a prompt, memory, or
    log; stored as a salted hash; wrong tries lock out."""
    assert CODE
    assert _found(r"textInput|CONF_PIN|pin_hash|require_pin|approval_pin") == []


def test_bram_cannot_install_an_automation():
    """A9: nothing writes an automation, and the server cannot ask Home Assistant to. When
    drafts are added, write A9's test: Tier 3, templated-service, and changed-after-approval
    drafts fail."""
    feed = (ROOT / "custom_components/bram/feed.py").read_text(encoding="utf-8")
    asks = set(re.findall(r'(?:data\["type"\] ==|data\.get\("type"\) ==) "([a-z_]+)"', feed))
    assert asks == ASKS
    assert _found(r"config/automation|automations\.yaml|AUTOMATION_CONFIG|"
                  r"\"automation\",\s*\"(?:reload|create)\"") == []


def test_there_is_no_trainer():
    """G4 to G6: no training, no dataset, no model promoted. When a trainer is added, write
    their tests: planted private data rejected, an unapproved run refused, a worse or less
    safe model rejected."""
    assert [p for p in CODE if "train" in p.stem.lower()] == []
    assert _found(r"(?i)fine[-_ ]?tun|\blora\b|/api/train|def train|"
                  r"training[ _]?(?:set|data)") == []
