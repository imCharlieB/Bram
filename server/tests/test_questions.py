"""BRAM's own questions: asked one at a time, answered in the owner's words."""
import pytest

from bram.findings import Findings
from bram.questions import Questions
from bram.settings import Settings
from bram.world import Event, World

DAY = 86400


class Homes:
    def houses(self):
        return [("h1", "Home")]


class Env:
    def __init__(self, path):
        self.now = 100 * DAY
        self.settings = Settings(path / "s.db")
        self.findings = Findings(":memory:", lambda: self.now)
        self.world = World("h1", clock=lambda: 0)
        self.world.heartbeat()
        self.world.version = "0.87.0"
        self.answers, self.reply = [], True

        async def answer(house, key, word):
            self.answers.append((house, key, word))
            return self.reply

        self.q = Questions(self.settings, Homes(), lambda: {"h1": self.world}, self.findings,
                           answer, clock=lambda: self.now)

    def device(self, name, kind, state="on", **detail):
        self.world.update(Event("h1", f"x.{name}", kind, state, name, detail))

    def noisy(self, key="rules:left_open:cover.garage"):
        for i in range(6):
            self.findings.note("h1", key, "open", "The garage door has been open 10 minutes",
                               "rules", "low", at=self.now - i * 3600)
            self.findings.note("h1", key, "sent", "Phone", "rules", "low",
                               at=self.now - i * 3600 + 1)
            self.findings.note("h1", key, "closed", "Closed", "rules", "low",
                               at=self.now - i * 3600 + 2)
        self.findings.suggested("h1", key)


@pytest.fixture
def env(tmp_path):
    e = Env(tmp_path)
    yield e
    e.settings.close()
    e.findings.close()


def test_nothing_is_asked_until_turned_on(env):
    env.device("Hall lamp", "light")
    assert env.q.waiting() == [] and "no questions" in env.q.start()
    env.q.set_on(True)
    assert [q.kind for q in env.q.waiting()] == ["room"]


async def test_a_room_answer_is_kept_and_not_asked_again(env):
    env.q.set_on(True)
    env.device("Hall lamp", "light")
    first = env.q.start()
    assert "1 question" in first and "Which room is Hall lamp in?" in first
    assert await env.q.answer("It's in the hallway.") == ("Got it: Hall lamp is in hallway. "
                                                          "That was the last one. Thanks.")
    assert env.q.rooms("h1") == {"x.Hall lamp": "hallway"}
    assert not env.q.asking and await env.q.answer("hello") is None  # an ordinary message
    assert env.q.waiting() == []


async def test_a_device_gone_quiet_can_be_left_out(env):
    env.q.set_on(True)
    env.device("Old plug", "switch", "unavailable", area="Den", since=env.now - 9 * DAY)
    env.device("Smoke alarm", "smoke", "unavailable", area="Den", since=env.now - 9 * DAY)
    env.device("New plug", "switch", "unavailable", area="Den", since=env.now - DAY)
    assert "Old plug has not reported in 9 days" in env.q.start()  # never the smoke alarm
    assert len(env.q.waiting()) == 1
    said = await env.q.answer("No, I got rid of it")
    assert "leave Old plug out" in said and env.q.retired("h1") == {"x.Old plug"}


async def test_a_noisy_message_is_stopped_through_home_assistant(env):
    env.q.set_on(True)
    env.noisy()
    first = env.q.start()
    assert "The garage door has been open 10 minutes" in first and "6 times" in first
    assert "Sorry, I didn't get that" in await env.q.answer("hmm")  # asked again, nothing done
    assert env.answers == []
    said = await env.q.answer("stop it")
    assert env.answers == [("h1", "rules:left_open:cover.garage", "stop")]
    assert said.startswith("Done: that message is stopped")


def test_a_message_answered_in_home_assistant_is_not_asked_again(env):
    env.q.set_on(True)
    env.noisy()
    assert [q.kind for q in env.q.waiting()] == ["message"]
    env.findings.note("h1", "rules:left_open:cover.garage", "held",
                      "Suggestion answered: Not now, by Alex", "rules", "low", at=env.now)
    assert env.q.waiting() == []


def test_home_assistant_problems_are_not_asked_about_as_messages(env):
    env.q.set_on(True)
    for key in ("problems:device:abc", "problems:battery:sensor.x", "problems:repair:hacs:y",
                "problems:update:update.z"):
        env.noisy(key)
    assert env.q.waiting() == []
    env.noisy("problems:integration:abc")  # cannot connect: still worth asking
    assert [q.kind for q in env.q.waiting()] == ["message"]


@pytest.mark.parametrize(("words", "sent"), [
    ("less often please", "less"), ("leave it, don't stop it", None), ("keep it", None),
    ("skip", None)])
async def test_answers_mean_what_they_say(env, words, sent):
    env.q.set_on(True)
    env.noisy()
    env.q.start()
    await env.q.answer(words)
    assert env.answers == ([("h1", "rules:left_open:cover.garage", sent)] if sent else [])
    assert env.q.waiting() == []  # answered: not asked again for a month
    env.now += 31 * DAY
    env.noisy()
    assert env.q.waiting()


async def test_nothing_changes_when_home_assistant_does_not_take_it(env):
    env.q.set_on(True)
    env.noisy()
    env.reply = None
    env.q.start()
    assert "isn't linked" in await env.q.answer("stop")
    env.world.version = "0.86.0"  # too old to take an answer: not asked at all
    env.now += 31 * DAY
    assert env.q.waiting() == []


async def test_that_is_all_ends_and_silence_forgets(env):
    env.q.set_on(True)
    env.device("Hall lamp", "light")
    env.device("Desk lamp", "light")
    env.q.start()
    assert "Nothing else changed" in await env.q.answer("that's all for now")
    assert not env.q.asking and env.q.rooms("h1") == {}
    env.q.start()
    env.now += 11 * 60  # forgotten: the next message is an ordinary one
    assert await env.q.answer("kitchen") is None


def test_a_restart_of_home_assistant_does_not_start_the_count_again(env):
    env.q.set_on(True)
    env.device("Old plug", "switch", "unavailable", area="Den", since=env.now - 2 * DAY)
    assert env.q.waiting() == []  # two days: not yet
    env.now += 2 * DAY
    env.device("Old plug", "switch", "unavailable", area="Den", since=env.now - 60)  # restarted
    assert "has not reported in 4 days" in env.q.waiting()[0].text


def test_a_reminder_at_most_once_a_day_only_if_asked_for(env):
    env.q.set_on(True)
    env.device("Hall lamp", "light")
    assert env.q.reminder() is None  # not asked for
    env.q.set_remind(True)
    assert env.q.reminder().startswith("I have 1 question for you")
    assert env.q.reminder() is None
    env.now += DAY
    assert env.q.reminder() is not None
    env.now += DAY
    env.q.start()
    assert env.q.reminder() is None  # being asked now


@pytest.mark.parametrize("said", ["ask me", "OK, ask away", "What are your questions?",
                                  "Bram, any questions?"])
def test_the_owner_can_start_them_in_their_own_words(said):
    from bram.questions import ASK_ME
    assert ASK_ME.search(said)
    assert not ASK_ME.search("Ask me again tomorrow about the hallway lights")
