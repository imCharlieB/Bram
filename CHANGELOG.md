# Changes

## Unreleased

## 0.107.0

Update the BRAM Server (pull the new image).

- **Pets.** Under **Settings > Memory > Pets**, add each pet's vet, birthday, next vet visit, and medicines. Your phones get a BRAM reminder at each dose, the day before a vet visit, and on a birthday, even in quiet hours. Ask in chat: "When is Rex due at the vet?" Needs memory on.
## 0.106.0

Update the BRAM Server (pull the new image).

- **House notes.** Say "Note that the furnace filter is 16x25x1" in chat, or add notes under **Settings > Memory > House notes**: paint colors, warranty dates, filter sizes, anything about the house. BRAM looks through them before answering and lists the notes it used under the answer. They belong to the house, so they stay when someone turns memory off for themselves. Needs memory on.
- **No late camera news from thinking, in any words.** BRAM's thinking already never sent what a camera saw, but a car, a van, someone, a man or woman, or kids, said in those words, could slip through. Now those stay thoughts on Home too; the cameras tell you themselves, at once.
- The Home Assistant tests run again on GitHub: a new release of a package they use broke them, so its version is now fixed.
- Two more hard rules have tests proving them: no model can ask for an action (F7), and sharing a person never contacts them (E5). 50 of 55 now. The five left (PINs, automation drafts, training) are for features not built yet; a check makes sure BRAM cannot do those things at all until each is built with its real test.
- The documentation is up to date again: the oven, cloud models, reminders, memory, every camera purpose, Acknowledge on BRAM's page, the 10-minute security check, and the newer settings pages are now described as they work. Broken links between pages are fixed.

## 0.105.0

Update the BRAM Server (pull the new image).

- **A diagnostics key.** Under **Settings > Diagnostics**, make a read-only key to give someone helping you. It shows what is connected, recent warnings, the log, open findings, and what is waiting to be sent. It never shows conversations, memories, pictures, or your own words, every secret is blanked, it stops working after 7 days, and each read is logged.

## 0.104.0

Update both: Home Assistant's BRAM under **Settings > Updates** (then restart Home Assistant), and the BRAM Server (pull the new image).

- **Flapping and stuck sensors.** Home Assistant's problem check now also finds a device that keeps dropping off (offline 5 times in a day), a door or window sensor chattering open and closed, a motion sensor stuck on for a day, and one that has seen nothing for 2 weeks. They come in the once-a-day problems message, never one by one.
- The install and update steps now use Home Assistant's Marketplace (2026.11 and later). HACS steps stay for older versions.

## 0.103.0

Update the BRAM Server (pull the new image).

- **Your floor plan.** Under **Settings > Floor plan**, add a picture of your house and drag a box over each room. Home's House screen then shows your real layout instead of tiles, with each room lit in its place: a glow for motion, orange for something open, and a dot for each person. The picture stays on your server.

## 0.102.1

Update the BRAM Server (pull the new image).

- **Fewer repeated questions.** BRAM no longer asks about a message you already answered in Home Assistant's BRAM suggestions. It no longer asks about Home Assistant's own small problems either, such as a device offline, a low battery, a repair, or an update; they already come once a day in one message.

## 0.102.0

Update the BRAM Server (pull the new image).

