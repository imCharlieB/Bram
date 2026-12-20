"""The read-only diagnostics key (E9)."""
import json
import logging

import pytest
import test_web
from test_web import PASSWORD

from bram.diagnostics import LIFETIME, RECENT, Keys, scrub, secrets_of
from bram.settings import Settings

page = test_web.page  # the same signed-in page fixture

TOKEN = "123456789:" + "A" * 35  # noqa: S105 - planted, so it can be looked for
SECRETS = {"telegram": {"token": TOKEN, "user_id": 987654321, "on": True},
           "ntfy": {"topic": "bram-secrettopic9", "reply": "bram-replytopic77",
                    "phone_url": "https://phone.example.invalid"},
           "cloud": {"provider": "anthropic", "key": "sk-ant-plantedcloudkey123456789"},
           "router": {"url": "https://router.lan", "key": "plantedrouterkey",
                      "secret": "rsecret99"},
           "memory": {"on": True}}


async def get(page, key=None):
    headers = {} if key is None else {"Authorization": f"Bearer {key}"}
    return await page.http.get(page.url + "/api/diagnostics", ssl=page.pin, headers=headers)


async def make_key(page):
    page.settings.create_login("Owner", PASSWORD)
    await page.login()
    made = await (await page.post("diagnostics-key", {"confirm": PASSWORD})).json()
    assert made["on"] and made["key"].startswith("bramdiag_")
    return made["key"]


@pytest.mark.rule("E9")
async def test_a_planted_secret_never_appears(page):
    key = await make_key(page)
    for name, values in SECRETS.items():
        page.settings.update_channel(name, values)
    # Secrets that slipped into a log line or the audit are blanked too.
    logging.getLogger("bram.test").warning("token was %s, key sk-ant-plantedcloudkey123456789",
                                           TOKEN)
    page.audit.record("server", "test", "planted", "router secret rsecret99", "ok")
    root = logging.getLogger()
    root.addHandler(RECENT)
    try:
        logging.getLogger("bram.test").warning("again %s", TOKEN)
    finally:
        root.removeHandler(RECENT)
    got = await get(page, key)
    assert got.status == 200
    text = json.dumps(await got.json())
    for secret in (TOKEN, "987654321", "bram-secrettopic9", "bram-replytopic77",
                   "phone.example.invalid", "plantedcloudkey", "plantedrouterkey",
                   "rsecret99", key, PASSWORD):
        assert secret not in text, secret
    report = await (await get(page, key)).json()
    assert report["telegram"]["token_saved"] and report["telegram"]["linked"]
    assert report["turned_on"]["memory"] is True
    assert any("[hidden]" in line["text"] for line in report["log"])


@pytest.mark.rule("E9")
async def test_no_key_a_wrong_one_or_a_removed_one_is_refused(page):
    assert (await get(page)).status == 401
    key = await make_key(page)
    assert (await get(page, key + "x")).status == 401
    assert (await get(page, "bramdiag_guess")).status == 401
    assert (await get(page, key)).status == 200
    await page.post("diagnostics-key-remove", {})
    assert (await get(page, key)).status == 401


async def test_making_a_key_needs_the_password(page):
    page.settings.create_login("Owner", PASSWORD)
    await page.login()
    assert (await page.post("diagnostics-key", {"confirm": "wrong"})).status == 403
    assert not (await (await page.get("/api/diagnostics-key")).json())["on"]


async def test_no_conversations_or_own_words(page):
    key = await make_key(page)
    page.audit.record("h1", "reminders", "asked to tell", "Call the dentist about the crown", "ok")
    page.settings.update({"custom_style": "talk like my late grandfather"})
    text = json.dumps(await (await get(page, key)).json())
    assert "dentist" not in text and "grandfather" not in text
    assert "diagnostics read" in text  # every read is in the audit (F3)


@pytest.mark.rule("E9")
def test_the_key_expires(tmp_path):
    now = [1000.0]
    settings = Settings(tmp_path / "s.db")
    keys = Keys(settings, clock=lambda: now[0])
    key, _ = keys.make()
    assert keys.check(f"Bearer {key}")
    now[0] += LIFETIME + 1
    assert not keys.check(f"Bearer {key}") and not keys.status()["on"]
    # Only the hash is kept.
    assert key not in json.dumps(settings.channel("diagnostics"))
    settings.close()


def test_scrub_hides_every_place_a_secret_is(tmp_path):
    settings = Settings(tmp_path / "s.db")
    settings.update_channel("telegram", {"token": TOKEN, "bot": "my_bot"})
    hidden = scrub({"a": f"said {TOKEN}", "b": ["my_bot"]}, secrets_of(settings))
    assert hidden == {"a": "said [hidden]", "b": ["my_bot"]}
    settings.close()
