# Settings

Every setting, and how to choose what BRAM can see.

On this page: [Every setting](#every-setting) · [Configuration](#configuration) · [Devices](#devices)

## Every setting

### In Home Assistant

Anything that decides your alerts is set here, so alerts keep working when the BRAM Server is down. Your model, chat, Telegram, cameras, memory, and monitors are on BRAM's own page, under [On BRAM's page](#on-brams-page).

**Settings > Devices & services > BRAM > Configure**

| Page | Setting | Default |
|---|---|---|
| Quick setup | Phones that get everything | Your phone, if there is only one |
| | Leave these out: suggested devices not to share | None |
| | Unlocked at night, left open, offline, problems with Home Assistant, history of what it can see, daily summary at 8 AM | All on, if you submit it |
| | Tell me about 3D printers, if any are found | On, if you submit it. Each printer still starts off |
| What BRAM can see > Suggestions | What it would add, and what to leave out | |
| What BRAM can see > Add by type and room | Look for: types; only in these areas | People, locks and doors, safety, motion; everywhere |
| What BRAM can see > Add devices | Devices, then the readings to share | None; every reading checked |
| What BRAM can see > Single sensors | People, locks and doors, safety sensors, motion and presence, lights, switches and fans, media players and speakers, voice assistants, thermostats, temperature, humidity, and weather, water heaters, valves, and appliances, anything else | None |
| What BRAM can see > People's rooms | Override the sensor BRAM found | Usually not needed |
| People and times: Who is told | Phones that get everything | None |
| | Phones that get safety alerts only | None |
| | Also use Telegram and ntfy if nobody answers a safety alert in 5 minutes | Off |
| Night hours | Night starts, night ends | 10 PM, 6 AM |
| | Friday and Saturday night starts, ends | Empty: same as other nights |
| | Also night while any of these is on: helpers or sensors that are on while someone is asleep | None |
| Quiet hours and summary | Quiet from, quiet until | Empty: follows night, its hours and the asleep helper. The same time twice: never quiet |
| | Also tell me about important things during quiet hours | Off |
| | Daily summary at | Off |
| What BRAM watches > Home Assistant and security | Watch Home Assistant for problems | Off; on in Quick setup |
| | Run the security check every 10 minutes | Off |
| What BRAM watches > Cameras > What to tell me | Camera messages. What each camera tells you is chosen on BRAM's page | Off |
| | Not again on the same camera for | 30 minutes |
| What BRAM watches > Cameras > See one camera | What a camera is set to on BRAM's page, under Settings, Cameras: its messages, zones, and doors. Set there, not here | What its name suggests; whole picture; none |
| What BRAM watches > Locks, doors, and windows: Locks | Unlocked at night | Off; on in Quick setup |
| | A lock or door sensor goes offline | Off; on in Quick setup |
| Doors and windows | Left open | Off; on in Quick setup |
| | Left open means this many minutes | 10 |
| | Count doors, count windows, count garage doors and gates | On |
| | Open at night | Off |
| | Open while heating or cooling | Off |
| While everyone is away | A lock unlocked, or a door or window open | Off |
| | Stove or oven on, while away or going to sleep | On; only matters once a stove is shared |
| | Motion | Off |
| Learned from your home | Something unusual for this time of day: open, unlocked, or a reading far from its usual | Off |
| What BRAM watches > Temperature and humidity | Too hot, too cold, near freezing, humid | Off |
| | Too hot above, too cold below, near freezing below | 85, 55, 38 °F (29, 13, 3 °C) |
| | Humid above | 70% |
| | Leave out these devices: every temperature and humidity reading of each | None |
| What BRAM watches > 3D printers | Watch 3D printers | Off; on in Quick setup if any are found |
| | One switch for each printer | Off: only printers you switch on are watched or shown |
| | For a printer with a camera: your model checks the print | Off |
| Privacy | History of shared devices | Off; on in Quick setup |
| | Home Assistant problems | Off |
| | Security check | Off |
| | Where these people are | None |
| | Look places up on OpenStreetMap | Off |
| Control | Let BRAM control the lights and switches it can see | Off |
| Learning | Learning is on | Off |
| | Pets set off motion sensors: learn nights from lights, doors, locks, and the bedtime helper, not motion | Off |
| | Undo the last change I approved, erase what BRAM has learned | |
| | Nightly checks you approved, each to keep or remove | None |
| | Told when left on while everyone is away, each to keep or remove | None |

Quiet hours here affect only Home Assistant's messages.

### On BRAM's page

**Settings** and **Messages** show one section at a time, with tabs across the top.

| Where | Setting | Default |
|---|---|---|
| History | Keep history (**Start keeping history** while it is off) | Off |
| | Most space to use | 2048 MB |
| Home | Mood | Professional |
| Messages > Monitors | What to watch | None |
| Messages > Reminders | The [reminders and watches](chat.md#reminders-and-watches) you set in chat, each with Cancel or Remove | None |
| Messages > Telegram | Turned on, bot token, linked account | Off |
| | Let me chat here | Off |
| | Quiet hours | Off |
| Messages > ntfy | Turned on, addresses, topic | Off |
| | Quiet hours | Off |
| Settings > Homes | Connected Home Assistants | None |
| Settings > Model | Where your model runs: your own Ollama address, model, and context size, or a cloud provider, its API key, and model | Your own network; none; 8192 |
| | Let the cloud model see camera pictures | Off |
| | Let BRAM think on its own: the model looks over the home every 15 minutes and after changes, and may message you | Off |
| | Let BRAM ask me questions: about noisy messages, devices gone quiet, and devices with no room, answered on Home, out loud, or in Telegram. See [Questions from BRAM](guide.md#questions-from-bram) | Off |
| Settings > Personality | Mode, custom style | Professional |
| Settings > Voice | Hearing, speaking, voice name | Off |
| Settings > Memory | On or off; what BRAM remembers, [house notes](chat.md#house-notes), and [pets](chat.md#pets) with their medicines and reminders, each with Change and Delete; Forget everything | Off |
| Settings > Homes | Run setup: the setup guide, which asks and sets everything, here and in Home Assistant | |
| | BRAM's address for links: where tapping a BRAM message on your phone opens this page | The address Home Assistant connects to |
| | Your Home Assistant dashboard: its address puts a **Home Assistant** button on BRAM's menu. See [A wall screen](installation.md#9-a-wall-screen-optional) | None |
| Settings > Floor plan | A picture of your house, and a box over each room. See [Your floor plan](guide.md#your-floor-plan) | None: rooms show as tiles |
| Settings > Router | OPNsense address, API key and secret | None |
| Settings > Diagnostics | A read-only key for someone helping you. See [the diagnostics key](guide.md#letting-someone-look-the-diagnostics-key) | None: off |
| Settings > Cameras | Frigate address, and a Frigate username and password for its login port | None |
| Settings > Cameras, each camera's page | Watch this camera | Off |
| | What is it for: Front door, Driveway, Yard or outside, Inside, Back yard, Baby room, Garage (inside), Pool, Side gate or entry, or Don't tell me. See [Cameras](cameras.md#what-each-camera-is-for) | What its name suggests |
| | Your model looks at each picture: its pictures go to your own model | Off |
| | What you taught it: your answers to It matters and Doesn't matter, each with Forget | None |
| | Advanced: the Frigate zones that count, the doors it looks at, and what it sees in your words | Whole picture; none; empty |
| Settings > Cameras > Not news, from before | What you said was not news before 0.47, each with Tell me again | None |
| Profile | Look: Command or Classic, the Command color, and the brain (Hologram or Threads of light), in this browser | Command, cyan, Hologram |
| | Username, password, signed-in devices | |

These ask for your password again: homes, model, Telegram, ntfy, voice, connecting or disconnecting Frigate or the router, turning Describe or memory on or off, forgetting everything, starting history, the setup guide's **Set it all up**, making a diagnostics key, username, and password.

### Limits that cannot be changed

| Limit | Value |
|---|---|
| Safety reminders | 11, over about 5 hours |
| Routine messages a day | 10 each from Home Assistant, Telegram, and ntfy; 20 for locks and doors |
| Monitors | 20, checked every minute |
| Chat message | 2,000 characters |
| Recording | 30 seconds |
| Session | 30 minutes idle, 12 hours in all |
| Wrong passwords | 5 per address, 20 in all, per 15 minutes |

## Configuration

How to configure each part, and what each uses. For a plain list, see [Every setting](settings.md#every-setting).

### Models and engines

| Job | Provider | Default | Purpose | Status |
|---|---|---|---|---|
| Chat | Ollama | None; you choose | Answers on the page, Assist, and Telegram | Built |
| Chat | OpenAI, Anthropic, Google Gemini, xAI Grok, or another OpenAI-compatible service | Off | Same, for anyone without their own model | Built; off until you choose one |
| Alerts | None | Fixed text | Leak, smoke, locks, doors, monitors, summary | Built; never uses a model |
| History and problems | None | Code | Looks up and measures; chat words the answer | Built |
| Hearing | Whisper (Wyoming) | `base-int8`, English | Hold to talk, Telegram voice notes | Built |
| Speaking | Piper (Wyoming) | `en_US-lessac-medium` | Spoken answers | Built |
| Vision | The chat model, if it reads pictures | Off for each camera and printer | Check each camera picture before a message, describe camera events, answer questions about a camera, check a print through the printer's camera | Built; cloud models need their own picture switch |
| Memory search | Ollama embedding model | None | Find memories by meaning | Planned; keyword search today |
| Summaries of long chats | Same as chat | | Keep long chats short | Planned |
| Learning | None | Code | [Suggested night hours, left-open time, nightly checks, and things left on while away](watching.md#learning) | Built; never uses a model |
| Backup model | Another local Ollama model | None | When the first fails | Planned |

#### Models tried

| Model | Where | Tools | Vision | Recall | Speed | Notes |
|---|---|---|---|---|---|---|
| `gemma4:26b-a4b-it-qat` | Apple silicon laptop, 32 GB | 21/21 | 9/9 | 6/6 | About 60 tokens/s; chat answers in about 1 s | Small smoke test; see [Testing your model](how-it-works.md#testing-your-model) |

Any local Ollama chat model can be tried. Bigger models usually follow instructions better. Test yours and compare.

#### Chat details

| Setting | Value |
|---|---|
| Context | Your setting, or the size the model is already loaded with |
| Creativity (temperature) | 0.8 |
| Thinking | Off |
| Longest answer | 600 tokens |
| Remembered messages | 12, for 30 idle minutes |
| Devices described | 60, the most relevant first |
| Questions at once | 1 |
| Time allowed | 90 seconds; 60 from Assist |

### Home Assistant

**Settings > Devices & services > BRAM > Configure**

| Page | Has |
|---|---|
| Quick setup | Your phone and the main switches, on one page. Start here |
| What BRAM can see | **Suggestions**, **Add devices**, **Add by type and room**, **Single sensors**, **People's rooms**, and **Back** |
| People and times | Phones, the Telegram and ntfy fallback for safety alerts, night hours and your bedtime helper, quiet hours, and the daily summary |
| What BRAM watches | **Home Assistant and security** ([problems](watching.md#problems-with-home-assistant) and the [security check](watching.md#security-check)), **Locks, doors, and windows** ([rules](watching.md#how-bram-watches-your-home)), **Temperature and humidity**, **3D printers** ([printers](watching.md#3d-printers)), and **Back** |
| Privacy | What the BRAM Server may read: history, problems, and the security check |
| Learning | [Suggested hours](watching.md#learning), undo, or start over |
| Control | Whether BRAM may turn on and off the lights and switches it can see, when you ask, and start a shared oven you approve on your phone. See [Control](chat.md#control) |

On the device page: **Mood**, **Visit**, **Send test message**, **Allow stopped messages**, and **Let BRAM control**, the off switch for control, which turns on by itself when you turn on Control.

### BRAM's page

| Page | Use it to |
|---|---|
| Home | [What BRAM is doing](guide.md#brams-home-page), what needs you, chat, and the mood |
| Messages | Set up Telegram, ntfy, [reminders and watches](chat.md#reminders-and-watches), and [monitors](watching.md#monitors-1) |
| Settings | Connect homes; choose the model, personality, and [voice](chat.md#voice); memory, cameras, the [floor plan](guide.md#your-floor-plan), the router, and the [diagnostics key](guide.md#letting-someone-look-the-diagnostics-key) |
| Findings | [What BRAM found](guide.md#findings), whether you were told, and how it ended |
| History | [Turn history on](guide.md#history-and-trends), see trends, and clean up |
| Log | See what BRAM noticed, sent, and changed |
| Profile | Password, second factor, signed-in devices, and the look |

### Docker

| Service | Port | Needed | Reach it from |
|---|---|---|---|
| bram | 8765 | Yes | Home Assistant, your browser |
| ntfy | 2586 | No | Your phone |
| whisper | 10300 | No | BRAM; Home Assistant if you use it there |
| piper | 10200 | No | BRAM; Home Assistant if you use it there |

| Compose file | Contains |
|---|---|
| `compose.yaml` | bram, ntfy |
| `compose.voice.yaml` | whisper, piper |
| `compose.full.yaml` | All four |

| Variable | Default |
|---|---|
| `BRAM_WHISPER_MODEL` | `base-int8` |
| `BRAM_WHISPER_LANGUAGE` | `en` |
| `BRAM_PIPER_VOICE` | `en_US-lessac-medium` |

### Moving around

Home Assistant's settings windows have no back button. In BRAM's **Devices** and **Watching** menus, choose **Back** to return to the main settings. Saving a page closes the window; open **Configure** again for the next one.

## Devices

BRAM sees only the devices you choose. Choosing one does not let BRAM control it.

### A device's other readings

For a shared thermostat, fan, water heater, valve, vacuum, mower, or humidifier, BRAM also reads the other sensors on the same device, such as hot water left or compressor health. Chat knows them. Unknown values and text that is not meant to be read are left out.

### Renamed in Home Assistant

If you change an entity's ID in Home Assistant, BRAM follows it.

### Deleted in Home Assistant

An entity you delete in Home Assistant is dropped from what BRAM watches, and noted in Findings. One that was already gone when BRAM started is listed in Findings for you to remove.

### Turned off in Home Assistant

An entity you disable in Home Assistant is no longer watched or shown, even if it is shared, and comes back if you enable it again. Findings lists each one, so a safety sensor is not dropped without you knowing.

### Names

BRAM uses Home Assistant's names everywhere: messages, the daily summary, BRAM's page, its settings lists, and its device page. In this order: the name you gave the entity in Home Assistant; the name you gave its device, with the entity's own part, such as **MasterBedMotion Motion**; then the name Home Assistant shows. Only when none of those is a real name, just a serial number or part of a hardware address, such as `HLK-LD2410 65B2 Motion`, does BRAM say its room and type instead, such as **Master Bedroom motion**. To choose a name, rename the device or entity in Home Assistant.

### Devices > Suggestions

**Configure > What BRAM can see > Suggestions** lists what matters most and BRAM cannot see yet: people, locks and doors, safety sensors, and a motion sensor for each area without one. Put anything you do not want under **Leave these out**, and **Submit**. Nothing is shared until you do. These come from simple rules, not a model. They leave out what is not part of the house: anything on a device that also reports its location, such as a car's doors and trunk; Frigate's own sensors, because BRAM reads cameras from Frigate directly; a door sensor's tilt or vibration; and accounts with nothing tracking them, such as a wall tablet's. You can still pick any of these under **Add devices** or **Single sensors**. **Add by type and room** follows the same rules.

### Devices > Add by type and room

**Settings > Devices & services > BRAM > Configure > What BRAM can see > Add by type and room**

1. Under **Look for**, choose types, such as locks and doors. People, locks and doors, safety sensors, and motion are chosen to start.
2. Under **Only in these areas**, choose areas, or leave empty for the whole home.
3. BRAM lists what it found. Put anything you do not want under **Leave these out**, and **Submit**.

It adds to what you already chose. It skips hidden devices, settings and health readings, and extra zones of the same presence sensor. Devices you add to Home Assistant later are not shared until you add them here.

### Add devices

**Configure > What BRAM can see > Add devices** is the easiest way to share. Pick devices, such as a washer, a lock, or a weather station, and **Submit**. The next page lists every reading BRAM understands from them, all checked: uncheck any you do not want, and **Submit**.

- Left out by itself: settings, diagnostic readings, buttons, and where a device is.
- Remove a device to stop sharing everything it brought. Sensors you added one by one stay.
- If a device gets new readings later, open **Add devices** and **Submit** again.

### Single sensors

**Configure > What BRAM can see > Single sensors** lists every sensor you share, by type, apart from what came with a device. Add or remove one at a time; a removed one disappears from BRAM's device page.

The **What BRAM can see** menu ends with **Back**, which returns to BRAM's main settings.

### What BRAM understands

| Type | Home Assistant devices | BRAM says |
|---|---|---|
| People | `person` | home, away |
| Locks | `lock` | locked, unlocked |
| Doors and windows | Door, window, opening, and garage door sensors; door, garage, gate, and window covers | open, closed |
| Safety sensors | Moisture, smoke, carbon monoxide, gas, heat, safety, and tamper sensors | leak or dry; detected or clear |
| Motion | Motion, occupancy, presence, and moving sensors | detected, clear |
| Lights | `light` | on, off |
| Switches and fans | `switch`, `fan` | on, off |
| Media players and speakers | `media_player` | on, off or idle |
| Voice assistants | `assist_satellite` | in use, idle |
| Thermostats, temperature, humidity, and weather | `climate`, temperature and humidity sensors, and `weather` | The mode and readings. Temperature sensors in your yard or on your porch give the outside temperature on Home and in History; without them, a shared weather entity, such as `weather.home`, does |
| Water heaters, valves, and appliances | `water_heater`, `valve`, `vacuum`, `lawn_mower`, `humidifier` | Its state; a valve is open or closed, and a water heater shows its mode and setting |
| Anything else | Other sensors, alarm panels, sirens, updates, helpers, and more; choose one by one | Its state as Home Assistant shows it; no alerts |

"How long" restarts when Home Assistant restarts. BRAM also sees, for shared devices only: their room, how long they have been that way, brightness, position, battery, what a media player is playing and how loud, what a thermostat is doing, and the picture Home Assistant shows for a person or media player. It never gets a person's coordinates, or pictures from outside Home Assistant. Pictures are kept in memory only.

Asking chat about the past, with **History of shared devices** on, covers everything here except thermostats and readings, such as temperatures. [BRAM's own history](guide.md#history-and-trends) keeps readings too. A state BRAM does not recognize is *unknown*.

### Location

| What | Where it comes from |
|---|---|
| A device's room and floor | Its area in Home Assistant; set areas and floors there |
| Whether a room is occupied | The motion and presence sensors in that area. Clear only if all of them say so |
| The room a person is in | Found by itself: room sensors on their devices, or a sensor with their name whose value is one of your areas, such as *Alex Room*. **Configure > What BRAM can see > People's rooms** overrides it |
| A named place, such as Work | The person's zone in Home Assistant |

Coordinates are never shared. If a room is not known, BRAM says only home or away. On Home, the **House** screen shows your rooms from Home Assistant's areas.

### What to add first

1. **Everyone who lives there.** Otherwise "away" is wrong.
2. **Outside doors and locks**, for [watching](watching.md#how-bram-watches-your-home).
3. **Safety sensors**, for alerts.
4. **Motion sensors and lights**, so chat answers well and future learning has something to learn from.

### The device page

**BRAM Server** shows the connection. Each chosen device has a line with what the server believes. *Unavailable* means the server is not connected.

**Visit** opens BRAM's page. **Mood** changes BRAM's [personality](chat.md#personality).

| Button | Does |
|---|---|
| Send test message | Sends to your chosen phones |
| Allow stopped messages | Undoes every **Stop these** and **Less often**, and what BRAM learned by itself about telling you less |
