# Cameras


> **Built,** part by part; the camera page and what each camera is for came in 0.90. More may come; [the order](#the-order-it-will-be-built) shows what is done.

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

## What each camera is for

On BRAM's page, **Settings > Cameras** shows each camera as a tile: its picture, what it is for, and how many sightings it sent and held today. Tap one to open its own page and choose **What is it for?**:

| For | You are told about | Held |
|---|---|---|
| Front door | People, and packages | Animals, and people Frigate knows coming and going |
| Driveway | People, and a car that pulls in and stays at least 30 seconds | Your own cars parked, cars driving past, animals |
| Yard or outside | People | Cars and animals |
| Inside | Only a person while everyone is away | Everything while someone is home, and pets |
| Back yard | A person Frigate does not know, any time, at once, even in quiet hours. Family only while everyone is away or at night | Family by day, animals |
| Baby room | A person Frigate does not know, at once; crying, if Frigate listens for it (below); anyone while everyone is away | The parents Frigate knows, pets |
| Garage, inside | A person while everyone is away, at night, or at an open door | Cars parked inside, you working in there by day |
| Pool | Anyone at all, any time, at once, even in quiet hours | Animals |
| Side gate or entry | People and packages, like a front door | Animals |
| Don't tell me | Nothing | Everything. Frigate still records it |

Until you choose, each camera uses what its name suggests, marked **(suggested)**: a baby or nursery camera is a baby room, a pool is a pool, a back yard is the back yard, a gate is a side gate, a doorbell or porch is a front door, a garage or driveway is a driveway, a bedroom or kitchen is inside, and anything else is the yard.

**Always told at once,** on a front door, driveway, yard, garage, or side gate camera: a person while everyone BRAM can see is away, a person at a door that is open or unlocked, and a person at night. These ignore quiet hours. On an inside camera, only a person while everyone is away.

"People" means people Frigate does not know. With face recognition on in Frigate, someone it names is told only when one of the always-told rules applies; without it, every person is unknown.

### Crying

A baby room camera tells you when Frigate hears crying. Frigate does not listen for it unless you ask, so in Frigate's settings for that camera:

```yaml
cameras:
  nursery:            # your camera's name
    audio:
      enabled: true
      listen:
        - crying      # babies crying, sobbing, and whimpering
        - speech
```

Frigate needs the camera's audio stream for this; see [Frigate's audio detection](https://docs.frigate.video/configuration/audio_detectors). BRAM tells you once each time Frigate reports crying, at once and even in quiet hours, and your model does not look first: there is nothing to see in a sound. If Frigate does not hear it, BRAM is never told. Test it once with a recording of a baby crying near the camera.

**One switch in Home Assistant.** Camera messages are off until you turn them on: **Settings > Devices & services > BRAM > Configure > What BRAM watches > Cameras > What to tell me > Camera messages**. What a camera is for only narrows that switch (rule A10). Home Assistant writes each change from BRAM's page to its log, and shows what each camera is set to under **See one camera**.

### Your model looks at each picture

With **Your model looks at each picture** on for a camera (on its page), your model sees each sighting's picture before the message goes out, with what the camera is for, who is home, and what you taught it (rule C6):

- **Not worth it:** if the model is sure, from a clear picture, that there is no person, package, or vehicle that matters, such as a cat, a duck, a shadow, or your own car parked, nothing is sent. The sighting is still listed with its picture and why.
- **A package:** if the model sees a package on a front door camera, you are told "A package at" that camera.
- **Urgent:** if the model sees someone trying a door or breaking in, the message goes out even in quiet hours, saying it looks urgent.
- **Unsure:** a small, dark, or blurry picture proves nothing, so the message goes out by the rules alone. So does one the model is slow with: an always-told message waits at most 20 seconds, any other at most 45.

Your model needs a real picture to tell a duck from a person. Turn on **snapshots** for each camera in Frigate; without them BRAM can only show it Frigate's small thumbnail, and it then holds nothing back.

BRAM's own thinking never sends a camera sighting: it would be late and mixed with other news. It can still think about one, and that shows under **I noticed** on Home.

### Advanced

On a camera's page, **Advanced** has:

| Setting | Does |
|---|---|
| Where counts | Frigate zones, such as porch or driveway. With zones chosen, a person or car outside them is left out, so a person on the street is not at your door. None: the whole picture. A camera that moves is better taught than zoned |
| Doors it looks at | For a person at a door that is open or unlocked. A door or lock that is unavailable never counts as open |
| Describe what it sees | Words your model reads with every picture from this camera; see [Teach BRAM a camera](#teach-bram-a-camera) |
| Stop watching this camera | Drops its events and picture from BRAM |

## Fewer messages

### A parked car seen again

A camera that moves, or Frigate losing sight of a parked car for a moment, makes the same car a new event. After BRAM tells you about a car on a camera, another car there within 6 hours is taken as the same one still parked: it is listed in the camera's story under Findings, not sent. Your own cars are better taught: answer **Doesn't matter** once, as in [Teach BRAM a camera](#teach-bram-a-camera).

### Your own driveway, not the neighbors'

Frigate sees everything in the picture, so a person in the neighbors' driveway is still "a person". Two ways to fix that, best first:

1. **Draw a zone in Frigate** over only your own driveway, porch, or path (Frigate's settings, the camera, **Zones**). Then on the camera's page on BRAM's page, under **Advanced > Where counts**, choose that zone. Anything outside it is never told.
2. **Teach it.** For a camera that moves, zones do not stay put. Answer **It matters** or **Doesn't matter** on what it saw; see [Teach BRAM a camera](#teach-bram-a-camera). Things you said were not news before 0.47 are listed under **Settings > Cameras > Not news, from before**, each with **Tell me again**.

- **Same thing, once.** A person or package already told about on that camera is not told again for 30 minutes. Change it with **Not again on the same camera for**.
- **One moment, once.** One person walking past several cameras within 2 minutes is one message.
- **Quiet hours** hold a stranger or a package, noted in Findings, but not a person while away or at night.
- **Stop these** on the message stops that kind on that camera, such as people at the front door. **Allow stopped messages** and suggestions from what you do work as for other messages. See [How often BRAM tells you](watching.md#how-often-bram-tells-you).
- At most 30 camera messages a day.

## The message

The camera, who Frigate recognized, what is true in the rest of the home, and the zones, such as "Someone at front door, and it's night. In porch." With the [Frigate integration](https://docs.frigate.video/integrations/home-assistant) installed in Home Assistant, it shows Frigate's picture of the event: its snapshot, or its smaller thumbnail when snapshots are off for that camera in Frigate. Turn snapshots on in Frigate for a better picture. Tap it to open the finding on BRAM's page. With **Describe** on, your model's words are added when they are ready in time, such as "A delivery driver left a box on the porch."

Every camera message has a picture. Without the Frigate integration in Home Assistant there is none to give, so the message says so: "No picture: add the Frigate integration to Home Assistant."

It has three buttons, the most an Android phone shows: **It matters**, **Doesn't matter**, and **Stop these**.

## Teach BRAM a camera

Your model learns your home from you, two ways. Both need **Describe** on for the camera.

**Does it matter?** On a camera's page, under **What it saw**, each sighting has **It matters** and **Doesn't matter**. Choose one, then say what it was, such as "my Tesla" or "a person on the sidewalk", and select **Teach BRAM**. Camera messages on your phone have the same two buttons, without the box.

- **It counts on every camera.** Your car is your car wherever it is seen. Your model reads every answer with every picture, this camera's last.
- **Only from a picture your model saw.** If your model has not described the sighting yet, there is nothing to learn from, and the answer is refused: try again in a minute.
- **What you taught it** on each camera's page lists that camera's answers in plain words, each with **Forget**.

**What it sees.** Under **Advanced** on a camera's page, **Describe what it sees** takes words your model can spot in any picture, wherever the camera points, which matters for one that moves:

> Ours: the concrete driveway with the basketball hoop, the white truck, the black mailbox. Neighbors': the house with the red door and its gravel driveway. The street: people walking there.

**Then BRAM tells you less.** With your model looking, a sighting that is only something you said doesn't matter is held, if the picture is clear:

- It shows **Held** on the camera's page, with why and the picture, and is written in the camera's story under **Findings**.
- If the model is unsure, slow, or down, you are told as usual.
- A person while everyone is away, at an open or unlocked door, or at night is never held, whatever the model says.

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
| Settings > Cameras | Each camera as a tile; tap one for its own page: what it is for, what it saw with **Sent** or **Held** and why, and what you taught it ✅ |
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
   - `https://frigate.example.com`, with no port, is Frigate behind your own reverse proxy, on port 443 like any website; the proxy passes it on to Frigate. Use the same viewer user. A certificate properly signed for that name is checked like any website's, so renewing it changes nothing. The name must point to an address on your own network.
2. Select **Connect** and enter your BRAM password.
3. Tap each camera's tile and select **Watch this camera**, then choose what it is for.

BRAM checks Frigate every 10 seconds. A camera you add in Frigate shows up within 10 minutes. Each watched camera shows its latest event in **Looking at** on Home, and under Settings with Frigate's snapshot, or its thumbnail when snapshots are off in Frigate, or else the camera's latest frame. If Frigate stops getting a picture from a camera, it says so, and never treats it as nothing there. Turning a camera off drops its events and picture from BRAM. **Disconnect** forgets the address, login, and choices.

If BRAM stops reaching Frigate, such as after Frigate's address or certificate changes, camera messages stop with it. Once it has been down 5 minutes, you are told once: "Camera messages are stopped", with the reason and where to fix it. You are told again when Frigate is back. If you have a [monitor](watching.md#monitors-1) for the same machine and it already told you, this message is not sent too.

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
| In Home Assistant, Configure > What BRAM watches > Cameras > What to tell me | **Camera messages**, and **Not again on the same camera for** | Off; 30 minutes |
| What is it for, for each watched camera | Front door, Driveway, Yard or outside, Inside, Back yard, Baby room, Garage (inside), Pool, Side gate or entry, or Don't tell me. See [What each camera is for](#what-each-camera-is-for). Only narrows what is on in Home Assistant | What its name suggests |
| Advanced, for each watched camera | The Frigate zones that count, and the doors and locks it looks at | Whole picture; none |
| Your model looks at each picture | For each watched camera: the sighting's picture goes to your own model | Off |
| Let the cloud model see camera pictures | Only if you also use a cloud model | Off |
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
| 7. Your model looks | Each picture checked before the message goes out: animals held, packages seen, urgent raised | ✅ 0.89 |
| 8. One page per camera | What each camera is for; what it saw, sent or held and why; teaching that counts on every camera | ✅ 0.90 |
