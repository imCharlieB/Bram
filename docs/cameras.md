# Cameras


> **Built,** part by part; the last parts came in 0.43. More rules may come; [the order](#the-order-it-will-be-built) shows what is done.

**Who talks to Frigate:** only BRAM's server. It reads Frigate's events, names, and pictures, and decides what matters. Home Assistant is told only what BRAM needs for its phone messages.

BRAM watches your cameras through [Frigate](https://frigate.video). Frigate already finds people, cars, animals, and packages, and with face recognition on, who someone is. BRAM adds what Frigate does not: it knows the rest of your home (who is home, what is open or unlocked, night hours), so it can tell you what matters and stay quiet about what does not. A vision model on your own network can describe what happened in a sentence.

Nothing about cameras is on until you turn it on, camera by camera. Pictures go to a model only for cameras you choose, and to a cloud model only if you turn that on separately (rules E1 and E2).

## How it works

```
Frigate sees a person, car, animal, or package
  → BRAM reads the event from Frigate (it only reads; it never changes Frigate)
  → Is this camera turned on in BRAM?
  → What else is true: everyone away? door open or unlocked? night? who did Frigate recognize?
  → A fixed rule decides whether it matters
  → If you chose it for this camera, the model describes the event in one or two sentences
  → Told to your phone with the picture, unless it is the same as one told recently
```

The rules are code. On a camera with **Describe** on, your model also looks at each picture before the message goes out (rule C6):

- **Not really a person:** if Frigate says "person" but the model is sure, from a clear picture, that it is only a cat, a duck, or a shadow, no message is sent, day or night. The event is still listed with its picture, marked "Your model saw no person". The same goes for a car that is not there.
- **A package:** if the model sees a package and package messages are on for that camera, you are told "A package at" that camera.
- **Urgent:** if the model sees someone trying a door or breaking in, the message goes out even in quiet hours, saying it looks urgent.
- **Unsure:** a small, dark, or blurry picture proves nothing, so the message goes out as before. So does one the model is slow with: an urgent message waits at most 20 seconds, a routine one 45.

Your model needs a real picture to tell a duck from a person. Turn on **snapshots** for each camera in Frigate; without them BRAM can only show it Frigate's small thumbnail, and it then holds nothing back.

Once you have said something on a camera doesn't matter, your model may also hold back a routine message that matches it (see [Teach BRAM a camera](#teach-bram-a-camera)).

## What it tells you

Turn these on in Home Assistant: **Settings > Devices & services > BRAM > Configure > What BRAM watches > Cameras > What to tell me**. They cover the cameras you turned on under **Settings > Cameras** on BRAM's page.

| Rule | When | Default |
|---|---|---|
| A person while everyone is away | Frigate sees a person, and everyone BRAM can see is away. Ignores quiet hours | Off |
| A person at a door that is open or unlocked | A person on a camera, while a door or lock linked to that camera is open or unlocked. Ignores quiet hours | Off |
| A person at night | A person in your night hours, set under **Configure > People and times**, or while your bedtime helper is on. Ignores quiet hours | Off |
| A person Frigate does not know | A person Frigate did not name. Only useful with face recognition on in Frigate; without it, every person is unknown | Off |
| A package | Frigate sees a package | Off |
| A car | A car that stays at least 30 seconds, in the zones you choose for that camera, such as the driveway. A car driving past is never told | Off |
| Camera offline | Frigate or a camera stops reporting | In the [security check](watching.md#security-check), and on BRAM's page |

A person Frigate knows is named in the message, such as "Alex at front door, and everyone I track is away."

### Set up one camera

On BRAM's page, **Settings > Cameras**: under each camera you watch, open **What it tells you**, choose, and **Save**:

| Setting | Does |
|---|---|
| Doors and locks this camera looks at | For a person at a door that is open or unlocked. A door or lock that is unavailable never counts as open |
| Frigate zones that count | Picked from the zones in Frigate's settings for that camera, such as porch or driveway. With zones chosen, a person or car outside them is left out, so a person on the sidewalk is not at your door and a car on the street is not in your driveway. Empty: the whole picture counts |
| Messages from this camera | Which of the messages you turned on this camera sends. All, unless you choose |

A camera you have not set up sends every message you turned on, for its whole picture.

It can only narrow: a camera never sends a message that is off under **What to tell me** in Home Assistant. Home Assistant writes each change to its log, and shows what each camera is set to under **Configure > What BRAM watches > Cameras > See one camera**. Cameras you set up in Home Assistant before 0.80 keep that setup until you save one on BRAM's page.

## Fewer messages

### A parked car seen again

A camera that moves, or Frigate losing sight of a parked car for a moment, makes the same car a new event. After BRAM tells you about a car on a camera, another car there within 6 hours is taken as the same one still parked: it is listed in the camera's story under Findings, not sent. Your own cars are better taught: answer **Doesn't matter** once, as in [Teach BRAM a camera](#teach-bram-a-camera).

### Your own driveway, not the neighbors'

Frigate sees everything in the picture, so a person in the neighbors' driveway is still "a person". Two ways to fix that, best first:

1. **Draw a zone in Frigate** over only your own driveway, porch, or path (Frigate's settings, the camera, **Zones**). Then on BRAM's page, under the camera's **What it tells you**, choose that zone under **Frigate zones that count**. Anything outside it is never told.
2. **Teach it.** For a camera that moves, zones do not stay put. Describe what it sees and answer **Does it matter?**; see [Teach BRAM a camera](#teach-bram-a-camera). Things you said were not news before 0.47 are listed under **Settings > Cameras > Not news**, each with **Tell me again**. New answers go to [Teach BRAM a camera](#teach-bram-a-camera) instead.

- **Same thing, once.** A person or package already told about on that camera is not told again for 30 minutes. Change it with **Not again on the same camera for**.
- **One moment, once.** One person walking past several cameras within 2 minutes is one message.
- **Quiet hours** hold a stranger or a package, noted in Findings, but not a person while away or at night.
- **Stop these** on the message stops that kind on that camera, such as people at the front door. **Less often**, **Allow stopped messages**, and suggestions from what you do work as for other messages. See [How often BRAM tells you](watching.md#how-often-bram-tells-you).
- At most 30 camera messages a day.

## The message

The camera, who Frigate recognized, what is true in the rest of the home, and the zones, such as "Someone at front door, and it's night. In porch." With the [Frigate integration](https://docs.frigate.video/integrations/home-assistant) installed in Home Assistant, it shows Frigate's picture of the event: its snapshot, or its smaller thumbnail when snapshots are off for that camera in Frigate. Turn snapshots on in Frigate for a better picture. Tap it to open the finding on BRAM's page. With **Describe** on, your model's words are added when they are ready in time, such as "A delivery driver left a box on the porch."

## Teach BRAM a camera

Your model learns your home from you, two ways. Both need **Describe** on for the camera.

**What it sees.** Under **Settings > Cameras**, each camera has **Describe what it sees**, with its picture now above the box. Write things your model can spot in any picture, wherever the camera points, which matters for one that moves:

> Ours: the concrete driveway with the basketball hoop, the white truck, the black mailbox. Neighbors': the house with the red door and its gravel driveway. The street: people walking there don't matter.

**Does it matter?** This is about one picture BRAM looked at, not where the camera points. Answer it with **It matters** or **Doesn't matter**, then say what it was, such as "my Tesla" or "the neighbor in his driveway". It is asked in three places:

- **Settings > Cameras**, under each camera's last picture.
- On Home, under **Looking at**: tap a camera to open its last event in a window.
- In the window that pops up on Home for an event BRAM told your phone about. Camera messages on your phone ask it too, without the box.

Both go to your model with every picture from that camera, so its descriptions use your words, such as "The neighbor walks to his car in his own driveway." Your answers are listed under **Settings > Cameras > What you taught BRAM**, each with **Forget**.

**Then BRAM tells you less.** Once you have said something on a camera doesn't matter, and **Describe** is on for it, its routine messages (a person Frigate does not know, a package, a car that stays) wait up to 45 seconds for your model. The model says what it sees, and whether it is only something you said doesn't matter, such as your own car in its usual place. If it is sure, the message is not sent:

- It is written in the camera's story under **Findings**, with the model's words, and the event shows "not told: your model says it doesn't matter" under **Settings > Cameras**, with its picture.
- If the model is unsure, slow, or down, you are told as usual.
- A person while everyone is away, at an open or unlocked door, or at night is never held, whatever the model says.
- **Forget** an answer under **What you taught BRAM** to stop it. With no "doesn't matter" answers left, nothing waits.
- Needs Home Assistant's BRAM and the server both on 0.58.0 or later.

## Descriptions from your model

Your own model can describe each event in a sentence or two, such as "A delivery driver sets a box by the door and walks back to a white van."

1. Choose a model that can read pictures under **Settings > Model** on BRAM's page. Many can; if yours cannot, the cameras page says so.
2. Under **Settings > Cameras**, turn on **Describe** for each camera you want described, and enter your password. It is off for every camera until you do.

Only that event's pictures go to the model, and only for those cameras. Your own model is on your network; a cloud model gets camera pictures only if you turn on its own switch under **Settings > Model**. One event is described at a time, and only events from the last 5 minutes.

**One summary per event.** The first picture is described at once, so a message is never held up. While the event goes on, BRAM also takes the camera's picture every 10 seconds, up to 6, and drops any that barely changed. When the event ends, or after 40 seconds, your model gets them all together and says what happened from the first to the last, such as "A person walked to the door, left a box, and walked back to the street." That summary then replaces the first words.

The words appear in the event's window on Home and under **Settings > Cameras**. An urgent message waits for them at most 20 seconds, a routine one at most 45, as above. Turning **Watch** off for a camera also turns off **Describe** and drops its words.

## On BRAM's page

| Where | Shows |
|---|---|
| Home, **Looking at** | Each camera's last event; tap one to open its picture in a window ✅ |
| Home, over the brain | A window with the picture and **Does it matter?**, only for an event BRAM told you about or held for quiet hours; one window for all cameras ✅ |
| Settings > Cameras | Each camera, with its switch and last event ✅ |
| Findings | Each camera event BRAM told you about, with its story |

## In Home Assistant

BRAM adds no camera entities. If you use the [Frigate integration](https://docs.frigate.video/integrations/home-assistant), Home Assistant already has each camera, its pictures, and Frigate's sensors; BRAM would only repeat them.

What BRAM adds is what Frigate does not have:

- **Phone messages** that decide what matters, using the rest of your home. Their picture comes from the Frigate integration when it is installed.
- **The BRAM camera card** for your dashboards: Frigate's picture of the latest event, what happened, and your model's description.

### The BRAM camera card

It comes with BRAM; there is nothing to install. Edit a dashboard, **Add card**, and search for **BRAM camera**, or add it in YAML:

```yaml
type: custom:bram-camera-card
camera: front_door
count: 5
```

It lists what the cameras saw, newest first, under **Today**, **Yesterday**, and older days: an icon for a person, car, or package, what happened, the time and camera, your model's description, and Frigate's picture on the right.

| Option | Does | Default |
|---|---|---|
| `camera` | One camera, by its name in Frigate | Every camera BRAM watches |
| `count` | How many events, 1 to 20 | 5 |
| `title` | The heading; `""` for none | Cameras, or the camera's name |

The list starts when Home Assistant starts, and keeps up to 20 events for each camera. The picture comes from the Frigate integration; without it, the card shows the words only. It updates every 10 seconds, and only shows: it changes nothing. If it does not appear in the list after updating BRAM, refresh the browser.

## Ask a camera

In chat, on BRAM's page, in Assist, or in Telegram: "Is anyone on the porch?" or "What's in the driveway?" BRAM finds the camera by its name, or by one of its Frigate zones, takes its picture now, and your model answers from it, saying it is what the picture shows. If you have one camera that can be asked, "Any packages on the camera?" works too.

A question about all of them, such as "Check the cameras for intruders" or "Was anyone outside?", gets what each camera detected in the last 6 hours: who or what, when, in which zone, and your model's description of it. It also says which cameras are offline. That comes from Frigate's detections, not a picture taken now.

Only cameras with **Describe** on can be asked, since the picture goes to your model. The picture is not kept with the chat. The **BRAM camera check** [blueprint](chat.md#blueprints) does this on a schedule: for example, "Is there a package?" on the porch camera every hour. Your phone gets the answer and the picture only when it is yes, and the same yes only once, until the answer has been no.

## Connect Frigate

On BRAM's page, **Settings > Cameras**:

1. Enter Frigate's address.
   - `http://HOST:5000` is Frigate's port with no login. Use it if BRAM's server is on the same trusted network.
   - `https://HOST:8971` is Frigate's login port. Make a Frigate user that can only view (Frigate, Settings, Users, role **viewer**) and enter its username and password. BRAM trusts Frigate's certificate the first time and refuses to connect if it changes, so the password only goes to your Frigate. If you renew Frigate's certificate, select **Connect** again.
2. Select **Connect** and enter your BRAM password.
3. Under **Which cameras BRAM watches**, turn on **Watch** for each camera.

BRAM checks Frigate every 10 seconds. A camera you add in Frigate shows up within 10 minutes. Each watched camera shows its latest event in **Looking at** on Home, and under Settings with Frigate's snapshot, or its thumbnail when snapshots are off in Frigate, or else the camera's latest frame. If Frigate stops getting a picture from a camera, it says so, and never treats it as nothing there. Turning a camera off drops its events and picture from BRAM. **Disconnect** forgets the address, login, and choices.

Only an address on your own network is accepted. If you type the address without `http://` or `https://`, BRAM tries both.

### If it cannot connect

The message under **Connect** says what went wrong:

| Message | Try |
|---|---|
| Nothing answered at HOST:PORT | The address or port is wrong, or the port is closed. With the Frigate app in Home Assistant, port 5000 is off until you set it under the app's **Configuration > Network**; 8971 is on |
| No reply in time | A firewall between BRAM's server and Frigate, or the wrong address |
| Use https:// | That is Frigate's login port; type `https://HOST:8971` |
| Answered, but not like Frigate | Another program is on that port |
| Did not accept that username and password | Check the Frigate user; a viewer is enough |
| Asks for a login | That port needs a Frigate user |

BRAM's server runs in Docker, so `localhost` there means the container itself. Use Frigate's address on your network, such as `192.168.1.20`.

## Settings

On BRAM's page, **Settings > Cameras**:

| Setting | Detail | Default |
|---|---|---|
| Frigate address | Such as `http://HOST:5000`, or the login port `https://HOST:8971` with a Frigate user that can only view | None |
| Each camera | Watch events | Off |
| In Home Assistant, Configure > What BRAM watches > Cameras > What to tell me | Each rule above, and **Not again on the same camera for** | Off; 30 minutes |
| What it tells you, for each watched camera | Its messages, the Frigate zones that count, and the doors and locks it looks at. Only narrows what is on in Home Assistant | All; whole picture; none |
| Describe | For each watched camera: the event's picture goes to your own model to be put into words | Off |
| Cloud model may see pictures | Only if you also use a cloud model | Off |
| Keep pictures | The latest event per camera, or the last 7 days | Latest only |

## What it never does

- It never turns off, moves, or changes a camera, recording, or Frigate setting.
- It never treats an unknown or offline camera as "nothing there" (rule B2).
- It never sends a picture anywhere you did not choose.
- It is not a security system and does not call anyone (rule C5).

## The order it will be built

| Part | What you get | Status |
|---|---|---|
| 1. Connect Frigate | The address and cameras on BRAM's page; each camera's switch | ✅ 0.38 |
| 2. Events | Each camera's latest event and picture on BRAM's page; Home Assistant told of each event, for messages | ✅ 0.39 |
| 3. Rules and messages | Person while away, at an open or unlocked door, at night, or unknown; packages; cars that stay in a zone; with Frigate's picture, same-thing-once, one message across cameras, and settings for each camera | ✅ 0.41 |
| 4. Descriptions | Your own model describes events, for the cameras you choose | ✅ 0.42 |
| 5. Ask a camera | Chat questions and scheduled checks about what a camera sees | ✅ 0.43 |
| 6. Camera card | A dashboard card with Frigate's picture and BRAM's description | ✅ 0.43 |
