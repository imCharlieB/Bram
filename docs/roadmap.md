# Plan


Every feature, what is built, and the order for the rest. Nothing gets built unless it is on this page, and each phase needs the owner's approval before it starts. Everything follows the [Hard rules](../HARD_RULES.md).

BRAM is the brain of the house: it monitors and protects it. Its job: **notice** what is happening, **remember** it, **explain** what is wrong, **tell** the right person, and **fix** what it is allowed to fix.

| Mark | Meaning |
|---|---|
| ✅ | Built |
| 🟡 | Partly built |
| ⬜ | Not built |

## The order

| Phase | Result | Depends on |
|---|---|---|
| [1. One record](#1-one-record) | Everything BRAM finds, says, and does is in its database, kept safely | |
| [2. Find](#2-find) | BRAM finds problems by itself, without being asked | 1 |
| [3. Explain](#3-explain) | Each problem comes with what happened, a likely cause, and what to do | 1, 2 |
| [4. Control and fix](#4-control-and-fix) | Lights, then repairs with a tap, then other devices, then locks | 1, 3 |
| [5. Memory](#5-memory) | It remembers you and corrections, if you want | 1 |
| [6. Cameras](#6-cameras) | It knows what cameras saw | 2 |
| [7. Learning](#7-learning) | It learns what is normal and suggests rules and automations | 1, 2, 5 |
| [8. People](#8-people) | The right message to the right person | 5, 6 |
| [9. Models and trainer](#9-models-and-trainer) | Backups, other providers, then training | 5 |
| [10. Speakers](#10-speakers) | BRAM speaks in rooms | 8 |

## Working today

| Feature | Status | More |
|---|---|---|
| Pairing, live state, rooms, people, media, pictures | ✅ | [Devices](settings.md#devices) |
| Recommended setup and suggestions | ✅ | [Configuration](settings.md#configuration) |
| Setup guide on BRAM's page: one question at a time, room by room, set in BRAM and Home Assistant | ✅ 0.99 | [The setup guide](guide.md#1-the-setup-guide) |
| One-tap fixes: a Fix it button on problem messages, such as reload an integration, turn an automation back on, or clear a solved repair; it checks it worked | ⬜ On hold |
| Setup by talking: say "help me set up" and BRAM asks the same questions with you in the conversation, out loud too, and sets it all when you say yes in the Home Assistant app or enter your password on its page. No link, no Approve message | ⬜ | |
| Leak, smoke, CO, gas, and heat alerts that repeat until acknowledged or they clear | ✅ | [Watching](watching.md#how-bram-watches-your-home) |
| Lock and door rules, silent sensors | ✅ | [Watching](watching.md#how-bram-watches-your-home) |
| Home Assistant security check, every 10 minutes or when asked | ✅ | [Security check](watching.md#security-check) |
| HA phone app, Telegram, ntfy | ✅ | [Messages](watching.md#alerts-and-messages) |
| Quiet hours, daily limits, Stop these, grouping, daily summary | ✅ | [Messages](watching.md#alerts-and-messages) |
| Monitors for things outside Home Assistant | ✅ | [Monitors](watching.md#monitors-1) |
| Chat on the page, in Assist, and in Telegram | ✅ | [Chat](chat.md#chat) |
| Chat looks up history, errors, batteries, and updates **only when asked** | ✅ | [Chat](chat.md#chat) |
| Whisper and Piper | ✅ | [Voice](chat.md#voice) |
| Personalities | ✅ | [Personality](chat.md#personality) |
| Suggested night hours | ✅ | [Learning](watching.md#learning) |
| A review page in Home Assistant for suggestions, opened from a phone message; admins only | ✅ 0.36 | [Learning](watching.md#learning) |
| Suggestions from what you do: something you hide or never act on, offered as Stop these or Less often | ✅ 0.37 | [How often BRAM tells you](watching.md#how-often-bram-tells-you) |
| Command center page, second factor | ✅ | [Security](how-it-works.md#security) |
| Reminders, and watches in your own words, set in chat | ✅ 0.101 | [Reminders and watches](chat.md#reminders-and-watches) |
| A Home Assistant button on BRAM's menu, and steps for a wall screen | ✅ 0.102 | [A wall screen](installation.md#9-a-wall-screen-optional) |
| Your floor plan on Home, each room lit in its place | ✅ 0.103 | [Your floor plan](guide.md#your-floor-plan) |
| A read-only diagnostics key for someone helping you | ✅ 0.105 | [The diagnostics key](guide.md#letting-someone-look-the-diagnostics-key) |

## 1. One record

Today the server's database logs connections, sign-ins, monitors, what the server noticed, and Telegram and ntfy messages. Since 0.24 it also holds findings, phone messages, and learned hours. Home Assistant errors are not kept yet; that is phase 2.

| Feature | Status |
|---|---|
| Server database and append-only log | ✅ |
| Every finding in one list: what, where, first seen, last seen, how often, told, acknowledged, fixed | ✅ [Findings](guide.md#findings) |
| Home Assistant sends its findings and phone messages to that list, and catches up after a disconnect | ✅ |
| Findings page: open, fixed, and ignored, with the story of each | ✅ |
| History of shared devices, off until you turn it on (rule E10) | ✅ [History](guide.md#history-and-trends) |
| Climate: every run of heating, cooling, and fan, with start, end, target, mode, preset, inside and outside temperature | ✅ |
| Readings: temperature, humidity, air quality, power, energy, and water | ✅ |
| Past readings brought in from Home Assistant's own statistics, so trends do not start from nothing | ✅ |
| Learning reads quiet nights and door times from history, the one record; Home Assistant keeps none of its own (0.34) | ✅ |
| Size limit and total size on the page | ✅ |
| Each thermostat compared with the room's other temperature sensors | ✅ |
| Size by device, and [cleaning up](#cleaning-up) by asking you or when you say so | ✅ |
| Safe to copy while running, and a check at startup that it is not damaged | ✅ |
| Delete a device's, person's, or home's history | ✅ |

Done when: every message BRAM sends can be traced to a stored finding, a restart loses nothing, a copy taken while running opens cleanly, and BRAM can answer "how long did the AC run each day last week, and at what setting?" from its own data.

### Size

Measured: 38 bytes for a reading, 55 for an event. Assuming 100 readings averaged every 5 minutes and 5,000 events a day:

| Kept | Suggested | Size |
|---|---|---|
| Readings every 5 minutes | 1 year | 400 MB |
| Readings every hour | Always | 33 MB a year |
| Events, such as doors, motion, and people | 2 years | 200 MB |
| Heating and cooling runs | Always | Under 1 MB a year |
| Findings and log | Always | A few MB a year |
| **Limit** | 2 GB, or what you set | |

Nothing is thrown away just for being old. The times above are only what BRAM suggests when it asks.

### Cleaning up

| How | What happens |
|---|---|
| BRAM asks | At 80% of the limit it lists what is biggest and least used, with sizes, such as "Hall motion: 140 MB, never used for a finding." You choose **Delete**, **Shorten**, **Keep**, or **Ask in 30 days** |
| You tell it | "Delete motion from before June" or "stop keeping the garage temperature", in chat or on the page |

- Code works out exactly what matches, how many entries, how much space, and what trends would be lost. Nothing goes until you confirm that exact list on the page. The model never deletes anything.
- Shorten turns 5-minute readings into hourly ones, so trends survive.
- If the limit is reached with no answer, only the oldest 5-minute readings are shortened to hourly, and you are told. Hourly readings, heating and cooling runs, and findings are never removed without you.
- The log of what BRAM did cannot be deleted (rule A11).

### Backups and secrets

BRAM does not make its own backups; back up the machine or volume it runs on. The database uses SQLite's write-ahead log, so a snapshot of the whole volume can be recovered. Such a backup holds the Telegram token, ntfy topics, and second-factor key, so encrypt it. BRAM does not encrypt these itself, because its key would sit in the same backup.

## 2. Find

BRAM looks by itself. Plain rules decide what is a problem. One finding per problem, told once, told again when fixed, with Stop these.

### Home Assistant health

| Finds | Status |
|---|---|
| Integration failed to start or keeps retrying | ✅ [Problems](watching.md#problems-with-home-assistant) |
| The same error repeating | ✅ |
| New repairs | ✅ |
| Low batteries, and phone battery low at night | ✅ |
| Devices or whole integrations gone offline, or dropping off again and again; temperature, humidity, and motion sensors stuck; door and window sensors chattering | ✅ |
| Automations that could not be loaded or name devices that do not exist | ✅ |
| Automations that fail when they run | 🟡 as a repeating error |
| Backups old, disk almost full, database size | ✅ |
| Home Assistant's own memory use | ⬜ |
| Updates waiting | ✅ listed only |

### Home

| Finds | Status |
|---|---|
| Unlocked at night; open or unlocked while away; left open; offline | ✅ |
| Motion while away | ✅ 0.35 |
| Open at night; open while heating or cooling | ✅ 0.35 |
| Alarm off when everyone left, or not matching who is home | ⬜ |
| Too hot, too cold, humid, near freezing | ✅ 0.35 |
| Poor air | ⬜ |
| Appliance running far longer than usual; power far from usual for the hour | ✅ 0.91, [Unusual hours](watching.md#unusual-hours) |
| A sensor that keeps flipping on and off, and something on far longer than it ever is | ✅ 0.104, [Problems with Home Assistant](watching.md#problems-with-home-assistant); long runs in [Learning](watching.md#learning) |
| One incident, not several alerts: what happened within a few minutes of each other, such as a door, then motion, then a camera, told as one possible incident, marked as a guess | ✅ 0.92, [One story](watching.md#one-story-not-several-messages) |

### Security

| Finds | Status |
|---|---|
| New admins and tokens, old tokens, failed sign-ins, login bypass | ✅ |
| Locks exposed to voice assistants, webhooks, offline locks and cameras, UPnP set up, Zigbee joining | ✅ |
| Apps with open ports or protection off | ✅ 0.48 |
| HA Cloud remote access, sign-in blocking misconfigured | ⬜ |
| New Zigbee, Z-Wave, Matter, Thread, or HomeKit device; Z-Wave locks without S2 | ✅ 0.48 |
| Z-Wave joining open; coordinator updates; Bluetooth trackers | ⬜ |
| New device on the network, from Home Assistant's network discovery and any router integration; urgent while everyone is away | ✅ 0.48 |
| Connect an OPNsense router directly, with a read-only key: every device on every network and VLAN, firmware | ✅ 0.49 |
| Other routers directly: pfSense, UniFi, OpenWrt | ⬜ |
| Router update waiting, guest Wi-Fi left on | ✅ 0.48 |
| Changed public address, new port opened, router protection off, unusual data use | ⬜ |
| Bluetooth trackers that follow you home | ⬜ |
| The model sees only counts and fixed titles from the check; addresses and device IDs removed | ⬜ |
| Beyond HGA: a new network device while everyone is away is urgent; Home Assistant backups missing or old | ✅ |
| Certificates about to expire; a security device's battery low | ⬜ |

### 3D printers

Read from the printer's own integration. One printer is one device with a section of its own on Home.

| Feature | Status |
|---|---|
| Printer found automatically: printing, paused, idle, off, with progress, time left, and file name | ✅ [3D printers](watching.md#3d-printers) |
| Nozzle, bed, and chamber temperatures against target | ✅ |
| Told when finished, failed, paused, or asking for attention | ✅ |
| Told when out of filament | 🟡 as paused or a problem |
| Heater on while idle, or temperature far below target: routine warning, and never a substitute for a smoke alarm | ✅ |
| Printer offline during a print; off when idle is normal | ✅ |
| Smoke or heat sensor in the printer's room named in the alert | ⬜ |
| Each print remembered: file, length, result, filament | ✅ |
| Power used by a print | ⬜ |
| Picture of the print, then the vision model looking for failed prints (phase 6) | ✅ 0.100, [Your model checks the print](watching.md#your-model-checks-the-print) |
| Pause a print with one tap; never start one or heat anything (phase 4) | ⬜ |
| Make a model for you to print from a description or a photo; you check it and start the print yourself (much later) | ⬜ |

### Outreach

| Feature | Status |
|---|---|
| Severity for every finding; quiet hours by severity | ✅ 0.64, [People and times](guide.md#4-people-and-times) |
| Exclude a device from one rule | 🟡 Stop these only |
| From Home and Findings: **Less often** and **Stop these**, the same buttons the phone was given, checked by Home Assistant | ✅ 0.33.0 |
| From Findings: **Acknowledge** a safety alert. Signed in is enough: it stops reminders and controls nothing | ✅ 0.100.2 |
| Longer gaps for what you mark as a false alarm; never for safety | ⬜ |
| Daily summary built from the findings list | 🟡 current states only |
| Optional model triage: may lower the priority of routine findings, never hide safety | ⬜ |

Done when: a failed integration, a dead battery, and a repeating error are each reported without being asked.

## 3. Explain

| Feature | Status |
|---|---|
| History of shared devices, 10 days | ✅ when asked |
| Each finding checked against its own record: how often, how long it lasted, and what else started just before | ✅ 0.62, [Findings](guide.md#findings) |
| Likely cause: the usual one for each kind of finding, in fixed words | ✅ 0.62 |
| Likely cause worded by the model from the record, marked as a guess | ⬜ |
| What to do, from a fixed list per problem | ✅ 0.62 |
| Ask about a finding: "why?", "what changed?", "has it happened before?" | ✅ 0.71, [Chat](chat.md#chat) |
| Energy and usage reports: each meter's use today, yesterday, and this week against last, on the History page and in chat | ✅ 0.75, [History](guide.md#energy-and-water) |
| Longer history and totals, from phase 1 | ⬜ |

## 4. Control and fix

Needs the owner's go-ahead and the second factor on. Everything not on the list is refused in code.

| Step | Feature | Status |
|---|---|---|
| 4.1 | Off switch in Home Assistant; limits; every action logged; results confirmed; "lock" can never become "unlock" | ✅ 0.68, [Control](chat.md#control) |
| 4.2 | Safety test the chosen model must pass, again whenever it changes | Not needed yet: commands are read by code, and the model cannot ask for an action |
| 4.3 | Lights and switches you share; switches that may open, unlock, or heat refused | ✅ 0.69 |
| 4.4 | Fixes with one tap: reload an integration, turn an automation back on, dismiss a solved repair | ⬜ |
| 4.5 | Fans, climate, media, scenes you pick | ⬜ |
| 4.6 | Fixes you allow without a tap, one kind at a time | ⬜ |
| 4.7 | Locks, garages, and alarms by a tap on your phone; PIN optional | ⬜ |
| | Undo: "undo that" puts back what BRAM changed in the last 5 minutes, as it was | ⬜ |
| | Streaming replies | ✅ [Chat](chat.md#chat): the answer shows, and is spoken, as the model writes it |

## 5. Memory

Optional, for the installation and per person.

| Feature | Status |
|---|---|
| Remembers across chats: the conversation carries over between the page, Assist, and Telegram, and after a restart | ✅ 0.50, [Memory](chat.md#memory) |
| Facts people ask it to remember, with who said it and when | ✅ 0.50 |
| See, correct, and delete memories | ✅ 0.50 |
| Memory per person: each person turns it off for themselves | ✅ 0.53 |
| Corrections noticed in conversation, offered to remember | ✅ 0.53 |
| Reminders you ask for in chat, kept across restarts | ✅ 0.101, [Reminders and watches](chat.md#reminders-and-watches) |
| Search by word, then by meaning with an embedding model | 🟡 by word; by meaning not yet |
| Long chats shortened instead of forgotten | ⬜ |
| House notes: manuals, warranty dates, paint colors, the furnace filter size, and other facts about the home, added on BRAM's page or in chat. BRAM searches them before answering and says which note each answer came from; reminders before a warranty ends | 🟡 0.106, [House notes](chat.md#house-notes); warranty reminders not yet |
| Pets: each pet's name, birthday, vet, and medicines. Pill and vet-visit reminders to the phones you pick, a birthday note, and answers in chat such as "when is Rex due at the vet?" | ✅ 0.107, [Pets](chat.md#pets) |

## 6. Cameras

| Feature | Status |
|---|---|
| Connect Frigate, with its login port and a pinned certificate; choose cameras | ✅ 0.38, [Cameras](cameras.md) |
| Frigate events: people, vehicles, pets, packages | ✅ 0.90, each camera's own page with what it saw |
| A vision model describes each event, for the cameras you choose | ✅ 0.42 |
| Ask what a camera sees, in chat and in scheduled checks | ✅ 0.43 |
| Not news: the owner says what an event is; BRAM stays quiet about the same and tells the model | ✅ 0.44 |
| Teach a camera: what it sees in your words, and Does it matter? on each event, given to the model with every picture | ✅ 0.47 |
| Tell you less from what it learned: routine camera messages your model says match what you said doesn't matter are held back (rule C6, changed with owner approval) | ✅ 0.58, [Cameras](cameras.md#teach-bram-a-camera) |
| Person while away, at night, or not known to Frigate; packages | ✅ 0.40, [Cameras](cameras.md) |
| Person at an open or unlocked door; a car that stays in a zone; zones and messages for each camera | ✅ 0.41 |
| Motion with no camera activity | ⬜ |
| Picture in the message, from the Frigate integration; repeats on a camera and across cameras combined | ✅ 0.40 |
| Camera stale, offline, or disabled | 🟡 offline in the security check; no picture in Frigate on BRAM's page |
| Unknown person, through Frigate's face recognition | ✅ 0.40, [Cameras](cameras.md#what-each-camera-is-for) |
| One summary per event: pictures while the event lasts, unchanged ones dropped, then the vision model sums it up | ✅ 0.65, [Cameras](cameras.md#descriptions-from-your-model) |
| Tell only when unusual: the same scene (a parked car, an empty porch) is not told again, the same person not within 30 minutes; a cooldown per camera and across cameras | ✅ [Fewer messages](cameras.md#fewer-messages) |
| A BRAM camera card for dashboards: Frigate's picture with BRAM's description. No camera entities of BRAM's own; the Frigate integration has those | ✅ 0.43 |
| Scheduled camera checks, such as "any packages on the porch?" every hour, told only when the answer is yes, with the picture, and the same yes once | ✅ 0.75, [BRAM camera check](chat.md#blueprints) |

Blueprints keep these in Home Assistant, where you can see and change them:

| Blueprint | Does | Status |
|---|---|---|
| BRAM scheduled check | On a schedule, asks BRAM a question, such as "any packages on the porch?", and tells your phone only when the answer is yes | ✅ 0.35, see [Blueprints](chat.md#blueprints) |
| BRAM house summary | On a schedule, asks BRAM for the state of the home, cameras included, and sends it | ✅ 0.35, cameras when they come |
| BRAM camera event | When BRAM tells you about a camera event, also runs actions you choose, such as turning on a porch light | ⬜ |
| BRAM finding router | When BRAM finds something, runs a script you choose for that kind of finding. Anything that unlocks, opens, or disarms still needs your approval by a tap (rules A3, A15) | ⬜ |

## 7. Learning

| Feature | Status |
|---|---|
| Suggested hours, with approval and undo | ✅ |
| Open or unlocked at an hour it never is, from 4 weeks of history | ✅ 0.72, [Unusual hours](watching.md#unusual-hours) |
| Usual values by hour for readings, such as temperature or power, and what departs from them | ✅ 0.74, [Unusual hours](watching.md#unusual-hours) |
| Thermostat against room sensor over time: drift, a room that lags, and which one to trust | ⬜ |
| Climate trends: run time against outside temperature and setting, a system working harder than it used to | ✅ 0.77, [Working harder](guide.md#working-harder) |
| What each setting costs in run time, suggested settings | ⬜ |
| Usual arrivals, lockup, and routines | ⬜ |
| Suggests nightly checks from history, such as "Check Garage door at 11 PM?" after it was still open on 19 of 28 nights; code finds the pattern; on only after approval | ✅ 0.51, [Learning](watching.md#nightly-checks) |
| Suggested: lights, switches, and fans often left on while everyone is away | ✅ 0.54, [Learning](watching.md#left-on-while-everyone-is-away) |
| Learns by itself which findings need no window on Home: fixes itself, keeps coming back, hidden, or never acted on; no answers needed | ✅ 0.56, [Using BRAM](guide.md#brams-home-page) |
| Learns by itself which phone messages to send less of: waits an hour for what usually fixes itself, once a week for what keeps coming back (rule F4, changed with owner approval) | ✅ 0.57, [How often](watching.md#learned-by-itself) |
| More kinds of suggested rules: a door unlocked at the same time each day | ⬜ |
| Thinks on its own: every 15 minutes and soon after a change, the model looks over the home, writes what it notices, marked seen or guessed, and tells you what is worth it as an ordinary message | ✅ 0.79, [Thinking on its own](guide.md#thinking-on-its-own) |
| Questions from BRAM, answered on Home, out loud, or in Telegram, in your own words: noisy messages, devices gone quiet, devices with no room | ✅ 0.87, [Questions from BRAM](guide.md#questions-from-bram) |
| More questions: what a new network device is, whether a camera event matters, learned habits, and suggestions asked instead of listed | ⬜ |
| Describe an automation; BRAM drafts it, checks every device exists, shows it, and installs it only after approval | ⬜ |
| Watches in your words: "tell me if the garage is open after 10" or "tell me when Mom is near Walmart". The model turns it into a rule once, you approve it, then code runs it with no model | ✅ 0.101, [Reminders and watches](chat.md#reminders-and-watches) |
| Each suggestion checked against your history first: "this would have fired 12 times in 4 weeks, once wrongly" | ⬜ |
| Switch a suggested rule off, back on, or repair it | ⬜ |

## 8. People

| Feature | Status |
|---|---|
| Safety-only phones | ✅ |
| Where people are, in chat: how far from home and heading which way, for people the owner picks | ✅ 0.67, [Chat](chat.md#chat) |
| Places by name without zones, behind or ahead on the way home, through OpenStreetMap when turned on | ✅ 0.67 |
| Tell me when someone gets near a place | ⬜ |
| Driving distance and time, not a straight line | ⬜ |
| Person linked to phone, by itself; Home Assistant problems, the security check, printers, and suggestions to administrators, the house to everyone | ✅ 0.76, [Who gets what](watching.md#who-gets-what) |
| Each person picks kinds of message | ⬜ |
| Room-aware delivery; escalate to someone else | ⬜ |
| Opt-in face and voice, for personalization only | ⬜ |

## 9. Models and trainer

| Feature | Status |
|---|---|
| Ollama, with a benchmark | ✅ |
| A model per job: chat, vision, triage, summary, search | ⬜ |
| Backup model; stop using one that fails, and try again later | ⬜ |
| Cloud models for those who want them: OpenAI, Anthropic, Gemini, and any OpenAI-compatible server. Off until you choose one, never used when your own model is down (E1), and pictures only with their own switch (E2) | ✅ 0.55 |
| Web search and other tools through MCP; off by default | ⬜ |
| BRAM's own health: model, database, rules, last check | 🟡 connection and versions |
| Trainer, with approved examples only | ⬜ |

## The JARVIS look

| Feature | Status |
|---|---|
| Command bar, alert windows, and cards drawn like holographic screens | ✅ 0.50 |
| The brain takes the color of what happens | ✅ 0.50 |
| Speaking: rings of glowing dots that wave with the voice, around a geodesic core; BRAM's name forming in particles | ✅ 0.52 |
| Callouts: lines that draw out from the brain to labeled readouts, such as Living room 74° | ✅ 0.52 |
| Pages that fold away and unfold in, panel by panel, with a hologram flicker | ✅ 0.52 |
| The brain itself as a shape of thousands of glowing particles, with the systems as nodes joined by lines of light over a wide glowing field | ⬜ |

## 10. Speakers

| Feature | Status |
|---|---|
| Speak through a satellite or any media player, then restore what was playing | ⬜ |
| Two-way conversation where the satellite supports it | ⬜ |
| Room-aware announcements: BRAM speaks on the speaker in the room where someone is, from room tracking such as Bermuda or motion, picks no room when nobody is seen, and keeps quiet hours. Personal messages never play on a shared speaker (E4) | ⬜ |
| Voices of your own: a local voice-cloning engine, such as XTTS-v2, F5-TTS, or Chatterbox, running on your own machine, speaks in a voice made from clips you provide, for spoken answers and announcements. Off the internet, for your home only | 🟡 0.81: spoken answers through any OpenAI-format voice server, such as Kokoro or Chatterbox; announcements come with speakers |

## Not doing

| Not doing | Instead |
|---|---|
| Several things open at once | Messages that come together are already sent as one list |
| Motion at night while away, from motion sensors | Pets set them off; a person on a camera at night or while away is already told |
| A PIN for ordinary things | Tap; PIN optional for locks and garages |
| Active network scanning | Reads what Home Assistant and the router already report |
| A model that decides safety alerts | Plain rules and fixed words |
| Model calls that choose and run fixes by themselves | The gate allows or refuses |
| A separate database app | SQLite inside the server; Postgres possible later |
| WhatsApp, a custom phone app | HA app, Telegram, ntfy |

## Decided

| Question | Answer |
|---|---|
| Order | As above |
| Reload an integration after a tap | Yes; rule A8 allows it |
| Learned hours in the server's database | Yes |
| Backups | By whatever backs up the server's machine |
| How long to keep things | Depends on size; BRAM asks what to remove, or the owner says |
