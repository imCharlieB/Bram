import datetime

import pytest

from bram.reminders import ASK, GIVE_UP, Reminders, spoken, when_and_what
from bram.settings import Settings

NOW = datetime.datetime(2026, 12, 5, 19, 40, tzinfo=datetime.UTC)


@pytest.mark.parametrize(("words", "due", "what"), [
    ("remind me in an hour to take the turkey out", "at 8:40 PM", "take the turkey out"),
    ("remind me to check the dryer at 9", "at 9:00 PM", "check the dryer"),
    ("Remind me at 9:30 pm to lock up.", "at 9:30 PM", "lock up"),
    ("remind me tomorrow at 7 am to call the vet", "tomorrow at 7:00 AM", "call the vet"),
    ("remind me in 20 minutes to check the oven", "at 8:00 PM", "check the oven"),
    ("remind me to take my pills at noon", "tomorrow at 12:00 PM", "take my pills"),
    ("remind me in half an hour about the laundry", "at 8:10 PM", "the laundry"),
    ("remind me to feed the dog in 2 hours", "at 9:40 PM", "feed the dog"),
    ("remind me in 1.5 hours to flip the brisket", "at 9:10 PM", "flip the brisket"),
    ("remind me to set the alarm tonight at 11", "at 11:00 PM", "set the alarm"),
    ("remind me to check 2 doors at 10 pm", "at 10:00 PM", "check 2 doors"),
    ("remind me at 6 to start dinner", "tomorrow at 6:00 AM", "start dinner"),
])
def test_the_time_is_read_by_code(words, due, what):
    found = when_and_what(ASK.match(words).group(1), NOW)
    assert found is not None
    assert (spoken(found[0], NOW), found[1]) == (due, what)


@pytest.mark.parametrize("words", ["remind me to buy milk", "remind me at 25 to x",
                                   "remind me in 900 days to x", "remind me in an hour"])
def test_no_time_or_nothing_to_remind_is_not_guessed(words):
    assert when_and_what(ASK.match(words).group(1), NOW) is None


class Env:
    def __init__(self, tmp_path):
        self.settings = Settings(tmp_path / "s.db")
        self.settings.update({"timezone": "UTC"})
        self.now = NOW.timestamp()
        self.sent, self.up = [], True

        async def send(house, key, text):
            if self.up:
                self.sent.append((house, text))
            return self.up

        self.send = send
        self.reminders = Reminders(self.settings, send, clock=lambda: self.now)


@pytest.fixture
def env(tmp_path):
    e = Env(tmp_path)
    yield e
    e.settings.close()


async def test_asked_listed_sent_once_and_kept_across_a_restart(env):
    said = env.reminders.answer("remind me in an hour to take the turkey out", "h1", "owner")
    assert said == "OK. At 8:40 PM I'll remind you: take the turkey out."
    assert env.reminders.answer("what are my reminders", "h1", "owner") == (
        "Your reminders: at 8:40 PM, take the turkey out.")
    again = Reminders(env.settings, env.send, clock=lambda: env.now)  # after an update
    env.now += 3599
    await again.tick()
    assert env.sent == []
    env.now += 2
    await again.tick()
    await again.tick()
    assert env.sent == [("h1", "take the turkey out")]
    assert again.waiting() == []


async def test_not_sent_while_home_assistant_is_away_then_sent_or_dropped(env):
    env.reminders.answer("remind me in 5 minutes to check the oven", "h1", "owner")
    env.up = False
    env.now += 600
    await env.reminders.tick()
    assert len(env.reminders.waiting()) == 1
    env.up = True
    await env.reminders.tick()
    assert env.sent == [("h1", "check the oven")]
    env.reminders.answer("remind me in 5 minutes to call back", "h1", "owner")
    env.up = False
    env.now += 300 + GIVE_UP + 1
    await env.reminders.tick()
    assert env.reminders.waiting() == []


def test_cancel_by_words_or_all(env):
    env.reminders.answer("remind me in an hour to take the turkey out", "h1", "owner")
    env.reminders.answer("remind me in 2 hours to call the vet", "h1", "owner")
    assert env.reminders.answer("cancel the turkey reminder", "h1", "owner") == (
        "Cancelled: take the turkey out.")
    assert env.reminders.answer("cancel all my reminders", "h1", "owner") == "Cancelled 1 reminder."
    assert env.reminders.answer("what are my reminders", "h1", "owner") == (
        "You have no reminders waiting.")


def test_a_time_is_asked_for_not_guessed_and_other_words_pass(env):
    assert env.reminders.answer("remind me to buy milk", "h1", "owner").startswith(
        "When should I remind you?")
    assert env.reminders.answer("is the garage open?", "h1", "owner") is None
    assert env.reminders.answer("remind me in an hour to x", None, "owner").startswith("Connect")
