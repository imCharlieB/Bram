<p align="center">
  <img src="https://raw.githubusercontent.com/imCharlieB/Bram/main/custom_components/bram/brand/icon%402x.png" alt="BRAM" width="160">
</p>

<h1 align="center">BRAM</h1>
<p align="center"><b>Butler, Reconnaissance &amp; Automation Manager</b><br>
A self-hosted agent for your home that reaches out, instead of waiting to be asked.</p>

<p align="center">
<a href="https://github.com/imCharlieB/Bram/releases/latest"><img src="https://img.shields.io/github/v/release/imCharlieB/Bram?color=26c6be" alt="Latest release"></a>
<a href="https://github.com/imCharlieB/Bram/actions/workflows/ci.yml"><img src="https://github.com/imCharlieB/Bram/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
<a href="https://github.com/imCharlieB/Bram/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-MIT-26c6be.svg" alt="License: MIT"></a>
</p>

BRAM watches the devices you choose, tells your phone when something matters, remembers what happened, and talks with you using your own model. It finds problems by itself, without being asked. It runs on your own network, and no cloud is required.

![BRAM's Home page](https://raw.githubusercontent.com/imCharlieB/Bram/main/docs/images/home.jpg)

> **Early development.** BRAM watches, tells, and talks. **It controls only lights and switches when you ask, and starts an oven only after you tap Approve on your phone.** It never unlocks, opens, or disarms anything, and it does not replace certified smoke, CO, or security alarms.

[What it does](#what-it-does) · [What you need](#what-you-need) · [Install](#install) · [First days](#first-days) · [Status](#status) · [Update](#update) · [Problems](#problems) · [Documentation](#documentation)

## What it does

| | |
|---|---|
| **Safety alerts** | Leak, smoke, CO, gas, and heat. Repeats until someone acknowledges. Runs in Home Assistant, so it works with the server or model down |
| **Silent sensors** | Tells you when a safety sensor stops reporting. Unknown is never treated as safe |
| **Oven** | Ask how to cook something and BRAM offers to start the oven; it starts only after you tap Approve on your phone, while someone is home |
| **Locks, doors, and windows** | Unlocked at night, open while away, left open, open at night, open while heating or cooling, offline, the stove or oven left on when you leave or go to sleep. What happens within minutes while away or at night, such as a door and then a person at it, is one story on your phone, marked as a possible incident |
| **Motion and comfort** | Motion while everyone is away. Too hot, too cold, near freezing, and humid, with your own limits |
| **Problems with Home Assistant** | Failed integrations, repeating errors, low batteries, offline or flapping devices, stuck sensors, broken automations, old backups |
| **3D printers** | Found by itself: progress, time left, temperatures. Told when a print finishes, fails, or pauses, or a heater is left on. With the printer's camera, your model spots a failed print, such as spaghetti, and tells you with the picture |
| **Security check** | New devices on every network and VLAN, with your OPNsense router connected, new paired Zigbee and Z-Wave devices, weak Z-Wave locks, router updates, app ports, new admins and tokens, failed sign-ins, locks exposed to voice assistants, public webhooks, offline cameras, and more |
| **Findings** | One list of everything it found, with the story of each |
| **Your floor plan** | Add a picture of your house and draw a box over each room; Home lights each room in its place: motion, something open, and who is there |
| **History and trends** | Temperatures, and every heating and cooling run with its settings. Compares each thermostat with the room's own sensor. Energy and water used by each meter, today and this week against last. Heating or cooling that works harder than it used to for the same weather |
| **Learning** | Suggests better night hours from BRAM's history, and fewer messages about what you keep hiding. Nothing changes until you approve. Learns by itself what is usual at each hour, and tells you when a door, lock, temperature, or power reading is not, or an appliance such as the oven runs far longer than it usually does |
| **Cameras** | Connects to Frigate, read only. One page per camera: choose what it is for (front door, driveway, yard, inside, back yard, baby room with crying, pool, garage, side gate), see what it saw, sent or held and why, and teach it. Your model looks at each picture, so a cat or your own parked car sends nothing. A person while everyone is away, at an open door, or at night is always told, with Frigate's picture |
| **Questions** | If you turn it on, BRAM asks you instead of guessing: about a message that keeps coming, a device gone quiet, or a device with no room. Answer on Home, out loud, or in Telegram, in your own words |
| **Thinking on its own** | If you turn it on, your model looks over the home every 15 minutes and soon after a change, writes what it notices on Home, and messages you what is worth it. It never acts, and safety alerts never depend on it |
| **Chat and voice** | On its page, in Assist, and in Telegram, answering from live state with the facts listed underneath. Hold to talk and spoken answers, with your own Whisper and Piper. Reminders, and watches in your own words, such as "tell me if the garage is open after 10 PM" |
| **Personality** | Professional, friendly, dry, minimal, unhinged, or your own |
| **Blueprints** | A yes-or-no check on a schedule, a camera check with its picture, and a house summary, as automations you keep in Home Assistant |
| **Outside Home Assistant** | Telegram or ntfy if Home Assistant, Ollama, Frigate, or another device goes down |

Everything that shares or stores more is off until you turn it on.

| Findings | History |
|---|---|
| ![Findings](https://raw.githubusercontent.com/imCharlieB/Bram/main/docs/images/findings.jpg) | ![History](https://raw.githubusercontent.com/imCharlieB/Bram/main/docs/images/history.jpg) |
| **A closer look on Home** | **Suggestions, in Home Assistant** |
| ![A closer look](https://raw.githubusercontent.com/imCharlieB/Bram/main/docs/images/home-closer.jpg) | ![The review page](https://raw.githubusercontent.com/imCharlieB/Bram/main/docs/images/review.jpg) |

## What you need

| | |
|---|---|
| Home Assistant 2026.8 or later | For this integration. 2026.11 and later install it from the built-in Marketplace; older versions need HACS |
| A 64-bit Intel or AMD machine with Docker | For the **BRAM Server**. Best on a different machine, so each can report the other failing |
| The Home Assistant app on your phone | For home alerts |
| A chat model | Optional. Your own in [Ollama](https://ollama.com), or a cloud one: OpenAI, Anthropic, Google Gemini, xAI Grok, or any OpenAI-compatible service. Only chat, descriptions, and blueprints need it; alerts never do |

## Install

BRAM has two halves. Home Assistant's Marketplace (HACS before 2026.11) installs the integration; the server runs in Docker.

1. **Start the server** with Docker. With Docker Compose, as below. In Portainer: **Stacks > Add stack > Repository**, with repository `https://github.com/imCharlieB/Bram`, reference `refs/heads/main`, and compose path `compose.yaml`. Other Docker tools: use [compose.yaml](compose.yaml) as the guide.

   ```
   git clone https://github.com/imCharlieB/Bram.git
   cd Bram
   docker compose up -d
   ```

2. **Create your login.** Open `https://SERVER:8765` right away, with **https**. The browser warns because the server makes its own certificate. Setup closes 15 minutes after the server starts; if it has closed, restart the container.
3. **Add the integration.** Home Assistant 2026.11 or later: **Settings > Marketplace > Add from link**, enter `https://github.com/imCharlieB/Bram`, **Add**, then open **BRAM** and **Install**. Older versions: HACS > three dots > **Custom repositories**, add it as an **Integration**, and download BRAM. Restart Home Assistant.
4. **Pair them.** On BRAM's page: **Settings > Connect a Home Assistant > Get code**. In Home Assistant: **Settings > Devices & services > Add integration > BRAM**. Enter the server's address, port `8765`, and the code.
5. **Run Quick setup.** **BRAM > Configure > Quick setup**: pick your phone, put anything you do not want to share under **Leave these out**, and **Submit**. Nothing is shared until you do.
6. **Check it.** BRAM's device page says **Connected**. Press **Send test message**; it should reach your phone.

[Full install instructions](https://github.com/imCharlieB/Bram/blob/main/docs/installation.md#installing-1)

## First days

The first time you sign in to BRAM's page, its **setup guide** opens: it asks one question at a time, with the recommended answer picked, and sets everything for you, in BRAM and in Home Assistant. Say "help me set up" in chat any time to see what is left.

**[Using BRAM day to day](https://github.com/imCharlieB/Bram/blob/main/docs/guide.md#using-bram-day-to-day)** covers the same by hand, in order:

- Choose devices in **Configure > What BRAM can see > Add devices**. Share a temperature sensor outside, or a weather entity, for the outside temperature.
- Turn on watches in **Configure > What BRAM watches**: Home Assistant and security, locks, doors, and windows, temperature and humidity, and 3D printers. Printers start switched off.
- Use the buttons on phone messages, and see what BRAM is doing on its Home page.
- Press **Start keeping history** on BRAM's History page, so it has trends and something to learn from.
- Choose a model under **Settings > Model** to chat.

## Status

| | Works today | Planned |
|---|---|---|
| **Watch and tell** | Safety alerts, silent sensors, locks, doors, windows, motion while away, temperature and humidity, one story for what happens together, phone messages with buttons, acknowledge on BRAM's page too, severity for every finding, quiet hours, daily summary, Telegram, ntfy, monitors | Longer gaps for what you mark as a false alarm, never for safety |
| **Find problems** | Home Assistant health, 3D printers, the security check with new devices on every network and VLAN | Power and energy, poor air |
| **Remember** | Findings with their stories, history and trends, heating and cooling runs, prints; memory of what you ask it to remember, for each person, and your conversation, if you turn it on | Search by meaning |
| **Learn** | Suggested night hours and left-open time, nightly checks for what is often left open, things left on while away, fewer messages about what you keep hiding; all approved on a review page, or by answering BRAM's questions. What is usual at each hour for doors, locks, and readings, and how long each appliance usually runs | Usual arrivals and lockup, automations it drafts |
| **Talk** | Chat on its page, in Assist, and in Telegram; voice; personalities; blueprints; your own model or a cloud one | Speakers in rooms |
| **Explain** | Likely cause and what to do for each finding, how often it happened and how long it lasted, and what started just before; ask about any of it in chat. Energy and water used by each meter | Longer totals |
| **Control and fix** | The lights and switches you share, on, off, and dimmed when you ask in chat, Assist, or Telegram, with an off switch in Home Assistant. An oven started only by a tap on Approve on your phone | One-tap repairs, more kinds of devices, then locks with your approval |
| **Cameras and people** | Frigate events, camera messages with pictures, a page per camera with what it is for and what it saw, your model looking at each picture, zones and doors for each camera, descriptions from your own model, asking a camera in chat, scheduled camera checks, a dashboard card; each phone matched to its person, with Home Assistant's own problems sent to its administrators | Each person picking kinds of message, faces |

[The whole plan](https://github.com/imCharlieB/Bram/blob/main/docs/roadmap.md)

## Privacy and safety

- It sees only the entities you choose. The server cannot call a Home Assistant service.
- The model has no tools. Alerts use fixed wording and no model.
- Models, speech, and history stay on your network. Home Assistant app messages use its push service, and Telegram is optional.
- Never forward BRAM's ports on your router.
- No telemetry. For someone helping you, a read-only [diagnostics key](https://github.com/imCharlieB/Bram/blob/main/docs/guide.md#letting-someone-look-the-diagnostics-key) you make, which expires and blanks every secret.

[Security](https://github.com/imCharlieB/Bram/blob/main/docs/how-it-works.md#security) · [What BRAM stores](https://github.com/imCharlieB/Bram/blob/main/docs/how-it-works.md#what-bram-stores) · [Hard rules](https://github.com/imCharlieB/Bram/blob/main/HARD_RULES.md)

## Update

| Part | How |
|---|---|
| Integration | **Settings > Updates** (HACS on versions before 2026.11): update BRAM, then restart Home Assistant |
| Server | Download the new `ghcr.io/imcharlieb/bram-server` image and recreate the container, however you run Docker. Docker Compose: `docker compose pull`, then `docker compose up -d`. Portainer: recreate the container with **Re-pull image** on. Unraid, Synology, and others: their own update or re-pull button |

Update both and keep them on the same version; BRAM warns you when they differ. [Changes](https://github.com/imCharlieB/Bram/blob/main/CHANGELOG.md)

## Problems

| Problem | Try |
|---|---|
| Page does not load | Use `https` and port 8765; check the server's firewall |
| Setup is closed | Restart the container and reload |
| Configure pages are blank after an update | Refresh the browser with Ctrl+F5 |
| Not connected | Check the address, and that both halves are updated |
| No test message | Choose a phone in **Configure > People and times**; check the app's notification permission |
| Anything else | See [more problems](https://github.com/imCharlieB/Bram/blob/main/docs/installation.md#problems), or [open an issue](https://github.com/imCharlieB/Bram/issues) with both version numbers. Remove addresses, tokens, and names first |

## Documentation

**[All documentation](https://github.com/imCharlieB/Bram/blob/main/docs/README.md)**

| Page | What is in it |
|---|---|
| [Installing](https://github.com/imCharlieB/Bram/blob/main/docs/installation.md) | The server, the integration, connecting them, updating |
| [Using BRAM](https://github.com/imCharlieB/Bram/blob/main/docs/guide.md) | Day to day: the Home page, Findings, History |
| [What BRAM tells you](https://github.com/imCharlieB/Bram/blob/main/docs/watching.md) | Watching, messages, problems, printers, monitors, security, learning |
| [Cameras](https://github.com/imCharlieB/Bram/blob/main/docs/cameras.md) | Frigate, camera messages, teaching a camera, the dashboard card |
| [Chat and voice](https://github.com/imCharlieB/Bram/blob/main/docs/chat.md) | Chat, control of lights and switches, starting the oven, memory, voice, personality, blueprints |
| [Settings](https://github.com/imCharlieB/Bram/blob/main/docs/settings.md) | Every setting, configuration, devices |
| [How BRAM works](https://github.com/imCharlieB/Bram/blob/main/docs/how-it-works.md) | Architecture, security, what BRAM stores |
| [Plan](https://github.com/imCharlieB/Bram/blob/main/docs/roadmap.md) | What is built and what comes next |
| [Changes](https://github.com/imCharlieB/Bram/blob/main/CHANGELOG.md) | Every release |

MIT licensed. See [LICENSE](https://github.com/imCharlieB/Bram/blob/main/LICENSE).