- **Home Assistant on BRAM's menu.** Add your dashboard's address under **Settings > Homes**, and a **Home Assistant** button opens it from BRAM's page. When Home Assistant opened BRAM, the button closes BRAM's tab instead, so going back and forth on a wall screen does not pile up tabs.
- **A wall screen.** New steps for a Raspberry Pi touch screen showing BRAM full screen: [A wall screen](docs/installation.md#9-a-wall-screen-optional).

## 0.101.1

Update the BRAM Server (pull the new image).

- **BRAM's questions, redone.** The amber box under the brain is gone. In its place: an amber arc with a tick for each question and the count in a turning ring, with **Questions incoming** decoding in under it. Tap it and the ways to answer, **Type**, **Out loud**, and **Telegram**, come out of the ring as glowing nodes along lines of light. The Classic look keeps its buttons above the chat.

## 0.101.0

Update both: Home Assistant's BRAM in HACS (then restart Home Assistant), and the BRAM Server (pull the new image).

- **Reminders.** Say "remind me in an hour to take the turkey out" or "remind me at 9 PM to lock up" in chat. BRAM reads the time itself, says it back, and your phones get it then, even in quiet hours. A restart or an update does not lose them. List and cancel them in chat or under **Messages > Reminders**.
- **Watches in your own words.** Say "tell me if the garage is open after 10 PM" or "tell me if the shed goes over 90". Your model reads it once, BRAM says the watch back in its own words, and saves it when you say yes. From then on code checks it every 30 seconds and tells you once each time it happens. Listed, and removed, under **Messages > Reminders**.
- The Monitors page now says what it does: told after about 5 minutes of no answer.

## 0.100.3

Update both: Home Assistant's BRAM in HACS (then restart Home Assistant), and the BRAM Server (pull the new image).

Fewer messages, from a look at one day's 75:

- **Too hot, too cold, humid, and offline: once a day.** A humidity reading around your limit all afternoon, or a lock that drops off and comes back, is one message a day, not one each time. A restart of Home Assistant no longer tells you again.
- **Something offline in the security check: once a day per device.** A car that sleeps and wakes is told once, not every time it drops off.
- **Problems with Home Assistant: the small ones together.** What is broken still comes at once. Repeating log errors, suggested repairs, low batteries, and offline devices come together in one message a day at most, and are not told again as fixed.
- **Not answering: after 5 minutes.** A monitor is told after about 5 minutes down, not 3, and one that keeps coming and going must stay down half an hour before it is told again. Frigate down is told once, after 5 minutes, not twice when a monitor of the same machine already said it.
- **Thinking remembers across updates.** What it told you today is not told again after the server restarts.

## 0.100.2

Update both: Home Assistant's BRAM in HACS (then restart Home Assistant), and the BRAM Server (pull the new image).

- **A leak that dries out stops reminding.** Any safety alert ends when its sensor reports clear again: one last message, such as "MasterAC Leak is dry. No more reminders.", and no more reminders or escalation. Offline is still not clear, so those keep reminding.
- **Acknowledge on BRAM's page.** Each safety alert has **Acknowledge** under **Findings**, the same as the phone's, so you don't have to find your phone to stop it.

## 0.100.1

Update the BRAM Server (pull the new image).

- **A ring for the weather.** With your own yard sensors and a weather entity both shared, the climate dial has a green ring for what the weather says, beside your yard's. It is never averaged in. The graph beside the dial now has a line for each ring in its color: outside, the weather, inside, and the shed.

## 0.100.0

Update both: Home Assistant's BRAM in HACS (then restart Home Assistant), and the BRAM Server (pull the new image).

- **Your model checks the print.** A printer with its own camera, such as a Bambu printer, can have your model look at the print every 5 minutes while it runs. You are told, with the picture, only when it is sure from a clear picture that the print failed: spaghetti, a part knocked loose, a blob on the nozzle. **It's fine** if it was wrong. Turn it on for each printer under **What BRAM watches > 3D printers**.
- **Outside is your yard.** The climate dial's outside temperature now comes from your own temperature sensors in the yard or on the porch, averaged, and from the weather entity only when there are none.

## 0.99.2

Update both: Home Assistant's BRAM in HACS (then restart Home Assistant), and the BRAM Server (pull the new image), then press Ctrl+F5.

- **BRAM's thinking checks before it sends.** It reads the house again, and your model must agree the message is still true and worth interrupting you for; otherwise nothing is sent. Normal life, such as cooking, is never news, and thinking no longer messages about the stove, which has its own checks. Before, it sent things like "the stove was preheated earlier, check it is off" long after the oven was off.
- The oven's "preheated" is over once the oven turns off, so nothing reads it as still going.
- **BRAM's questions show under the brain** in the Command look. Before, they only showed in the Classic look's chat, so they were never seen.
## 0.99.1

Update both: Home Assistant's BRAM in HACS (then restart Home Assistant), and the BRAM Server (pull the new image), then press Ctrl+F5.

- **The setup guide's "What should I watch?" goes room by room.** For each room it picks what matters, in plain words: every door, window, lock, and safety sensor, the thermostat, the stove, and one temperature, one humidity, and one motion sensor. The rest of each room is folded under "more". Before, it ticked every one of the hundreds of things Home Assistant has.
## 0.99.0

Update both: Home Assistant's BRAM in HACS (then restart Home Assistant), and the BRAM Server (pull the new image), then press Ctrl+F5.

- **A setup guide.** The first time you sign in, BRAM asks one thing at a time, with what it recommends already picked: connect Home Assistant, which phones, what to watch, your model, history, memory, thinking, learning, questions, your cameras, night hours, and control. **Set it all up** and your password sets everything, in BRAM and in Home Assistant, with every check for what you share turned on. Run it again from **Settings > Homes > Run setup**.
- **"Help me set up"** in chat says what is done, what is left, and where to open the guide.
- Rule A10 has a second exception, by the owner's decision: the setup guide may change BRAM's own settings in Home Assistant once you confirm with your password. Home Assistant accepts only those settings, checks each, and writes every change to its log.
## 0.98.3

Update the BRAM Server (pull the new image), then press Ctrl+F5. Home Assistant needs no update.

- The **Climate** card has one dial: a ring each for outside, the house, and a place such as your shed, with the house's temperature in the middle and the others beside it in their rings' colors.
## 0.98.2

Update the BRAM Server (pull the new image), then press Ctrl+F5. Home Assistant needs no update.

- A camera's page is tidier: what it is for is a compact grid of names, with what the chosen one does said once under them.
## 0.98.1

Update Home Assistant's BRAM in HACS, then restart Home Assistant. Update the BRAM Server too (pull the new image) to stay on the same version.

- **Fixed: your model's look at camera pictures never reached Home Assistant.** Since 0.89, Home Assistant refused each camera event your model had looked at, so an animal was never held back, a package it saw was not told as one, and urgent was never raised; messages went out by the rules alone after 20 to 45 seconds. It also logged "Refused a server request: log_only" each time. All of it works now.
- BRAM's own warnings that keep coming are a problem on BRAM's page and your phone, like other integrations' repeating errors, so something like this is caught.
- **Frigate behind your own proxy.** An address such as `https://frigate.example.com` with no port connects on port 443, like a website, instead of Frigate's 8971. A certificate properly signed for that name is checked like any website's, so renewing it never breaks the connection; Frigate's own self-made certificate is still trusted the first time and pinned.
## 0.98.0

Update the BRAM Server (pull the new image), then press Ctrl+F5. Home Assistant needs no update.

- **The house temperature is the house.** A shed, garage, workshop, barn, greenhouse, attic, or crawl space is no longer averaged into **In**. The **Climate** card on Home has a dial each for **Out**, **In**, and places such as your **Shed**.
- **The stove on Home is called Stove**, and shows the oven's mode and temperature, such as "Oven Bake 350°F · Burner 3 on".
## 0.97.0

Update both: Home Assistant's BRAM in HACS (then restart Home Assistant), and the BRAM Server (pull the new image), then press Ctrl+F5.

- **The oven preheated.** Your phone is told once each time the oven comes up to temperature: "Samsung Range is preheated to 350°F."
- Fixed: an oven that says **active** while on, as a Samsung range does, now counts as on, for the stove left on, the Kitchen on Home, and how long it usually runs. Before, only its burners counted.
## 0.96.0

Update the BRAM Server (pull the new image), then press Ctrl+F5. Home Assistant needs no update.

- **The stove on Home.** A shared stove orbits the brain as **Kitchen**, shown as a stove hologram like the others, with what is on, such as "Burner 3, Cooktop on". It lights the brain while you cook. Tap it for each part's state.
## 0.95.0

Update both: Home Assistant's BRAM in HACS (then restart Home Assistant), and the BRAM Server (pull the new image), then press Ctrl+F5.

- **Start the oven from chat, with a tap on your phone.** Ask how to cook something; BRAM gives the temperature and time and offers to start the oven. Say yes, and your phone asks you to **Approve** that exact mode, temperature, and time. Only the tap starts it, only while someone is home and the oven's Smart Control is on (rule A16, added with owner approval). "Turn the oven off" works without approval. See [The oven](docs/chat.md#the-oven).
- **BRAM's address for links.** Under **Settings > Homes**, the address you open BRAM's page at, such as one with its own certificate. Tapping a BRAM message on your phone opens it there.
- Camera pictures are shown whole, not cropped and zoomed in.
## 0.94.0

Update both: Home Assistant's BRAM in HACS (then restart Home Assistant), and the BRAM Server (pull the new image), then press Ctrl+F5.

- **A stove you share is watched without a switch.** Stove or oven left on while away or going to sleep is on by itself; turn it off under **While everyone is away** if you want.
- **More camera purposes:** Back yard (no one should be here), Baby room, Garage inside, Pool, and Side gate or entry. A back yard tells you about a stranger at once, any time, and family only while away or at night. A pool tells you about anyone at once.
- **Crying.** A baby room camera tells you when Frigate hears crying, at once, even in quiet hours. Frigate must listen for `crying` on that camera; see [Crying](docs/cameras.md#crying).
## 0.93.0

Update both: Home Assistant's BRAM in HACS (then restart Home Assistant), and the BRAM Server (pull the new image).

- **A stove's hot-surface sensors are never a fire alarm.** A range, oven, or cooktop is recognized by its name or model, and everything on it is a cooking reading: a burner's hot surface sends no safety alert, the oven's temperature is never a room's, and its door is not a door of the house.
- **Stove or oven on, while away or going to sleep.** Turn it on under **What BRAM watches > Locks, doors, and windows > While everyone is away**: a burner or the oven still on a minute after everyone leaves, or after your asleep helper turns on, is told at once.
## 0.92.0

Update both: Home Assistant's BRAM in HACS (then restart Home Assistant), and the BRAM Server (pull the new image).

- **One story, not several messages.** What happens within a few minutes while everyone is away or at night, such as the front lock unlocked and then a person at the front door, is one message on your phone that grows as each piece comes, marked as a possible incident. Each piece still goes out the moment it happens. Safety alerts are never joined.
- What BRAM thinks worth telling is now listed under Findings too. It was sent to your phone but not kept.
## 0.91.0

Update both: Home Assistant's BRAM in HACS (then restart Home Assistant), and the BRAM Server (pull the new image).

- **An appliance running far longer than usual** is unusual now, like a door open at an odd hour: "Oven: cooking for 2 h 10 min. It usually lasts about 45 min, from the last 12 times." BRAM learns how long each one usually runs, for each kind of run, from **Keep history**. Share the sensor that says what the appliance is doing, such as the oven's state. It goes to your phone with **Something unusual for this time of day** on.
- A camera whose name ends in camera, such as RoofCamera, no longer says "the roof camera camera" on its page.
- The update steps say to remove old Docker images now and then with `docker image prune`; each update leaves the old one on disk.

## 0.90.0

Update both: Home Assistant's BRAM in HACS (then restart Home Assistant), and the BRAM Server (pull the new image), then press Ctrl+F5. Then in Home Assistant, **Configure > What BRAM watches > Cameras > What to tell me**, turn on **Camera messages** and select **Submit**.

- **A new camera page.** **Settings > Cameras** shows each camera as a tile with its picture. Tap one to choose what it is for: front door, driveway, yard, inside (only while everyone is away), or don't tell me. Each camera starts with what its name suggests.
- Each camera's page lists what it saw, with the picture, **Sent** or **Held**, and why, such as "Your model saw no person" or "Likely the same car, still parked". Teach it right there with **It matters** or **Doesn't matter**.
- What you teach one camera counts on all of them: your car is your car wherever it is seen. A lesson is kept only when your model actually saw the picture.
- Your model now looks at every picture on cameras where it is on, with what the camera is for and who is home, not only after you have taught it something (rule C6, changed with owner approval).
- In Home Assistant, the six camera message boxes are now one **Camera messages** switch.
- Camera messages on your phone have **It matters**, **Doesn't matter**, and **Stop these**. **Doesn't matter** was cut off on Android when a fourth button was offered.
- Every camera message has a picture. Without the Frigate integration in Home Assistant, the message says so.
- BRAM's own thinking no longer sends camera news. It was late and mixed with other things, such as "a FedEx truck is in the driveway, and the printer needs oil".
- Fixed: a person waiting for your model's look could be lost when another event, such as a cat, came on the same camera and the model was slow.
- If BRAM stops reaching Frigate, you are told once that camera messages are stopped, with the reason and where to fix it, and again when it is back.

## 0.89.0

Update both: Home Assistant's BRAM in HACS (then restart Home Assistant), and the BRAM Server (pull the new image).

- On cameras with **Describe** on, your model looks at each picture before the message goes out: an animal Frigate took for a person sends nothing, a package it sees is told as a package, and someone trying a door is told even in quiet hours. An unclear picture changes nothing. Turn on snapshots in Frigate so it has a real picture (rule C6, changed with owner approval).
- Camera and other routine messages arrive at once. They were sent at normal priority, which an idle Android phone may hold for hours; now every BRAM message is sent to be delivered at once. Only safety alerts are loud.
- Two camera events at the same moment send one message, not two.

## 0.88.2

Update the BRAM Server (pull the new image), then press Ctrl+F5.

- Each part of the brain stays lit for as long as something is going on there, like a real brain: red while something is down, amber while something needs you, and its own color while busy, such as lights on, a print going, or a camera seeing something.

## 0.88.1

Update the BRAM Server (pull the new image), then press Ctrl+F5.

- The brain lights the right part for everything: motion and other sensors light Home Assistant's part, camera detections light the back even when not sent to your phone, and printers starting or finishing, monitors, and the router going down or coming back light their own parts. Before, motion and these lit a random spot.

## 0.88.0

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- **This is me** in **Settings > Memory > People**: your other names, such as your Home Assistant user, become you, with one memory and one conversation. What was kept as "owner" before you made a login is now yours.
- **Questions from BRAM** can remind you in Telegram, at most once a day, when questions are waiting. Say "ask me" in chat, Assist, or Telegram to start them.
- A device that stopped reporting is asked about after 3 days even if Home Assistant restarted in between.

## 0.87.4

Update both: Home Assistant's BRAM in HACS, and the BRAM Server (pull the new image).

- A printer that is switched off shows **Off**, not **Integration failing**.
- When **Printers** on the orbit turns amber, it says why, such as which printer needs lubricating, and the printer's row shows what it reports.

## 0.87.3

Update Home Assistant's BRAM in HACS. The server needs no update.

- A printer shows **Finished** or **Stopped** for 30 minutes after a print, then **Idle**, instead of Finished until the next print.

## 0.87.2

Update Home Assistant's BRAM in HACS. The server needs no update.

- A **Fewer messages** suggestion says which message it is about: its title names the kind, such as **Fewer camera messages?**, and it quotes the message's words. Before, camera, watch, and printer suggestions could show only how often they were sent.

## 0.87.1

Update both: Home Assistant's BRAM in HACS, and the BRAM Server (pull the new image).

- **Watching** on Home shows only what BRAM is watching now. Night is no longer a countdown all day; **Night mode: every lock is checked** shows while it is night, or while your asleep switch is on.

## 0.87.0

Update both: Home Assistant's BRAM in HACS, and the BRAM Server (pull the new image).

- **Questions from BRAM**, off until you turn it on under **Settings > Model**: BRAM asks instead of guessing, about a message that keeps going to your phone, a device that stopped reporting days ago, or a device with no room. Home shows how many, with **Answer here**, **Ask out loud** (BRAM speaks each question and listens for your answer), and **Ask me in Telegram**. One at a time, in your own words, and nothing changes without an answer.
- A popup on Home, such as a camera's, stays open once you tap or type in it, instead of closing while you write.

## 0.86.0

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- Chat understands what you mean more often: "any windows open?" finds your window sensors whatever they are named, as do doors, locks, lights, and temperatures.
- "Check the cameras for intruders" works: BRAM tells your model what each camera with **Describe** on detected in the last 6 hours, and which are offline.
- If your model says it cannot tell before it has checked, BRAM checks everything for it and asks again.

## 0.85.0

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- Replies later in a conversation are faster: your model no longer reads the whole conversation again with each question.
- The devices and rooms your question names, such as "temp in master", go along with it, so fewer questions need **Let me check…**.
- If the model says it has no access to your home, BRAM checks everything for it and asks again, instead of passing that answer on.
- When a voice server such as Kokoro fails and Piper speaks instead, the page says why.

## 0.84.0

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- Chat is faster: your model now reads a short summary of the home instead of every device with each question. When it needs more, it asks BRAM to check, and you see and hear **Let me check…** while it does. Smoke, gas, and leak alarms are always in the summary.

## 0.83.0

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- Chat answers show as your model writes them, and BRAM starts speaking after the first sentence instead of waiting for the whole answer. Works with Ollama and with the cloud providers.

## 0.82.1

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- BRAM starts speaking sooner: its answer is spoken a sentence or two at a time, the first as soon as it is ready, the next made while one plays, instead of waiting for the whole answer to become sound.

## 0.82.0

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- **Settings > Voice** is simpler: one **BRAM's voice** list with every voice from Piper and from a voice server such as Kokoro, with **Listen** and **Use this voice**. Whisper, Piper, and Kokoro installed beside BRAM are found and set up by themselves the first time. The voice server is remembered after going back to Piper, and the addresses are tucked under **Addresses**.

## 0.81.1

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- If the voice server is stopped, BRAM speaks with Piper instead of not at all.
- `compose.full.yaml` installs Kokoro too, and VibeVoiceFusion for a cloned voice with `COMPOSE_PROFILES=clone` on a machine with an NVIDIA GPU. `compose.voice.yaml` lets you choose Piper, Kokoro, or both (`BRAM_PIPER`, `BRAM_KOKORO`), and offers VibeVoiceFusion for a cloned voice on a machine with an NVIDIA GPU (`COMPOSE_PROFILES=clone`).

## 0.81.0

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- **Voice server**: BRAM can speak through any voice server on your network that speaks OpenAI's speech format, such as Kokoro, for a more natural voice, or Chatterbox, with a voice you cloned. Under **Settings > Voice > Voice server**. BRAM includes no voices; Piper stays as before.

## 0.80.1

Update BRAM in HACS, then restart Home Assistant. Update the BRAM Server (pull the new image).

- Fixed: a new device on your network could be told twice, such as a car that uses a different address on each network, once from your router and once from Home Assistant's own discovery. BRAM now knows a device by its name as well as its address, so it is told once.
- The brain on Home: systems next to each other on the orbit now sit at different heights, so they no longer pile on top of each other, and where two names would overlap, the one further back fades until they part.

## 0.80.0

Update BRAM in HACS, then restart Home Assistant. Update the BRAM Server (pull the new image).

- Each camera is set up in one place: on BRAM's page, **Settings > Cameras**, under the camera, **What it tells you**: its messages, the Frigate zones that count, and the doors and locks it looks at, next to its picture. Which kinds of camera message exist is still turned on in Home Assistant, under **What to tell me**, and a camera can only narrow those. Home Assistant writes each change to its log, and **See one camera** there shows what each camera is set to. Hard rule A10 changed with the owner's approval to allow this.
- **Quiet hours left empty now follow your night**: the night hours and your asleep helper. Routine messages, including BRAM's thoughts, wait while you sleep; safety alerts and urgent ones never do. To never be quiet, set **Quiet from** and **Quiet until** to the same time.

## 0.79.1

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- Fixed: when thinking, BRAM could repeat an old finding, such as a door offline for days, after the door came back. It now sees only findings confirmed in the last 6 hours, with how long ago, and trusts each device's live state over them.
- The two halves of the brain on Home now nearly touch.

## 0.79.0

Update BRAM in HACS, then restart Home Assistant. Update the BRAM Server (pull the new image).

- **BRAM thinks on its own**, once you turn on **Settings > Model > Let BRAM think on its own**: every 15 minutes, and soon after a door, lock, or person changes, your model looks over the home and writes what it notices on Home under **I noticed**, marked when it is a guess, while the front of the brain glows. What it thinks is worth telling you comes to your phone as **BRAM thinks**, an ordinary message: quiet hours, at most one an hour and 6 a day, and learned quieting apply. It never acts, and safety alerts never depend on it. Ask in chat: "What are you thinking?"
- **xAI Grok** is now a choice under **Settings > Model > Where your model runs**.

## 0.78.1

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- The brain on Home is more like a real one: the two halves sit closer, the cerebellum is tucked under the back, and each system lights the part of a brain that does that job, such as the back for cameras (sight), the right side for people (faces), and the brainstem for safety. While BRAM thinks, the front glows; while it speaks, the speech area on the left glows pink; while it listens, the hearing area glows green.
- The systems around it spread out to fill the space between the side panels, wider on a bigger screen. The projector sits lower, and the data rises from its ring up into the brain. The voice bars rise from the projector. A faint dark arc in front of the brain is gone.

## 0.78.0

Update BRAM in HACS, then restart Home Assistant. Update the BRAM Server (pull the new image).

- **Pets set off motion sensors**, under **Configure > Learning**: with cats or dogs, nights are learned from lights, doors, locks, and your bedtime helper instead of motion, and a light that motion turned on, such as a motion-lit kitchen, is left out. Off by default.
- Fixed: a bedtime helper that was also shared with BRAM was sent as an ordinary switch, so its on and off never marked the night.
- The brain on Home is back where it was before 0.74.1. The systems around it now also pass above it, so the space under the title is used. The names stay readable.
- The Nights line under **I noticed** lists every reason nights did not count, and tapping it opens the details.

## 0.77.2

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- Fixed: on a phone, the brain on Home was cut off at the top and its names piled on each other since 0.74.1. It now fits on a phone again, showing just each system's name.

## 0.77.1

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- **I noticed** on Home now says why nights are not being learned, such as "12 nights were never quiet for 3 hours", instead of only the count. Tap **Learning** on the brain for the details.

## 0.77.0

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- **Working harder**: BRAM notices by itself when a thermostat's heating or cooling runs at least 30% longer for the same weather than in the 4 weeks before, which is how a dirty filter or a failing part often first shows. It appears on Home under **I noticed** and in chat. A hotter week does not count: run time is measured against how far the outside was from the setting.

## 0.76.0

Update BRAM in HACS, then restart Home Assistant. The server needs no update.

- **Who gets what**: BRAM matches each phone to its person by itself, through the Home Assistant app's tracker. Problems with Home Assistant, the security check, 3D printers, and suggestions to review now go only to the phones of Home Assistant administrators; everything about the house still goes to every phone you chose. If no phone can be matched to an administrator, nothing changes. Nothing to set.

## 0.75.0

Update BRAM in HACS, then restart Home Assistant. Update the BRAM Server (pull the new image).

- **Energy and water** on the History page: each energy, power, and water meter you share, with what it used today, yesterday, the last 7 days, and the 7 days before, and the change. Ask in chat too: "How much energy did we use this week?" With **History of shared devices** on, Home Assistant's past meter readings are brought in, so the two weeks are there right away.
- New blueprint, **BRAM camera check**: has BRAM look at a camera on a schedule, such as "Is there a package?" on the porch every hour. Your phone gets the answer and the picture only when it is yes, and the same yes only once until the answer has been no.
- Fixed: the chat help said BRAM cannot control or see cameras; it can control lights and switches you allow, and look at cameras you named.

## 0.74.1

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- The brain on Home sits higher and larger, filling the space under the title. The names of the systems around it are brighter and larger, on a dark backing, and sit under each icon so they stay readable and clear of the side panels.

## 0.74.0

Update BRAM in HACS, then restart Home Assistant. Update the BRAM Server (pull the new image).

- **Unusual hours** now covers readings: BRAM learns each indoor temperature, humidity, and power reading's usual range at each hour of the day, and when one is far outside it for 20 minutes, such as a freezer warmer than it ever gets or big power use at 3 AM, it shows on Home and in chat. The phone switch is now called **Something unusual for this time of day** and covers both.

## 0.73.0

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- A new brain on Home: a 3D hologram of glowing points that builds itself, turns, and ripples with signals, on a projector that turns amber or red when something needs you. The systems BRAM watches orbit it as small holograms of what they are, drawing themselves on, each linked to the brain by a line with data flowing in; events light them and their part of the brain. A synth equalizer rises while BRAM speaks. **Threads of light** stays available under **Profile > Look > Brain**, and is used on devices that cannot show 3D. Credits for the free models are under How BRAM works.

## 0.72.1

Update BRAM in HACS, then restart Home Assistant. The server needs no update.

- **Temperature and humidity** now has **Leave out these devices**: pick the device, such as an outdoor sensor, and every temperature and humidity reading of it is left out. Readings you left out before show as their device.

## 0.72.0

Update BRAM in HACS, then restart Home Assistant. Update the BRAM Server (pull the new image).

- **Unusual hours**: BRAM learns from 4 weeks of history when each door, window, garage door, and lock is usually open or unlocked. One open or unlocked for 10 minutes at an hour it never is shows on Home and in chat at once, and reaches your phone if you turn on **Open or unlocked at an hour it never is**, under **Locks, doors, and windows**.
- Fixed: leaving out one reading of a sensor under **Temperature and humidity**, such as an outdoor temperature, now leaves out the device's other readings too, so its humidity no longer shows under Watching.

## 0.71.0

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- Ask chat about anything BRAM found: "Why did Zigbee drop last night?" or "Has the front lock done that before?" BRAM gives your model the matching findings from the last 30 days, open or over, with each one's story, likely cause, what to do, how often it happened, and what started just before it, and lists them under the answer.

## 0.70.2

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- The Particles look for the brain on Home is removed; Home is back to the threads of light.

## 0.70.1

Update BRAM in HACS, then restart Home Assistant. Update the BRAM Server (pull the new image).

- Fixed: versions 0.59.0 to 0.70.0 were never released, because a test needed a library that GitHub's build did not have. This release brings all of them.

## 0.70.0

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- A second look for BRAM's brain on Home: **Particles**, a turning brain of particles with sparks running between them, under **Settings > Personality > Brain on Home**. **Threads of light** stays the default; the choice is kept on each device.

## 0.69.0

Update BRAM in HACS, then restart Home Assistant. Update the BRAM Server (pull the new image).

- Control is one step: **Configure > Control > Let BRAM control the lights and switches it can see**. No list to pick: it covers what you already shared. The **Let BRAM control** off switch turns on by itself.
- Switches too: "turn the fan plug on". A switch that may open, unlock, or heat something, by its name or the device it is on, is always refused.

## 0.68.0

Update BRAM in HACS, then restart Home Assistant. Update the BRAM Server (pull the new image).

- **Control, step one: the lights you pick.** Ask "turn off the porch light" or "dim the kitchen to 30%" in chat, Assist, or Telegram. Turn it on under **Configure > Control**, pick the lights, and turn on the new **Let BRAM control** switch, which also stops all control at once. Home Assistant decides every request, says it is done only once the light reads back changed, and records who asked. Commands are read by code, never by the model. Control from BRAM's own page or Telegram needs the second factor. Nothing else can be controlled.

## 0.67.0

Update BRAM in HACS, then restart Home Assistant. Update the BRAM Server (pull the new image).

- Chat knows where people are, for the people you pick under **Privacy > Where these people are**: "Where is Mom?", "Is she almost home?" It answers with home or the zone, how far from home in a straight line, and whether they are heading home. Exact positions stay in Home Assistant.
- **Look places up on OpenStreetMap**, under **Privacy**, off by default: "Has Mom passed Walmart yet?" finds the place by name, with no zone, and says whether it is most likely behind her or still ahead. Straight-line guesses, not roads.

## 0.66.0

Update BRAM in HACS, then restart Home Assistant. The server needs no update.

- **Add devices**, the new easiest way to share: pick devices, and BRAM keeps the readings it understands, then lists them all checked so you can uncheck any. Settings, diagnostics, buttons, and location are left out by themselves. **Choose one by one** is now **Single sensors**, for one sensor at a time.

## 0.65.0

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- One summary per camera event: while an event goes on, BRAM takes the camera's picture every 10 seconds, drops the ones that barely changed, and when it ends your model says what happened from first to last. The first quick description still comes at once.

## 0.64.1

Update BRAM in HACS, then restart Home Assistant. The server needs no update.

- A parked car is not told again: after a car is told on a camera, another car there within 6 hours is taken as the same one, such as after a moving camera turns back, and is listed instead of sent.

## 0.64.0

Update BRAM in HACS, then restart Home Assistant. Update the BRAM Server (pull the new image).

- **Also tell me about important things during quiet hours**, under **People and times**: off, only urgent things come in quiet hours; on, important ones too, such as a failed integration, a full disk, a failed print, or a failed sign-in. Routine ones always wait.
- Findings show each one's level: Urgent, Important, or Routine.

## 0.63.0

Update BRAM in HACS, then restart Home Assistant. The server needs no update.

- **Whole devices**: under **What BRAM can see > Choose one by one**, share every reading of a device at once, such as a washer, instead of picking each one.
- Quick setup, Suggestions, and Add by type and room no longer offer what is not part of the house: a car's doors and trunk, Frigate's own sensors, a door sensor's tilt, and accounts such as a wall tablet's.

## 0.62.0

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- BRAM explains its findings: **Story** under Findings now starts with the likely cause, what to do, how often it happened and how long it lasted, and other findings that started just before it. The likely cause also shows under **Needs you** and in its window on Home. Fixed words and BRAM's own record; no model.

## 0.61.0

Update BRAM in HACS, then restart Home Assistant. Update the BRAM Server (pull the new image).

- Learning counts your nights from your bedtime helper, if you chose one under **People and times**: from when it turns on to when it turns off, whatever the motion sensors do. Its on and off are sent to the BRAM Server for this.

## 0.60.0

Update BRAM in HACS, then restart Home Assistant. Update the BRAM Server (pull the new image).

- BRAM's settings in Home Assistant are reorganized: **Quick setup**, **What BRAM can see**, **People and times**, **What BRAM watches**, **Learning**, and **Privacy**. **People and times** has everything about who is told and when on one page: phones, night hours with your bedtime helper, quiet hours, and the daily summary. Night hours moved there from the locks page, and **Messages** and **Server access** were renamed. Nothing you set changes.
- Both sides now say where the other side's settings are.

## 0.59.0

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- Learning counts nights again in homes with presence sensors: a sensor busy through most nights, such as one that sees someone breathe in bed, is now left out by BRAM itself, instead of keeping every night from being quiet.
- When nights are not counting, History > Learning and Learning on Home say why: never quiet for 3 hours, not fully recorded, and which sensors were left out.
- Settings > Model warns that Ollama has no login, and never to forward its port.
- 14 more hard rules have tests proving them: 30 of 54. The rest are for features not built yet.

## 0.58.0

Update BRAM in HACS, then restart Home Assistant. Update the BRAM Server (pull the new image).

- Cameras tell you less from what you taught: once you said something on a camera doesn't matter, routine messages there (a stranger, a package, a car that stays) wait up to 45 seconds for your model, and are not sent if it is sure the picture is only that, such as your own car. Each one held is listed with why. A person while everyone is away, at a door, or at night is never held, and a slow or unsure model never holds anything.

## 0.57.0

Update BRAM in HACS, then restart Home Assistant. Update the BRAM Server (pull the new image).

- BRAM learns by itself what to tell your phone less, with nothing to answer: something that usually fixes itself within an hour, such as a car that goes offline when it sleeps, waits an hour first; something that keeps coming back is told at most once a week. Never safety, silent sensors, anything urgent, or a door left open. Each one held back is in its finding's story with why, and **Allow stopped messages** undoes it all.
- Hard rules F4 and C6 changed, with the owner's approval, to allow this for routine messages only.

## 0.56.0

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- BRAM learns by itself which findings are not worth a window on Home: ones that keep fixing themselves, keep coming back, or that you keep hiding or never act on. They stay listed under **Needs you**, with why. Safety, silent sensors, and anything urgent or new always open a window, and phone messages do not change.

## 0.55.4

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- **Looking at** on Home no longer shows a picture; it was the same one as the window in the middle. Tap a camera there to open its window.

## 0.55.3

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- Tell BRAM what any camera picture was, not only ones it sent your phone: each camera under **Settings > Cameras** shows its last picture with **It matters** and **Doesn't matter**, and on Home, tapping the picture or a camera under **Looking at** opens its window.
- **Describe what it sees** is open under each camera, instead of folded away.

## 0.55.2

Update BRAM in HACS, then restart Home Assistant. Update the BRAM Server (pull the new image).

- Dropdowns on BRAM's page are dark, with the page's own color, instead of a white list.
- A monitor you add for a machine also covers BRAM's automatic one on the same address, whatever the port, so the same machine is not listed twice.
- The System count says how many are still on their first check, instead of counting them as not linked.
- The Configure menus in Home Assistant now say everything Watching, Cameras, and Learning cover.
- Docs: a screenshot of the Watching menu.

## 0.55.1

Update the BRAM Server (pull the new image).

- Monitors around the brain say "checking" until the first look, instead of "0 of 1 up".
- Docs: new screenshots of Home, Findings, and History; the README status and the model table say what is built now.
- Docs: about 30 pages merged into 8, each with what is on it at the top: Installing, Using BRAM, What BRAM tells you, Cameras, Chat and voice, Settings, How BRAM works, and the Plan. Nothing was removed; old links point to the right section.

## 0.55.0

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- Cloud models, for anyone without their own: under **Settings > Model**, choose OpenAI, Anthropic, Google Gemini, or another OpenAI-compatible service, enter its key, and pick a model. BRAM tries it before saving. Nothing goes to the cloud until you choose this, BRAM never falls back to the cloud when your own model is down, and camera pictures go to it only with their own switch. Choosing your own model again forgets the key.

## 0.54.0

Update both: BRAM in HACS (then restart Home Assistant) and the BRAM Server (pull the new image).

- Learning suggests telling you about lights, switches, and fans often left on while everyone is away, from the last 28 days of history. Approve one, and you are told when it has been on for ten minutes after everyone leaves. BRAM never turns anything off. See [Left on while everyone is away](docs/watching.md#left-on-while-everyone-is-away).

## 0.53.0

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- BRAM watches what it relies on without being asked: your model, and Whisper and Piper once voice is set up. They show under Monitors and around the brain, and you are told if one goes down.
- Memory for each person: saying "Don't remember me" turns memory off for whoever says it and forgets what was theirs; "You can remember me" turns it back on. **Settings > Memory** lists each person with **Remember**. When you correct BRAM, it reminds you that "Remember that..." keeps it.

## 0.52.4

Update the BRAM Server (pull the new image).

- Memory understands more ways of saying it: "Bram, remember that...", "Can you remember...", "Don't forget that...". If your model claims it will remember something BRAM did not keep, a note under its answer says it was not saved.
- BRAM's name on Home is smoother, with a soft glow, and stays while it speaks.

## 0.52.3

Update BRAM in HACS, then restart Home Assistant. The server has no change; updating it too keeps the versions the same.

- Fixed: connecting your router made every device on your network a "new device". A device is now known by its hardware address whichever source reports it, and each source's first look learns what is already there; only devices that join after it are told.

## 0.52.2

Update the BRAM Server (pull the new image).

- Connecting the router: BRAM follows the router when it sends BRAM to its own other address, such as from http to https or another port; works with newer OPNsense versions' names for the ARP table; takes the key and secret pasted with `key=` and `secret=`; and says which is wrong, the key or its privileges.

## 0.52.1

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- BRAM's voice on Home moves as it speaks: the dot rings follow the words sound by sound, opening on each syllable and pausing at commas and full stops, for as long as the answer takes, and the rest of the brain steps back. When quiet, the rings still breathe.
- Everything BRAM watches orbits the brain: your monitors, router, cameras, and model join Home Assistant and the rooms. One that is down turns red.
- When Home Assistant drops, a red window says so over the brain, the rings go red, and BRAM says Home Assistant isn't answering and since when, instead of telling you to set it up. When it is back, a window says so.

## 0.52.0

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- The brain on Home: a turning geodesic sphere inside rings of glowing dots that wave with BRAM's voice. When it answers you, BRAM's name forms in the middle from dots, then scatters.
- Lines draw out from the brain to your room readings in turn, such as LIVING ROOM 74°.
- Moving between pages, panels fold into a line and the new ones unfold one after another, with a brief flicker. Off when your device asks for reduced motion.

## 0.51.0

Update both: BRAM in HACS (then restart Home Assistant) and the BRAM Server (pull the new image).

- Learning suggests nightly checks. From the last 28 nights of history, BRAM finds a door, window, or lock that is often still open or unlocked late, and asks on the review page, for example "Check Garage door at 11 PM?". Approve, and each night at that hour it tells you if it is still open. Needs Learning and Keep history on. Remove a check under **Configure > Learning**. See [Nightly checks](docs/watching.md#nightly-checks).

## 0.50.2

Update the BRAM Server (pull the new image).

- The send, talk, and speak icons are the same size and evenly spaced in the chat box.
- The cards on Home are wide enough for the whole room name on their tab.

## 0.50.1

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- Home has a new command bar along the bottom: the pages on each side and the chat box in the middle, with send, talk, and speak as icons inside it.
- The brain takes on the color of what just happened, such as warm yellow for lights or green for people, for a few seconds.
- Settings and Messages show one section at a time, with tabs, instead of uneven columns. Each camera's switches sit side by side.
- The cards on Home do not repeat the room: under the MASTER BEDROOM tab, "Motion detected".

## 0.50.0

Update both: BRAM in HACS (then restart Home Assistant) and the BRAM Server (pull the new image).

- Memory, off until you turn it on under **Settings > Memory**. Say "Remember that...", "Forget about...", or "What do you remember?" in chat, Assist, or Telegram. What fits each question goes to your model as information, never as orders. Your conversation carries over between the page, Assist, and Telegram, and after a restart. See, change, or delete every memory on the page; turning memory off offers to forget everything. See [Memory](docs/chat.md#memory).

## 0.49.0

Update both: BRAM in HACS (then restart Home Assistant) and the BRAM Server (pull the new image).

- Connect your router: on BRAM's page, **Settings > Router**, with a read-only API key. BRAM then sees every device on every network and VLAN, which Home Assistant alone cannot, and the router's firmware updates, for the security check. OPNsense for now. BRAM only reads, and the router's certificate is pinned. See [Connect your router](docs/watching.md#connect-your-router).
- The docs say plainly that Home Assistant only sees its own network.

## 0.48.0

Update BRAM in HACS, then restart Home Assistant. The server has no change; updating it too keeps the versions the same.

- The security check now also tells you about a new device on your network, from Home Assistant's own network discovery and any router integration, urgent if everyone is away; a new Zigbee, Z-Wave, Matter, Thread, or HomeKit device paired; Z-Wave locks without S2 security; a router update waiting or guest Wi-Fi on; and apps with protection off or ports open. It first learns what is already there.
- It runs every 10 minutes instead of every hour. See [Security check](docs/watching.md#security-check).

## 0.47.0

Update both: BRAM in HACS (then restart Home Assistant) and the BRAM Server (pull the new image).

- Teach BRAM a camera. Under **Settings > Cameras**, describe what each camera sees in your own words, with its picture now beside the box. Camera windows on Home and camera messages on your phone ask **Does it matter?**, and on Home you can say what it was, such as "the neighbor in his driveway". Your model gets both with every picture from that camera, so it learns your home. Your answers are under **What you taught BRAM**, each with **Forget**. They teach only; nothing is held back. See [Teach BRAM a camera](docs/cameras.md#teach-bram-a-camera).
- **Not news** is replaced by **Does it matter?**. What you already marked stays under **Not news**.

## 0.46.0

Update both: BRAM in HACS (then restart Home Assistant) and the BRAM Server (pull the new image).

- The BRAM camera card is a list, newest first, under Today, Yesterday, and older days: an icon, what happened, the time and camera, your model's words, and Frigate's picture. Choose how many with `count`, 1 to 20.
- Fewer messages: two routine messages at once are one, where it took three. A routine message waits 20 seconds for others coming up with it. Important ones, such as unlocked at night or open while everyone is away, never wait.

## 0.45.1

Update both: BRAM in HACS (then restart Home Assistant) and the BRAM Server (pull the new image).

- Names come from Home Assistant first: the name you gave the entity, then the name you gave its device, then the name Home Assistant shows. BRAM uses a room and type only when there is no real name at all.
- Home no longer shows a card when motion ends.

## 0.45.0

Update both: BRAM in HACS (then restart Home Assistant) and the BRAM Server (pull the new image).

- Camera messages on your phone have **Not news**, beside **Stop these**. It keeps BRAM quiet about the same kind of thing on that camera in the same Frigate zones, as on Home, and is listed under **Settings > Cameras > Not news**. **Stop these** still stops that kind of message from that camera altogether.

## 0.44.0

Update both: BRAM in HACS (then restart Home Assistant) and the BRAM Server (pull the new image).

- Camera windows on Home open only for events BRAM told you about, or held for quiet hours. Everything else only updates **Looking at**.
- **Not news**: on a camera window, say an event is not news and what it is, such as "the neighbors' driveway". BRAM stops telling you, on Home and on your phone, about the same kind of thing on that camera in the same Frigate zones, and your model uses what you wrote. Undo under **Settings > Cameras > Not news**.
- The camera docs explain drawing a zone in Frigate over only your own driveway, the surest way to leave out the neighbors.

## 0.43.1

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- Camera windows on Home no longer pile up: a new camera event replaces the last camera window.
- The version shows next to BRAM's name at the top of every page.

## 0.43.0

Update both: BRAM in HACS (then restart Home Assistant) and the BRAM Server (pull the new image).

- Ask a camera: "Is anyone on the porch?" in chat, Assist, or Telegram. BRAM takes that camera's picture now and your model answers from it. Only cameras with **Describe** on can be asked. See [Ask a camera](docs/cameras.md#ask-a-camera).
- The BRAM camera card for dashboards: Frigate's picture of the latest event with what happened and your model's description. Add a card and search for **BRAM camera**; nothing to install. See [the card](docs/cameras.md#the-bram-camera-card).
- One message instead of several: night and away messages that come due together, such as two windows open when everyone leaves, arrive as one, such as "Everyone I track is away, and these are open or unlocked: My window and Mom's window."

## 0.42.0

Update both: BRAM in HACS (then restart Home Assistant) and the BRAM Server (pull the new image).

- Cameras, part 4: your own model can describe each event in a sentence or two. Turn on **Describe** for a camera under **Settings > Cameras**; it is off for every camera until you do, and pictures go only to a model on your own network. The words show in the event's window on Home, in **Looking at**, and in a phone message when they are ready in time. A slow model never holds a message back. See [Descriptions](docs/cameras.md#descriptions-from-your-model).

## 0.41.0

Update both: BRAM in HACS (then restart Home Assistant) and the BRAM Server (pull the new image).

- Cameras: a person at a door that is open or unlocked, and a car. A car is told only if it stays at least 30 seconds in the zones you choose, such as the driveway, so one driving past is left out.
- Set up each camera under **Configure > Watching > Cameras > Set up one camera**: the doors and locks it looks at, which Frigate zones count, picked from Frigate's own zones, and which messages it sends. With zones, a person on the sidewalk is not at your door.
- **Configure > Watching > Cameras** is now a small menu: **What to tell me** and **Set up one camera**.

## 0.40.5

Update the BRAM Server (pull the new image).

- The version on Home turns amber only when the two halves differ in features, such as 0.40 and 0.41, not for a fix on one side.

## 0.40.4

Update the BRAM Server (pull the new image). Home Assistant needs no update, but stay on 0.40 there.

- Home shows what is running at the top: the server's version and BRAM's in Home Assistant, in amber when they differ.
- The cards that say what just happened look like the alert windows, with the room on a tab, and take turns in four places around the brain so they never cover each other.

## 0.40.3

Update BRAM in HACS, then restart Home Assistant. The server has no change; updating it too keeps the versions the same.

- Night can follow your bedtime: under **Configure > Watching > Locks, doors, and windows > Night hours**, choose helpers or sensors that are on while someone is asleep. It is night while any of them is on, as well as during your night hours. See [Night hours](docs/watching.md#night-hours).

## 0.40.2

Update both: BRAM in HACS (then restart Home Assistant) and the BRAM Server (pull the new image).

- Alert windows on Home look like the command center's screens: see-through, cut corners, a glowing edge, corner brackets, a label tab, and a framed picture. The newest is open and older ones fold to their title.
- Fixed: camera windows and **Looking at** had no picture when snapshots are off in Frigate, which is Frigate's default. BRAM now uses the event's thumbnail, or else the camera's latest frame. Phone messages use the thumbnail too.
- Camera names read the way people say them: `RoofCamera` is shown as **Roof camera**.

## 0.40.1

Update BRAM in HACS, then restart Home Assistant. The server has no change; updating it too keeps the versions the same.

- Names: a device name that ends in part of a hardware address, such as `HLK-LD2410 65B2 Motion`, is shown as its room and type, such as **Master Bedroom motion**. The name people use is now used everywhere: messages, the daily summary, problems, settings lists, and BRAM's device page, not only on BRAM's page.

## 0.40.0

Update both: BRAM in HACS (then restart Home Assistant) and the BRAM Server (pull the new image).

- Camera messages: a person while everyone is away, a person at night, a person Frigate does not know, and packages, for the cameras BRAM watches. Turn them on under **Configure > Watching > Cameras** in Home Assistant. With the Frigate integration installed, each message shows Frigate's picture. The same thing on a camera is told once in 30 minutes, and one person passing several cameras is one message. **Stop these** works per camera. See [Cameras](docs/cameras.md#what-it-tells-you).

## 0.39.0

Update both: BRAM in HACS (then restart Home Assistant) and the BRAM Server (pull the new image).

- Cameras, part 2: BRAM's server tells Home Assistant about each event on the cameras it watches, ready for camera messages. BRAM adds no camera entities; the Frigate integration already has them. With more than one home, choose which one the cameras belong to under **Settings > Cameras**; no other home is told.

## 0.38.4

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- Fixed: temperature sensors outside, such as a back yard or porch sensor, were counted in the inside average on Home and in History. They now count as outside, and are used for the outside temperature when no weather entity is shared. Past readings are shown the right way too.

## 0.38.3

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- Home is a command center: alerts open as windows over the brain. Red ones (safety, and findings that matter most) stay until you close them; others close by themselves. Each has its buttons, and a camera's has its picture.
- While something needs you, red or amber rings keep going out from the brain. While BRAM thinks about an answer, arcs sweep around it.
- A **Monitors** screen on Home shows each monitor up or down, and a monitor going down opens a window.
- **Looking at** shows the latest picture from your cameras and each camera's last event.
- A short break in reaching Frigate is no longer shown as an error; three failed looks in a row, about 30 seconds, are.

## 0.38.2

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- Fixed: connecting Frigate failed with "could not be reached" after the login worked, because only the first part of Frigate's reply was read. Pictures were cut short the same way.

## 0.38.1

Update the BRAM Server (pull the new image). Home Assistant needs no update.

- Connecting Frigate says exactly what went wrong, such as nothing answering at that address and port, or the login port needing `https://`. An address typed without `http://` or `https://` is tried both ways. See [If it cannot connect](docs/cameras.md#if-it-cannot-connect).

## 0.38.0

Update the BRAM Server (pull the new image). Home Assistant needs no update for this one.

- Cameras, part 1: connect Frigate under **Settings > Cameras** and choose which cameras BRAM watches. It reads only, and never changes Frigate. Frigate's login port works with a view-only Frigate user, and its certificate is pinned. Each watched camera's latest event shows under Settings and in a Cameras card on Home, and a camera Frigate gets no picture from says so. Rules and phone messages come next. See [Cameras](docs/cameras.md).
- The plan now covers what BRAM is: the brain of the house that monitors and protects it. Added: security checks to match and go past Home Generative Agent, rules suggested from what BRAM sees, memory across chats, and cloud models for anyone who wants them.

## 0.37.0

Update both: BRAM in HACS (then restart Home Assistant) and the BRAM Server (pull the new image).

- BRAM notices what you do. When you keep hiding the same finding, or are told about it often and never act, it suggests **Stop these** or **Less often** on the review page in Home Assistant, opened from one phone message. Only routine messages, never safety. Nothing changes until an administrator answers.
- Docs: a new guide, [Using BRAM day to day](docs/guide.md#using-bram-day-to-day); a clearer README; every page checked against BRAM itself, with setting names as you see them; new screenshots of the review page, a closer look on Home, and the History page; and the [camera plan](docs/cameras.md) for your approval.

## 0.36.0

Update both: BRAM in HACS (then restart Home Assistant) and the BRAM Server (pull the new image).

- Suggestions have their own review page in the Home Assistant app instead of Repairs. Your phone gets a message that opens it, showing the evidence and each setting now and after. Only a Home Assistant administrator can answer.
- **Hide** takes a finding off the list until it happens again; then it is back. Hidden findings are under **Show > Hidden**.

## 0.35.4

Update BRAM in HACS and restart Home Assistant. Update the BRAM Server (pull the new image) too to keep the versions together.

- Weather entities are offered under **Thermostats, temperature, humidity, and weather**, so the outside temperature is easy to share.
- **Back** in BRAM's Devices and Watching menus returns to the main settings.

## 0.35.3

Update the BRAM Server (pull the new image). Update BRAM in HACS too to keep the versions together.

- Home: a printer whose integration is failing is no longer listed under Needs you. Problems with Home Assistant reports failed integrations, if you turned it on.
- Home: Climate says to share a weather entity when it has no outside temperature.

## 0.35.2

Update both: BRAM in HACS (then restart Home Assistant) and the BRAM Server (pull the new image).

- **Locks, doors, windows, and motion** settings are grouped: Locks, Doors and windows, While everyone is away, and Night hours. Your choices are kept.
- Home: **Story** under Needs you opens that finding with its story, not just the Findings list.

## 0.35.1

Update BRAM in HACS and restart Home Assistant. Update the BRAM Server (pull the new image) too to keep the versions together.

- BRAM's blueprints appear in Home Assistant by themselves, under **Settings > Automations & scenes > Blueprints**. Nothing to import. A blueprint you changed is never replaced.

## 0.35.0

Update BRAM in HACS and restart Home Assistant. The server is unchanged, but update it in Portainer too to keep the versions together.

- New watches, each off until you turn it on under **Configure > Watching**:
  - **Locks, doors, windows, and motion**: open at night, open while heating or cooling, and motion while everyone is away.
  - **Temperature and humidity** (new page): too hot, too cold, near freezing, and humid, with your own limits in your home's unit, and sensors to leave out.
- Two blueprints: **BRAM scheduled check** asks BRAM a yes-or-no question on a schedule and tells you only on yes; **BRAM house summary** sends how the home is doing at a time you choose. See [Blueprints](docs/chat.md#blueprints).
- The plan lists more camera features and blueprints.

## 0.34.1

Update both: BRAM in HACS and the BRAM Server (pull the new image).

- Tapping a BRAM phone message opens it on BRAM's page, under Findings, with its story and buttons, instead of Home Assistant's home page.

## 0.34.0

Update both: BRAM in HACS and the BRAM Server (pull the new image).

- Learning reads its quiet nights and door times from BRAM's history instead of keeping its own notes, so there is one record. It needs **Keep history** on. Nights already in history count, so a suggestion can come without another two-week wait. Notes Learning kept before are dropped.
- Docs: 3D printers start switched off.

## 0.33.0

Update both: BRAM in HACS and the BRAM Server (pull the new image).

- **Stop these** and **Less often** on BRAM's page: under Needs you on Home and beside findings, whenever your phone was given them. Home Assistant accepts only a button it offered for that message, once. Acknowledge stays on the phone only.

## 0.32.4

- History: while it is off, the History page starts with a large **Start keeping history** button, and the Keep history switch is larger.
- Home: with history off, Climate shows **Turn on history**.
- Home: click a side screen's tab to fold it to just the tab. The browser remembers which are folded.

## 0.32.3

- Home: the 3D printers screen shows only printers that are printing or paused. A printer whose integration is failing is still under Needs you.
- Home: the left side's scroll bar is on its outer edge, away from the brain.
- Home: the side screens sit flat instead of leaning in, so they are easier to read, and the dock's round buttons are all one size. Speak answers lights up when on, with no checkbox.
- 3D printers: only the printers you switch on in **Configure > 3D printers** are watched, shown on Home, or mentioned. A printer starts off. **After updating, switch on the printers you want.**

## 0.32.2

- Home: on a shorter screen, each side scrolls when its screens do not all fit, instead of running off the bottom.
- Home: Speak answers is a round switch in the dock, so the dock stays on one line.

## 0.32.1

- Home: a 3D printers screen again, shown only while a print is running or paused, or when a printer has a problem: progress, time left, file, and temperatures against target.
- Home: each finding under Needs you has **Story**, which opens Findings, and **Hide**, which takes it off the list without changing what is sent to your phone.
- Home: click a system on the orbit, or the House, System, 3D printers, Climate, or What I did screen, and a closer look opens over the brain: every lock and door, each thermostat and room sensor, who is home, each room and what is in it, every printer, what is not reporting, and every message today with why. Escape or Close puts it away.
- The sign-in page shows BRAM's name larger, with what it stands for.

## 0.32.0

- A new Home page: BRAM's brain of light in the middle with your home's systems orbiting it. When something happens, that system flashes and a pulse runs into the brain. Screens down both sides lean in and turn flat when you point at them: Today, House (your rooms from Home Assistant's areas, lit where someone moves, amber where something is open), System, Watching, Looking at, Climate, Needs you, I noticed, and What I did, each saying why.
- BRAM's words appear under the brain as it says them, with what it is doing: watching, listening, thinking, or speaking. With voice on, the ring around the brain follows the real sound.
- I noticed: a room sensor that reads warmer or cooler than its thermostat over the week.
- A 3D printer whose integration cannot start is shown as failing, under Needs you. One that was removed or ignored is no longer shown.

## 0.31.0

- A new Home page built around what BRAM is doing: what it is watching, with live countdowns; what it told you or held back, and why; what needs you; and the day's climate, printers, and its own health. When something happens, a card appears beside BRAM's core and drifts away, and the core pulses. Its rings show who is home, climate running, a print, and nights learned, with the words beside them.
- BRAM keeps a short note each time it holds a message back, with why: quiet hours, already told this month, or the same problem still going.
- Home Assistant tells the server what is counting down, such as a door open for 7 of its 10 minutes, a print's end, and when night starts.

## 0.30.0

- BRAM's options in Home Assistant are six pages instead of ten: Quick setup, Devices, Messages, Watching, Server access, and Learning, each with a line saying what it is for. Every switch says what it does when on.
- Home: readings across the top (outside, inside, climate running, printing, home, open), 3D printers with progress rings and temperature meters, turning gauges, and a calmer radar that names only what is on, the chosen sector, and what you point at.

## 0.29.0

- One set of rules decides how often every routine message reaches your phone: each time, once until fixed, or a reminder at most once a month. Maintenance wording, such as lubricate, clean, filter, or firmware, makes it a reminder from any device.
- A **Less often** button, from the third time in a week, sends that message at most once a day. Nothing becomes quieter unless you tap it.
- Safety alerts, and locks and doors at night or while away, are never held back.

## 0.28.6

- Printer messages are graded: a maintenance reminder is sent once a month at most, and a problem that comes and goes is told once, then again only after a day fixed. Everything still shows in Findings.

## 0.28.5

- Left open can cover doors, windows, and garage doors separately. Turn windows off if you sleep with them open; open while everyone is away still covers them.

## 0.28.4

- A shared thermostat, water heater, or appliance brings its other readings, such as hot water left or compressor health. Select it on Home to see them; chat knows them.
- An entity deleted in Home Assistant is dropped instead of showing unknown forever. One already gone is listed in Findings.
- Problems: a device whose own alert or error count is above 0, or whose health reading drops below 50%.

## 0.28.3

- Water heaters, valves, vacuums, mowers, and humidifiers have their own section, Appliances. A water heater shows its mode and setting.
- An entity renamed in Home Assistant keeps being watched under its new name instead of showing unknown.
- A 3D printer removed or disabled in Home Assistant leaves BRAM's Home page.
- People show only in the People panel on Home, not again in Active now, the radar, or Sectors.

## 0.28.2

- An entity you disable in Home Assistant is no longer watched or shown as unknown. BRAM follows at once, and lists it in Findings.
- Names that repeat the device name, or use underscores, read normally.

## 0.28.1

- Names with serial numbers in them, such as `H2D_0947AJ612800457`, show as the model, or the room and type, instead. Names you set in Home Assistant come first.
- A printer's problem shows what the printer says, such as a Bambu HMS message.

## 0.28.0

- Choose which 3D printers BRAM watches: BRAM > Configure > 3D printers.
- Fixed: emptying the list in Recommended setup or BRAM's suggestions shared everything in it anyway. Both pages now list what will be shared, with **Leave these out** for anything you do not want.

## 0.27.1

- Clearer wording on the Learning page in Home Assistant, with what each choice does.
- BRAM's History page shows how many nights are noted and any suggestion waiting.

## 0.27.0

- 3D printers, found by themselves: Bambu Lab, Moonraker, OctoPrint, PrusaLink, and similar. Progress, time left, and temperatures on Home; told when a print ends, pauses, or a heater is left on; each print remembered if history is on. Watches only. Off until you turn it on.

## 0.26.0

- BRAM finds problems with Home Assistant by itself: failed integrations, repeating errors, repairs, low batteries, offline devices, stuck sensors, broken automations, old backups, and a full disk. Told once, and again when fixed. Off until you turn it on.
- Configure: "What chat may look up" is now "What BRAM may look into", and "Watch locks, doors, and security" is "What BRAM watches for".

## 0.25.1

- The HACS page explains what BRAM does, how to install and use it, what to ask, and what to try when something is wrong, with pictures.

## 0.25.0

- Clean up history: see what each device uses, then shorten, delete, or stop keeping it. Nothing goes until you confirm the exact list.
- Ask in chat, such as "delete hall motion readings older than 90 days". Chat only makes the list.
- BRAM asks when its history is 80% full.

## 0.24.0

- Findings: one list of everything BRAM found, with how often, whether you were told, and when it ended. Covers phone messages, lock and door rules, safety, security, and monitors.
- Home Assistant catches the server up after a disconnect.
- Chat knows what is open.
- Learned nights are copied into the server's database.

## 0.23.0

- BRAM can keep history in its own database: readings, every heating and cooling run with its settings, and device changes. Off until you turn it on under History.
- Brings in hourly averages Home Assistant already keeps, if history sharing is on.
- Compares each thermostat with the other temperature sensors in its room.
- The radar shows the room a person is in, as the People panel does.
- Ask how long heating or cooling ran. The page has a History section, with the space used.

## 0.22.1

- Security check: a token is reported by age. It said "not used", which Home Assistant does not record.
- Security check: UPnP wording no longer claims the router allows it, and cameras on 3D printers are left out.
- Chat answers a security question with what was found first.
- The chat scroll bar matches the page.

## 0.22.0

- Optional second factor for signing in to BRAM's page: authenticator app codes, with recovery codes.

## 0.21.0

- BRAM can suggest better night hours and left-open time from your activity, for you to approve in Repairs. Off by default.
- Friday and Saturday nights can have their own night hours.
- Removing BRAM from Home Assistant deletes everything it kept there.

## 0.20.0

- Ask "Is my home secure?" for a read-only check of Home Assistant, and optionally be told when it finds something new. Both are off by default.
- Three or more routine phone messages at once become one. Safety alerts are never grouped.

## 0.19.0

- The command look covers every page, including sign-in.

## 0.18.1

- Devices on the command deck are larger, with icons and names, and open their details when clicked.

## 0.18.0

- Rooms need no setup: BRAM reads each room's presence from its own sensors in Home Assistant, and finds a person's room sensor by name.

## 0.17.1

- Choose the sensor that says which room each person is in.

## 0.17.0

- Location: floors, the room a person is in, and named places such as Work. The command deck can be arranged by type or by room.

## 0.16.0

- Richer devices: people's photos, what is playing, brightness, battery, room, and how long, on the deck and in chat.
- Getting started and BRAM's reactions show on the command deck.

## 0.15.0

- A real command deck: a full-screen live map of the house with gauges, sectors, activity, and an event log, in four colors.

## 0.14.1

- Choose phones that get safety alerts only.

## 0.14.0

- Command look for BRAM's home page, with alerts and every shared device live. Choose Classic in Profile for the old look.
- Safety sensors now include carbon monoxide, gas, heat, safety, and tamper.
- Any other sensor can be shared for chat.

## 0.13.0

- BRAM can also see media players, voice assistants, thermostats, temperature, humidity, switches, and fans.
- A configuration guide with every model, engine, port, and file.

## 0.12.0

- Voice setup in one button: BRAM finds Whisper and Piper, you choose and hear a voice, and test both. It explains what to do if they are missing.
- Recommended setup in Home Assistant: one page with sensible choices.
- Mood on the device page, and a Visit button that opens BRAM's page.
- The out-of-date warning ignores small fixes.

## 0.11.0

- Daily summary on your phone at a time you choose. Off until set.
- History answers use lengths worked out by code, and show the recorded changes under the answer.

## 0.10.0

- Chat can look up history ("when was the back door last opened?") and Home Assistant problems ("any errors?"). Both are off until you turn them on.

## 0.9.0

- BRAM's suggestions: what it most needs to see and cannot yet.
- Add devices quickly: BRAM finds what it understands by type and area, and you choose what to share.
- A documentation index, and pages for devices, settings, monitors, personality, watching, and stored data.

## 0.8.0

- Watch locks and doors: unlocked at night, open or unlocked while everyone is away, left open, or offline. All off until you turn them on.
- Guides to how BRAM works, security, and the roadmap.
- Approvals will be a tap on your phone; a PIN is optional.

## 0.7.0

- BRAM can be chosen as a conversation agent in Home Assistant's Assist. It answers only about that home and cannot control anything.
- Telegram voice notes, if chat and hearing are set up.

## 0.6.3

- BRAM warns, on its page and in Home Assistant's Repairs, when the server and Home Assistant sides are different versions.
- Home Assistant options are split into a short menu with grouped choices, and device page names are plain.
- Device page names stay right after Home Assistant restarts.

## 0.6.2

- Monitors show their type and why they are not answering, and the type must be chosen.

## 0.6.1

- Frigate monitors work whether or not you type `https://`.

## 0.6.0

- Voice: hold to talk on the home page, and spoken answers, through your own Whisper and Piper. Off until set up.
- ntfy setup by QR code or link, and topics short enough to type. Press **New secret topic** to get a short one.
- Frigate monitors work with the login port, 8971.
- Optional stacks: `compose.full.yaml` with everything, or `compose.voice.yaml` with only Whisper and Piper.

## 0.5.0

- Chat with BRAM on its home page. It answers from live state, shows the sensor readings it should match, cannot control anything, and saves nothing.
- Optional chat through Telegram, off by default.
- **Allow stopped messages** button in Home Assistant.
- New monitors are checked as soon as they are added.
- Step-by-step guides for installing and for alerts.

## 0.4.0

- Leak, smoke, and silent-sensor alerts from Home Assistant to your phone, with reminders until acknowledged and quiet hours in BRAM's options. They work without the server.
- Telegram and ntfy messages when Home Assistant is lost, or a monitored Ollama, Frigate, or device stops answering. Both are off until you turn them on.
- Messages page with quiet hours, test messages, and stopped messages.
- A livelier home page and a shorter menu.
- ntfy is part of the Docker stack.

## 0.3.0

- The config page has a menu, an overview, its own log page with filters, and a profile for your username, password, and signed-in devices.

## 0.2.0

First versioned release. Early development: watches and logs only.

- Hard rules, design, and user documentation.
- Ollama model connection and `bram-bench`.
- M1: encrypted one-time pairing, read-only Home Assistant integration, `bram-server`, and Docker Compose.
- Prebuilt server image, Portainer instructions, clean shutdown, and immediate container logs.
- Lights and motion can be chosen, and the BRAM device page shows what BRAM believes about each entity.
- Log: readable times, optional house ID, and a notice when a safety sensor recovers.
- Logo, a fuller HACS page, and an icon for each kind of entity.
- First-run setup page, and pairing from the config page; no command line needed.
- Config page: status, log, local model, and personality with a live sample.
- House state with explicit unknowns, append-only audit log, and a log-only watcher.
- Test fakes, rule coverage check, and documentation check.
