# Using BRAM

What you see and do with BRAM day to day.

On this page: [Using BRAM day to day](#using-bram-day-to-day) · [BRAM's Home page](#brams-home-page) · [Findings](#findings) · [History and trends](#history-and-trends)

## Using BRAM day to day

You have installed both halves of BRAM: the integration in Home Assistant and the server in Docker. This page walks you through the first days, in the order most people need. Each part links to a page with the full detail. If you have not installed BRAM yet, start with [Installing](installation.md#installing-1).

BRAM watches, tells, and talks. It controls only lights and switches, when you ask, and starts an oven only after you tap Approve on your phone. It does not replace certified smoke, CO, or security alarms.

### 1. The setup guide

The first time you sign in to BRAM's page, its setup guide opens. It asks one thing at a time, with the answer it recommends already picked, and sets everything for you, here and in Home Assistant:

1. **Connect Home Assistant:** select **Get code**, enter it in Home Assistant under **Settings > Devices & services > Add integration > BRAM**, then **Check again**.
2. **Which phones should I message?** The phones with the Home Assistant app.
3. **What should I watch?** Room by room, what BRAM picked in each: every door, window, lock, and safety sensor, the thermostat, the stove, and one temperature, one humidity, and one motion sensor. Tap one to turn it off, or open a room's "more" to add a light or anything else. For the full list, use Home Assistant: **Configure > What BRAM can see**.
4. **Your AI model.**
5. **How smart should I be?** History, memory, thinking on its own, learning your routines, and asking you questions, each Yes or No.
6. **Your cameras:** what each one is for, if Frigate is connected.
7. **When is night?** Quiet hours follow it.
8. **Should I turn lights on and off when you ask?**
9. **Ready:** a summary, then **Set it all up** and your password. Every check for what you share is turned on, and Home Assistant writes each change to its log.

**Finish later** closes it; run it again any time from **Settings > Homes > Run setup**, or say "help me set up" in chat, which also tells you what is left.

The rest of this page is the same, done by hand, for when you want to change one thing.

### Pair by hand, and Quick setup

1. On BRAM's page (`https://SERVER:8765`), go to **Settings > Connect a Home Assistant** and press **Get code**.
2. In Home Assistant, go to **Settings > Devices & services > Add integration > BRAM**. Enter the server's address, port `8765`, and the code. The code works once, for 10 minutes.
3. Open **BRAM > Configure > Quick setup**.
   - **Phones that get everything**: pick your phone.
   - The page lists the important things BRAM would share, such as people, locks, doors, and safety sensors. Put anything you do not want to share under **Leave these out**.
   - The switches below are on: unlocked at night, left open, offline, problems with Home Assistant, 3D printers (if any are found), history, and an 8 AM daily summary. Turn off what you do not want.
   - Press **Submit**. Nothing is shared until you do.
4. On BRAM's device page, check that **BRAM Server** says **Connected**, and press **Send test message**. It should reach your phone.

Quick setup is a starting point. You can change every part of it later, one page at a time.

Home Assistant's settings windows close when you save. Open **Configure** again for the next page.

### 2. Choose your devices

BRAM sees only what you share with it. **Configure > What BRAM can see** has five choices:

| Choice | Use it to |
|---|---|
| **Suggestions** | Add the important things BRAM cannot see yet, such as locks, doors, and safety sensors |
| **Add by type and room** | Add everything of a type, such as lights or motion, in the rooms you pick |
| **Add devices** | The easiest way. Pick devices, such as a washer, a lock, or a weather station. BRAM keeps the readings it understands, then shows them all checked; uncheck any you do not want |
| **Single sensors** | See everything you share, by type, and add or remove one sensor at a time |
| **People's rooms** | Fix a person who shows the wrong room. Usually not needed |

Share everyone who lives in the home. BRAM decides the house is empty only when every person it can see is away, so a missing person makes "away" wrong.

To get the outside temperature on Home and in History, share a temperature sensor in your yard or on your porch, or a weather entity, such as `weather.home`. It is under **Thermostats, temperature, humidity, and weather**.

See [Devices](settings.md#devices) for what each group covers.

### 3. Turn on what BRAM watches

Leak, smoke, CO, gas, and heat alerts are always on for the safety sensors you share. Everything else is off until you turn it on, under **Configure > What BRAM watches**:

| Page | What it watches |
|---|---|
| **Home Assistant and security** | Failed integrations, repeating errors, low batteries, offline devices and ones that keep dropping off, stuck or chattering sensors, broken automations, old backups. Also the security check, every 10 minutes, which tells you about new devices on your network. Home Assistant only sees its own network; to see every network and VLAN, [connect your router](watching.md#connect-your-router). See [Problems with Home Assistant](watching.md#problems-with-home-assistant) and [Security check](watching.md#security-check) |
| **Locks, doors, and windows** | Locks, doors, windows, garage doors, and motion. See below |
| **Temperature and humidity** | Too hot, too cold, near freezing, and humid, with your own limits in your home's unit. Under **Leave out these devices**, pick sensors that are outside, or meant to be hot or cold; every reading of each is left out |
| **Cameras** | A person while everyone is away, at an open or unlocked door, or at night; a person Frigate does not know; packages; cars that stay in your driveway. See [Cameras](#cameras) below |
| **3D printers** | Prints finishing, failing, or pausing, and heaters left on. See [3D printers](watching.md#3d-printers) |

![The Watching menu in Home Assistant, with its five pages and Back](images/watching-menu.png)

The locks and doors page, titled **Locks, doors, windows, and motion**, is in three groups. Night hours are under **People and times** (step 4):

| Group | Settings |
|---|---|
| **Locks** | **Unlocked at night**, and **A lock or door sensor goes offline** |
| **Doors and windows** | **Left open**, and how many minutes that means. Which kinds count: doors, windows, garage doors and gates. **Open at night**, and **Open while heating or cooling** |
| **While everyone is away** | **A lock unlocked, or a door or window open**, and **Motion**. Every door and window counts here. Pets can set off motion |
| **Learned from your home** | **Something unusual for this time of day**: told when a door, window, garage door, or lock has been open or unlocked for 10 minutes at an hour it never was in the last 4 weeks, or an indoor temperature, humidity, or power reading has been far from everything it was at this hour for 20 minutes. Needs history. See [Unusual hours](watching.md#unusual-hours) |

Turn off **Count windows** if you sleep with windows open.

**3D printers start switched off.** Even with **Watch 3D printers** on, BRAM watches, shows, and mentions only the printers you switch on, one by one, on the same page.

See [How BRAM watches your home](watching.md#how-bram-watches-your-home) for every rule and how long each waits.

#### Cameras

BRAM watches cameras through [Frigate](https://frigate.video). Only BRAM's server talks to Frigate, and it only reads.

1. On BRAM's page, **Settings > Cameras**: enter Frigate's address, such as `http://HOST:5000`, or its login port `https://HOST:8971` with a Frigate user that can only view. Select **Connect**.
2. Tap each camera's tile, select **Watch this camera**, and choose **What is it for?**: Front door, Driveway, Yard or outside, Inside, Back yard, Baby room, Garage (inside), Pool, Side gate or entry, or Don't tell me. See [What each camera is for](cameras.md#what-each-camera-is-for). Their latest events show in **Looking at** on Home, and new ones open a window over the brain.
3. On the same page, turn on **Your model looks at each picture**, so animals and your own parked cars are held back.
4. In Home Assistant, **Configure > What BRAM watches > Cameras > What to tell me**: turn on **Camera messages**.
5. Teach it: answer **It matters** or **Doesn't matter** on what a camera saw, on its page or on your phone. See [Teach BRAM a camera](cameras.md#teach-bram-a-camera). For a camera that sees the street, zones under **Advanced** leave passing people and cars out; see [Your own driveway](cameras.md#your-own-driveway-not-the-neighbors).

Your model also describes what happened; see [Descriptions](cameras.md#descriptions-from-your-model). Then you can also ask it in chat, such as "Is anyone on the porch?", and add the [BRAM camera card](cameras.md#the-bram-camera-card) to a dashboard.

For a picture in each phone message, install the [Frigate integration](https://docs.frigate.video/integrations/home-assistant) in Home Assistant. Turn on snapshots in Frigate for a sharper one; without them, the message uses Frigate's thumbnail. See [Cameras](cameras.md) for every rule.

#### Getting back

The **What BRAM can see** and **What BRAM watches** menus each end with **Back**. Choose it to return to BRAM's main settings.

### 4. People and times

**Configure > People and times** is everything about who is told, and when, on one page. Every other page uses these hours.

| Group | Settings |
|---|---|
| **Who is told** | Phones that get everything, phones that get safety alerts only, and **Also use Telegram and ntfy** if nobody answers a safety alert in 5 minutes. Problems with Home Assistant, the security check, printers, and suggestions go only to administrators' phones. See [Who gets what](watching.md#who-gets-what) |
| **Night hours** | When night starts and ends, with separate Friday and Saturday hours if you want them. **Also night while any of these is on**: a helper you turn on at bedtime, such as `input_boolean.asleep`, makes it night while it is on, and [Learning](watching.md#learning) counts your nights from it |
| **Quiet hours and summary** | Quiet from and until; **Also tell me about important things during quiet hours**; and the daily summary time |

Quiet hours hold routine messages. Left empty, they follow your night: the night hours, and while your asleep helper is on. To never be quiet, set **Quiet from** and **Quiet until** to the same time. Safety alerts, and locks and doors at night or while everyone is away, are never held. Every finding has a level, shown under Findings: **Urgent**, **Important**, or **Routine**. With **Also tell me about important things during quiet hours** on, important ones also come during quiet hours, such as an integration that failed, a full disk, a failed print, or someone failing to sign in.

Some messages have buttons. To see them, expand the message: drag it down on Android, or press and hold it on iPhone.

| Button | Does |
|---|---|
| **Acknowledge** | Stops a safety alert repeating, for everyone. On the phone, or under **Findings** on BRAM's page |
| **Stop these** | No more of this message from this device. Undo with **Allow stopped messages** on BRAM's device page |
| **Less often** | At most once a day. Offered from the third time in a week |

Tap the message itself to open it on BRAM's page, under **Findings**, with its story and the same buttons. Your phone must be able to reach the server at the address you used when pairing. The first time, its browser may warn about BRAM's own certificate.

See [Alerts and messages](watching.md#alerts-and-messages) and [How often BRAM tells you](watching.md#how-often-bram-tells-you).

<!-- screenshot needed: a BRAM phone message expanded to show Stop these and Less often -->

### 5. BRAM's Home page

Open `https://SERVER:8765`. Home shows what BRAM sees and what it is doing.

- **The brain** is in the middle, with your home's systems orbiting it: Home Assistant, people, security, safety, climate, lights, printers, messages, and learning. When something happens, that system flashes and a pulse runs into the brain.
- **Screens** run down both sides: Today, House, System, Watching, Climate, Needs you, What I did, and others. A screen with nothing to show stays hidden.
- **A closer look**: click a system on the orbit, or the House, System, 3D printers, Climate, or What I did screen. Its detail opens over the brain. **Escape** or **Close** puts it away.
- **Fold a screen**: click its tab to fold it down to just the tab, and again to open it. This browser remembers which are folded.

**Needs you** lists what wants your attention. Each finding there has buttons:

| Button | Does |
|---|---|
| **Story** | Opens that finding under Findings, with each step, including messages to your phone |
| **Stop these**, **Less often** | The same buttons your phone was given for that message, when it had them |
| **Hide** | Takes it off the list until it happens again; then it is back. It does not change what is sent to your phone. Hidden findings are under **Findings > Show > Hidden** |

Along the bottom are Findings, History, Messages, Mood, Settings, and Log, with the box to talk to BRAM in the middle, and **Home Assistant** if you added your dashboard's address (see [A wall screen](installation.md#9-a-wall-screen-optional)).

See [BRAM's Home page](guide.md#brams-home-page) and [Findings](guide.md#findings).

### 6. Keep history

BRAM's history is off until you turn it on. Go to **History** on BRAM's page and press the big **Start keeping history** button, then enter your password.

From then on, BRAM saves each reading every minute, and every door, lock, motion, and presence change. It stays on the server. Without it, BRAM has no trends, no climate graph on Home, and nothing to learn from. With it you can ask "How long did the AC run each day?" and see each print under **History > 3D prints**.

This is not the same as **History of shared devices** under **Configure > Privacy**. That one lets BRAM read Home Assistant's own history, to answer questions such as when a door last opened and to bring in past temperatures.

See [History and trends](guide.md#history-and-trends).

![The History page while history is off, with Start keeping history](images/history-off.jpg)

### 7. Learning

Learning suggests better night hours and a better left-open time, from what your history shows. It needs **Keep history** on. Turn it on under **Configure > Learning > Learning is on**. The page shows how many of the 14 nights it needs have been found.

When BRAM has a suggestion, your phone gets a message. Tapping it opens BRAM's review page in the Home Assistant app, at `/bram-review`, with what BRAM noticed and each setting now and after. Only a Home Assistant administrator can open it or answer. Nothing changes until you approve.

See [Learning](watching.md#learning).

![The review page in the Home Assistant app, with two suggestions waiting](images/review.jpg)

### 8. Blueprints

BRAM's blueprints install themselves. Find them under **Settings > Automations & scenes > Blueprints**: **BRAM scheduled check** asks a yes-or-no question on a schedule and tells you only on yes, and **BRAM house summary** sends how the home is doing at a time you choose. They need **BRAM Assist** and a model on the server.

See [Blueprints](chat.md#blueprints).

### 9. Chat and voice

- **On BRAM's page:** type in the box at the bottom of Home. First choose a model under **Settings > Model**. See [Chat](chat.md#chat).
- **In Assist:** under **Settings > Voice assistants**, choose **BRAM Assist** as an assistant's conversation agent.
- **In Telegram:** set up Telegram on BRAM's **Messages** page and check **Let me chat with BRAM here**.
- **Voice:** under **Settings > Voice**, press **Set up voice**. Then hold **Hold to talk** on Home, and turn on **Speak answers** to hear the reply. See [Voice](chat.md#voice).

Chat answers from what you shared. It lists the readings it used under each answer, so check important ones. It controls only lights and switches, when you turn on **Control**, and offers to start a shared oven, which you approve on your phone; see [Control](chat.md#control).

To have BRAM remember things, such as who the neighbors are, turn on **Settings > Memory**, then say "Remember that...". See [Memory](chat.md#memory).

To have BRAM think by itself, not only when you ask, turn on **Settings > Model > Let BRAM think on its own**. See [Thinking on its own](#thinking-on-its-own).

### 10. Updating

| Part | How |
|---|---|
| Integration | **Settings > Updates** (HACS on versions before 2026.11): update **BRAM**, then restart Home Assistant |
| Server | Download the new `ghcr.io/imcharlieb/bram-server` image and recreate the container, however you run Docker. Docker Compose: `docker compose pull`, then `docker compose up -d`. Portainer: recreate the container with **Re-pull image** on. Unraid, Synology, and others: their own update or re-pull button. Each update leaves the old image on disk; remove old images now and then with `docker image prune`, which deletes no data |

Update both, and keep them on the same version. Each release in [Changes](../CHANGELOG.md) says which halves changed. When the versions differ, BRAM warns you on its page and in Home Assistant's Repairs. See [Installing](installation.md#updating).

After updating the integration, if a Configure page is blank, refresh the browser with Ctrl+F5.

## BRAM's Home page

Home is your look into what BRAM sees and what it is doing. It is not a dashboard of every device: Home Assistant has those.

In the middle is BRAM's brain, a 3D hologram of glowing points that builds itself when the page opens, standing on a projector and turning slowly. Signals ripple across it, faster while it thinks; while it speaks, a synth equalizer rises out of the projector; the projector turns amber or red when something needs you. Everything BRAM watches orbits it as a small hologram of what it is, each joined to the brain by a line with data flowing in: a house for Home Assistant, a head for people, a padlock for security, a fire extinguisher for safety, an air conditioner for climate, a bulb for lights, a 3D printer, a stove, a server rack for your monitors, a router, a security camera, a chip for your model, a phone for messages, and a graduation cap for learning, each with a short reading. One that needs you turns amber or red. When something happens in one of them, it lights in that system's color, and the part of the brain its line runs to glows: the back for what cameras detect, the right side for people, deep on the right for doors and locks, the brainstem for safety, underneath the middle for climate, deep inside for learning, the strip over the top for lights and printers, just behind it for Home Assistant's other sensors, your monitors, and the router, low on the left front for messages, and the front for your model. A part also stays lit for as long as something is going on there: red while something is down or alarming, such as Home Assistant not linked, amber while something needs you, such as a door open or a printer's reminder, and its own color while it is busy, such as lights on, heating or cooling running, a print going, a burner or the oven on, a camera seeing something, or a message just sent. On a device that cannot show 3D, or if you choose **Threads of light** under **Profile > Look > Brain**, the brain is a knot of light threads with the systems around it as dots. A card saying what happened, with its room on a tab (not for motion ending), appears in one of four places around the brain, stays a few seconds, and goes.

The version also shows next to BRAM's name at the top of every page. The title on Home shows what is running: the BRAM Server's version, and BRAM's in each connected Home Assistant. It turns amber when they differ in features, such as 0.40 and 0.41; update both. A fix on one side only, such as 0.40.3 and 0.40.4, is fine.

Along the bottom is the command bar: Findings, History, and Messages on the left, Mood, Settings, and Log on the right, and the chat box in the middle, with **Send**, and with [voice](chat.md#voice) set up, **Hold to talk** (the microphone) and **Speak answers** (the speaker) as icons inside it.

### Alerts over the brain

When something needs you, a window opens over the brain, like a screen in a command center: see-through, with cut corners, a glowing edge, and its label on a tab. The newest is open; older ones fold down to their title, and clicking a title opens that one:

| Window | When | Closes |
|---|---|---|
| Red | A safety alarm, a safety alert, a finding that matters most, or Home Assistant not connected | Only when you close it with **×**, or when it is over |
| Amber | Another alert or finding that needs you, or a person on a camera | After 30 seconds |
| Cyan | Another camera event, or a monitor answering again | After 15 seconds |

A camera window opens only for an event BRAM told your phone about, or held for quiet hours, under your [camera messages](cameras.md#what-each-camera-is-for). Every other event only updates **Looking at**, where tapping a camera opens its window. A camera window asks **Does it matter?**: see [Teach BRAM a camera](cameras.md#teach-bram-a-camera).

A finding's window has the same **Story**, **Stop these**, **Less often**, and **Hide** as under **Needs you**. A camera's window shows Frigate's picture. Windows open only for what is new while the page is open; what was already there is listed under **Needs you**.

BRAM learns by itself which findings are not worth a window, with nothing for you to answer. A finding is still listed under **Needs you**, with why, but opens no window when, in the last two weeks:

| It | Such as |
|---|---|
| Fixed itself within an hour at least 2 of every 3 times, at least 3 times | A car that goes offline when it sleeps |
| Came up 6 times or more | The same error over and over |
| Was hidden by you twice | Something you keep hiding |
| Was told to your phone 5 times with nothing done | |

Safety alerts, silent sensors, anything urgent, and anything new always open a window. This changes only BRAM's page: what reaches your phone stays the same. At most three are open at once. Cameras share one window: a new camera event replaces the last one, so several cameras at once never pile up.

While something needs you, rings keep going out from the brain: red and often for safety and the most important findings, amber now and then for the rest. While BRAM is thinking about a chat answer, arcs sweep around the brain.

Inside the brain a geodesic sphere turns, and around it rings of glowing dots ripple; when BRAM speaks they wave with its voice. When it answers you, its name forms in the middle from glowing dots and stays while it speaks, then drifts apart. Every few seconds a line draws out from the brain to one of your room readings, such as **LIVING ROOM 74°**. Moving between pages, the panels fold into a line and the new ones unfold one after another; with reduced motion set on your device, they simply appear.

Under the brain is what BRAM is saying, written out as it says it, and what it is doing now: **Watching**, **Listening**, **Thinking**, or **Speaking**. The ring around the brain moves with its voice. With [voice](chat.md#voice) on, the ring follows the real sound, both when BRAM speaks and while you hold to talk.

Screens down both sides each have a tab. Point at one, or tab into it, and it lights up.

| Screen | Shows |
|---|---|
| **Today** | The date and time |
| **House** | Your rooms, taken from Home Assistant's areas. A room lights up when someone moves there, turns amber when a door or window in it is open, and shows who is in it. With a [floor plan](#your-floor-plan), your own house's layout, with each room lit in its place |
| **System** | How much BRAM can see, how much is shut and locked, nights learned, and messages sent today. Below that, each link to Home Assistant and your monitors, and why one is down |
| **Monitors** | Each of your [monitors](watching.md#monitors-1): up, down with why, or checking. **Manage** opens them. A monitor going down opens a red window; coming back, a cyan one |
| **3D printers** | Only while a print is running or paused: progress, time left, file, and nozzle, bed, and chamber temperatures against target. See [3D printers](watching.md#3d-printers) |
| **Watching** | What BRAM is watching right now: a door left open with the minutes until you are told, a print until it finishes, and **Night mode** while it is night or your asleep switch is on. Each says why |
| **Looking at** | With [cameras](cameras.md) connected, each camera's last event; tap one to open its picture in a window. Without them, how to connect Frigate |
| **Climate** | Outside temperature, from temperature sensors in your yard or on your porch, or else from a weather entity you share with BRAM, such as Pirate Weather's; the last 24 hours inside and outside; and how long each thermostat has run today. Needs [Keep history](guide.md#history-and-trends). Without either, it says to share one |
| **Needs you** | Safety alarms, open alerts, and open [findings](guide.md#findings) that matter, each with what to do. A finding has **Story**, which opens it under Findings; **Stop these** and **Less often** when your phone was given them (see [How often BRAM tells you](watching.md#how-often-bram-tells-you)); and **Hide**, which takes it off the list until it happens again but does not change what is sent to your phone. Hidden findings are under **Findings > Show > Hidden** |
| **I noticed** | What BRAM [thought on its own](#thinking-on-its-own), if you turned that on, and patterns: something [unusual for this time of day](watching.md#unusual-hours), heating or cooling [working harder](#working-harder) than it used to, a room sensor that reads warmer or cooler than its thermostat over the week, how many nights are learned and the main reason nights did not count, and things not reporting |
| **What I did** | What BRAM told your phone, held back, or was told to stop today, and why something was held. See [How often BRAM tells you](watching.md#how-often-bram-tells-you) |

Screens with nothing to show stay hidden. When a side has more than fits, scroll it. Click a screen's tab to fold it down to just the tab, and again to open it; this browser remembers which are folded.

With history off, **Climate** has **Turn on history**, which goes to the History page.

### Thinking on its own

Off until you turn it on: **Settings > Model > Let BRAM think on its own**. Then BRAM's model looks over your home every 15 minutes, and about 2 minutes after a door, lock, or person changes, never more often than every 5 minutes. It sees what chat sees: your shared devices, who is home, rooms, what is unusual for the hour, heating or cooling working harder, findings confirmed in the last 6 hours, and what it thought and told before. A device's live state always wins over an older finding.

- **What it thinks** shows on Home under **I noticed**, marked **(a guess)** when it inferred it rather than saw it. The front of the brain glows while it thinks. Ask in chat: "What are you thinking?"
- **What it thinks is worth telling you** goes to your phone as **BRAM thinks**: an ordinary message, sent at once or not at all. Only something wrong, risky, or that you must act on counts; normal life, such as cooking or lights on, never does. Before anything is sent, BRAM reads the house again and your model checks the message is still true and worth interrupting you for; if not, or if it cannot check, nothing is sent and the thought shows on Home marked why. The stove and the cameras have their own checks, so thinking never messages about them. Quiet hours hold it back, at most one an hour and 6 a day go out, the same thing is not told twice in 12 hours, even across a restart or update of the server, and [learned quieting](watching.md#learned-by-itself) tells you less about what keeps coming to nothing.
- **It never acts.** It cannot turn, lock, or open anything, and safety alerts never depend on it. Its words are only a message.
- **The model you chose does the thinking.** With your own model, nothing leaves your network. With a cloud model, a summary of your home goes to that service every time it thinks.
- Needs Home Assistant's BRAM and the server both on 0.79.0 or later for the phone messages.

### Your floor plan

Home's House screen shows your rooms as tiles until you give it your layout: **Settings > Floor plan**.

1. **Choose a picture**: a builder's plan, a phone photo of a sketch, or a screenshot. JPEG, PNG, or WebP. A big photo is made smaller before it is sent.
2. Tap a room, then drag a box over where it is on the picture. Drag again to redraw it. The rooms are Home Assistant's areas; give a device an area there, and its room shows here.
3. **Save**.

Home then shows your plan, tilted, with each room lit in its box: a glow where someone moves, orange where a door or window is open, and a dot for each person. Rooms without a box are not shown on it. **Choose a new picture** keeps your boxes; **Remove** goes back to the tiles. The picture stays on your BRAM server and is never shown to a model. One floor for now.

### Letting someone look: the diagnostics key

When something is not working and someone is helping you, they can look at how BRAM is running without signing in: **Settings > Diagnostics > Make a key**, enter your password, and give them the key. It is shown once.

- **It only reads**: the version, what is connected (Home Assistant, the model, Telegram, ntfy), the server's recent warnings, the log, open findings, open alerts and what is waiting to be sent, and your settings.
- **It never shows** conversations, memories, pictures, or reminders and watches in your own words. Every token, password, and key is blanked, even inside a log line.
- **It stops working after 7 days**, or at once with **Remove**. Making a new key ends the old one. Each read is in BRAM's **Log**, and the page shows when it was last read.

They read `https://BRAM-ADDRESS/api/diagnostics` with the header `Authorization: Bearer` and the key.

### Questions from BRAM

Off until you turn it on: **Settings > Model > Let BRAM ask me questions**. BRAM then keeps what it would rather ask you than guess:

| It asks | Your answer can be | What changes |
|---|---|---|
| About a routine message that keeps going to your phone with nothing done about it | Keep it, stop it, or less often | Stop and less often work like the phone's **Stop these** and **Less often** buttons, done by Home Assistant. Undo with the BRAM button **Allow stopped messages** |
| About a device that has not reported for 3 days or more | Still using it, or not any more | Not any more: BRAM leaves it out of chat from then on |
| Which room a device is in, when Home Assistant has none for it | The room, such as "the den" | BRAM uses that room in chat, so "anything on in the den?" finds it. Home Assistant is not changed |

A message already answered in Home Assistant's BRAM suggestions, with any answer, is not asked about again. Neither are Home Assistant's own small problems, such as a device offline, a low battery, a repair, or an update: they already come once a day in one message, and a device that stays offline is asked about as a device.

When it has questions, Home shows how many. In the Command look it is an amber arc under the brain, a tick for each question and the count in a ring in the middle, with **Questions incoming** under it. Tap it, and a node for each way to answer comes out of the ring: **Type**, **Out loud**, and **Telegram**. In the Classic look it is a line above the chat with the same three as buttons, **Answer here**, **Ask out loud**, and **Ask me in Telegram**:

- **Type** (**Answer here**): the first question appears in the chat. Answer it like any message.
- **Out loud** (**Ask out loud**): BRAM says each question, then listens for about 8 seconds by itself. Tap the microphone when you are done. Shown only with hearing and speaking set up under **Settings > Voice**.
- **Telegram** (**Ask me in Telegram**): the questions go to your linked Telegram, and you answer there. Shown only with Telegram linked.
- Or just say **ask me** (or "any questions?") in chat, Assist, or Telegram.

With Telegram linked, **Remind me in Telegram when questions are waiting** under the same setting sends one short message, at most once a day and never in Telegram's quiet hours, saying how many are waiting. Reply **ask me** to start. The bar on Home shows only while a question is waiting. A device is asked about only after 3 days without reporting, counted across Home Assistant restarts.

One question at a time. Say **skip** for one you would rather not answer, and **that's all** to stop; after 10 minutes without an answer it stops by itself. Each answer is said back as it is made, and nothing changes without one. A question you skipped or kept comes back after 30 days at the earliest. Smoke, gas, leak, and other safety devices and alerts are never asked about. Messages can only be answered with Home Assistant's BRAM on 0.87.0 or later.

### A closer look

Click a system on the orbit, or the House, System, 3D printers, Climate, or What I did screen, and its detail opens over the brain. It stays up to date while open. **Escape** or **Close** puts it away.

![Home with the Climate closer look open over the brain](images/home-closer.jpg)

| Click | Shows |
|---|---|
| **People** | Each person and where they are |
| **Security** | Every lock, door, and window, open and unlocked first |
| **Safety** | Every leak, smoke, CO, gas, and heat sensor |
| **Climate** | Each thermostat: what it is doing, now and set temperatures, and how long it ran today; then the rooms' own sensors |
| **Lights** | Every light, those on first |
| **Printers** | Every printer, printing or not |
| **Home Assistant** | Whether it is linked, and anything shared that is not reporting |
| **Messages** | Everything told, held back, or stopped since yesterday, and why |
| **Learning** | How many nights are learned, and what happens at 14 |
| **House** | Each room, what is happening there, and everything in it. **Draw my house** opens the [floor plan](#your-floor-plan) |
| **System** | Everything BRAM depends on, and whether it answers |

Along the bottom: Findings, History, Messages, Mood, Settings, and Log, with the box to talk to BRAM in the middle. Its answers appear under the brain, with the readings they were based on.

The page refreshes every five seconds. With your system set to reduce motion, nothing moves. On a narrow screen the side screens stack under the brain. **Profile > Look** switches to the plain look.

## Findings

Everything BRAM found and what became of it, on BRAM's page under **Findings**.

| Comes from | Examples |
|---|---|
| Safety and silent sensors | Leak, smoke, a sensor that stopped reporting |
| Locks, doors, windows, and motion | Unlocked at night, left open, open at night, open while heating or cooling, open or motion while everyone is away, offline |
| Temperature and humidity | Too hot, too cold, near freezing, humid |
| [Learning](watching.md#learning) | A suggestion waiting, and how it was answered |
| [Problems](watching.md#problems-with-home-assistant), if turned on | Failed integrations, repeating errors, batteries, offline devices, automations, backups |
| [3D printers](watching.md#3d-printers), if turned on | Finished, failed, paused, heater left on |
| [Security check](watching.md#security-check), if its regular check is on | New token, new device on your network, failed sign-in, offline camera |
| [Monitors](watching.md#monitors-1) and connection | A monitor not answering, Home Assistant not answering |
| Messages | Daily summary |

Each finding is one line, however often it happens: first and last time, how many times, whether you were told, acknowledged, or stopped it, and when it was over. **Story** shows each step, including messages to your phones. At its top, BRAM explains it, from fixed words and its own record, with no model:

| Part | Such as |
|---|---|
| **Likely cause** | The usual cause for that kind of problem: "Every device of one integration stopped at once. Usually its hub, bridge, or network is down." |
| **What to do** | The steps to take, in order |
| **How it went before** | "It happened 4 times in two weeks. It ended after about 10 minutes each time." |
| **Just before** | Other findings that started in the 15 minutes before it, which may be the real cause |

The likely cause also shows on Home, under **Needs you** and in the finding's window.

- **Hide** takes a finding off the list, and off Needs you on Home, until it happens again; then it is back. Hidden ones are under **Show > Hidden**, with **Show again**. Hide never stops a message to your phone; use **Stop these** for that. Hiding the same one again and again leads BRAM to suggest fewer messages about it; see [How often BRAM tells you](watching.md#suggestions-from-what-you-do).
- **Stop these** and **Less often** appear beside a finding whose phone message had them. See [How often BRAM tells you](watching.md#how-often-bram-tells-you).
- Home Assistant keeps up to 500 notes while the server is away and sends them when it is back. Alerts never wait for this.
- Something that ended while Home Assistant was off is closed as *No longer seen*, up to two hours after it starts.
- Locks and doors are recorded only if their rule is on, and wait the rule's time first.
- Chat knows what is open.
- Findings are kept until the home is removed. They are not history and do not need **Keep history**.


## History and trends

BRAM can remember what your shared devices did, in its own database. Off until you turn it on: while it is off, the History page on BRAM's page starts with **Start keeping history**. Press it and enter your password. **Keep history** below it turns it off again.

It records as things happen: each reading every minute, and each change when it happens. Nothing from before you turned it on is recorded, except the past readings below.

Without it, BRAM has no trends, no climate graph on Home, and nothing to learn from. [Learning](watching.md#learning) reads its quiet nights and door times from this history, so it needs **Keep history** on.

### What it keeps

| Kind | Detail |
|---|---|
| Readings | Every shared sensor with a number, thermostats' current temperature, and weather: sampled each minute, kept as low, average, and high for every 5 minutes and every hour |
| Heating and cooling | Each run: start, end, action, mode, preset, fan, what it was set to, inside and outside temperature. Changing the setting starts a new line |
| Changes | Doors, locks, motion, people, lights, and other on or off devices |

- A device that is unknown or disconnected is recorded as unknown, never as its last value.
- Outside temperature comes from your own temperature sensors outside, since they read your yard itself: those in an area or with a name that says yard, porch, patio, deck, garden, driveway, balcony, terrace, lawn, outside, or outdoor. With more than one, it is their average. Without any, a shared weather entity counts instead, from any weather integration, such as Pirate Weather or Met.no. With both, the weather is never averaged in: the climate dial has its own green ring for it, so you can see what the weather says it should be. The dial has a ring each for outside (orange), the weather (green), inside (blue), and each outbuilding, such as the shed, and the graph beside it has a line for each in the same color. Those outside sensors never count toward the inside average.
- A shed, garage, workshop, barn, greenhouse, attic, or crawl space, by its area or name, is not the house: its temperature never counts toward the inside average, nor outside. On Home, the **Climate** card has one dial with a ring each for **Out**, **In** (the house), and up to two such places, such as **Shed**.
- Run times need a thermostat that reports what it is doing. Some report only their mode; BRAM cannot tell when those run.
- A run BRAM did not see all of is marked **not all seen**.

### Past readings

If **History of shared devices** is on in Home Assistant, under **BRAM > Configure > Privacy**, BRAM brings in the hourly averages Home Assistant already keeps for those sensors, and each energy or water meter's reading at the end of every hour. Heating and cooling runs have no past to bring in.

### Energy and water

**History > Energy and water** lists each energy, power, and water meter you share: what it used today, yesterday, in the last 7 days, and in the 7 days before that, and the change between them. The last 7 days are the 7 full days before today, so half a day never looks like less.

- A meter, such as kWh, Wh, gallons, liters, or cubic meters, counts what went by each hour. A meter that starts again from zero is counted from where it restarted, not as a loss.
- A power reading in W or kW with no meter of its own is worked out as energy over each hour it was seen, marked **from power**. A plug that has both, such as Washer power and Washer energy, is counted once, by its meter.
- The 7 days before show **not all seen** until BRAM has two full weeks of that meter. With past readings brought in, that is right away.
- Ask in chat: "How much energy did we use this week?" or "Did we use more water than last week?"

### Working harder

BRAM watches whether each thermostat's heating or cooling runs longer than it used to for the same weather. For each day, it divides the run time by how far the outside was from the setting: hours of cooling for each degree it was warmer outside than the setting, or of heating for each degree colder. When the last 7 full days come to at least 30% more than the 4 weeks before, Home shows it under **I noticed**: "Living room AC ran 40% longer cooling for the same weather in the last week than in the 28 days before. A dirty filter or a failing part can do this." Ask in chat too: "Is the AC working harder?"

- A hotter week is not working harder: the run time is measured against the weather.
- Only days that were a real test count: at least 3 degrees between outside and the setting, and fully seen. It needs 3 such days in the last week and 10 in the 4 weeks before.
- It needs a thermostat that reports what it is doing, and the outside temperature. It never sends a phone message. Code works it out; no model is involved.

### Two sensors in one room

BRAM compares each thermostat's own sensor with other temperature sensors in the same Home Assistant area, at the same moments. Share both, and put both in the area.

### Ask

"How long did the AC run each day?" "Is the bedroom thermostat reading right?" "How much power did we use this week?" Answers list the measured numbers below.

### Space

At 80% of the limit BRAM asks you what to remove, by Telegram or ntfy if set up, and in [Findings](guide.md#findings). At the limit, if you have not answered, the oldest 5-minute readings are removed; their hourly ones stay, and you are told. Nothing else goes without you.

### Clean up

**History > Clean up** lists every device with its size, biggest first. Choose devices, what to do, and how old, and press **Make the list**. BRAM shows exactly how many entries would go. Nothing changes until you press **Confirm** and enter your password, within 10 minutes.

| Choice | Does |
|---|---|
| Shorten to hourly | Removes 5-minute readings and keeps hourly ones |
| Delete | Removes readings, hours, changes, and runs |
| Stop keeping | Records nothing more for that device; keeps what is there |
| Keep again | Undoes Stop keeping |

Or ask in chat: "delete hall motion readings older than 90 days", "shorten attic readings older than a year", "stop keeping the garage sensor", "delete motion data before June". Chat only makes the list; you still confirm it on the page. If a device or date is unclear, no list is made. Sizes by device are close estimates.

The log, findings, and Home Assistant's own history are not touched.

### Turn off or delete

Turning it off stops recording and keeps what is there. **Delete all history** removes it. Removing a home deletes its history. Space already used is reused, and the file may not shrink.
