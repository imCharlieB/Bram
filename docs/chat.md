# Chat and voice

Talking with BRAM: chat, memory, voice, its personality, and blueprints.

On this page: [Chat](#chat) · [Voice](#voice) · [Personality](#personality) · [Blueprints](#blueprints) · [Control](#control)

## Chat

Type to BRAM on its home page. It uses the model and personality from **Settings**. The answer shows as your model writes it, so a long answer starts appearing in a second or two instead of all at once at the end.

Your model reads only a short summary of the home with each question, plus every device and room your question names, so questions that are not about the house answer quickly. Replies in a long conversation stay quick too: the model reuses what it already read. When it needs more, such as every open door, it asks BRAM to check, and the page shows **Let me check…** (and says it, with **Speak answers** on) while it reads that part.

| It can | It cannot |
|---|---|
| Answer about the entities you shared, your monitors, and recent alerts | Unlock, open, or approve anything |
| Turn the lights and switches you shared on or off, once you turn on [Control](#control) | Search the internet |
| Look at a camera you named, or tell you what all of them detected lately, if they have **Describe** on: see [Ask a camera](cameras.md#ask-a-camera) | |
| Answer general questions from the model's own knowledge | |
| Set [reminders and watches](#reminders-and-watches) | |
| Keep up with the current conversation | Remember it later, unless [memory](#memory) is on |

- BRAM [finds problems](watching.md#problems-with-home-assistant) by itself; chat is for asking about them.
- **It can look things up if you let it.** In **BRAM > Configure > Privacy**:

| Turn on | Ask | It reads |
|---|---|---|
| **History of shared devices** | "When was the back door last opened?" "How often did the garage open this week?" | 10 days of one to three devices named in the question, only devices BRAM can see |
| **Cameras** | "Is anyone on the porch?" "What's in the driveway?" | The camera's picture now, for cameras with Describe on. See [Cameras](cameras.md#ask-a-camera) |
| **Home Assistant problems** | "Any errors in Home Assistant?" "Any low batteries?" | Grouped errors and warnings, failed integrations, open repairs, low batteries, updates |
| **Where these people are**: pick people | "Where is Mom?" "Is Mom almost home?" | For each person you picked: home, or the zone they are in, or how far from home in a straight line and whether they are heading home. Exact positions stay in Home Assistant |
| **Look places up on OpenStreetMap** | "Has Mom passed Walmart yet?" "Is she near the gas station?" | The place, found by name between them and home, with no zone needed, and whether it is most likely behind them or still ahead. Home Assistant sends the place's name and a rounded area to OpenStreetMap |
| **Security check** | "Is my home secure?" "Is anything exposed?" | See [Security check](watching.md#security-check) |

  [BRAM's own history](guide.md#history-and-trends) is separate: press **Start keeping history** on BRAM's **History** page. Then you can ask "How long did the AC run each day?" and it reads heating and cooling runs, and thermostats against room sensors, for 7 days.

  Lengths of time are worked out by code and shown under the answer, because models are bad at arithmetic. Use the device's name in a history question. Causes it suggests for a problem are guesses, and it fixes nothing.

- **Check important answers.** Models make mistakes. Under an answer BRAM lists what the matching sensors actually say. *Unknown* means it cannot tell.
- **"Anyone home"** covers only people you shared. It is not proof the house is empty.
- **Nothing is saved to disk** unless [memory](#memory) is on. Without it, a chat is forgotten when you clear it, sign out, leave it for 30 minutes, or restart the server. The last 12 messages are kept in mind.
- **Stays on your network** with your own model. With a cloud model you chose under **Settings > Model**, your question and what BRAM shares about your home to answer it go to that service.
- It answers one question at a time, and shares your model with anything else using it.
- It is not an emergency service and cannot call one.

### What to ask

| Ask | Needs |
|---|---|
| "Is the back door locked?" "Who is home?" "What's on?" | The device shared |
| "When was the garage last opened?" | **History of shared devices**, under **Privacy** |
| "Any errors in Home Assistant?" "Low batteries?" | **Home Assistant problems**, under **Privacy** |
| "How is the print going?" | **Watch 3D printers** on, and the printer switched on, under **Watching > 3D printers** |
| "Is my home secure?" | **Security check**, under **Privacy** |
| "Why did Zigbee drop last night?" "Has the front lock done that before?" | Nothing: it reads BRAM's own findings from the last 30 days, open or over, with each one's story, likely cause, what to do, how often it happened, and what started just before it |
| "Where is Mom?" "Is she almost home?" | **Where these people are**, under **Privacy**, and location on their phone in the Home Assistant app |
| "Has Mom passed Walmart yet?" | Also **Look places up on OpenStreetMap**, under **Privacy** |
| "How long did the AC run each day?" "Is the bedroom thermostat reading right?" | **Keep history** on, on BRAM's History page |
| "Delete hall motion readings older than 90 days" | **Keep history** on. You confirm the list on the page |
| "Help me set up" "What's left to set up?" | Nothing: it says what is done and what is left, and where to open the setup guide. Chat itself never changes a setting |
| "Remind me in an hour to take the turkey out" "Tell me if the garage is open after 10 PM" | Nothing. See [Reminders and watches](#reminders-and-watches) |

### Reminders and watches

Say them in chat, on BRAM's page or in Telegram. They only ever send a message to the phones chosen in Home Assistant; nothing is controlled.

**Reminders.** "Remind me in an hour to take the turkey out", "remind me at 9:30 PM to lock up", "remind me tomorrow at 7 AM to call the vet", "remind me in 20 minutes to check the oven". BRAM's own code reads the time, never the model, and says it back: "OK. At 8:40 PM I'll remind you: take the turkey out." Without a time it asks for one instead of guessing. "At 6" said in the evening means 6 AM tomorrow, and the reply says so.

- At that time your phones get **BRAM reminder** with your words, even in quiet hours, since you asked for it.
- Reminders are kept on the server, so a restart or an update does not lose them. If Home Assistant is away at that time, it is sent when it is back, up to a day late.
- "What are my reminders?" lists them. "Cancel the turkey reminder" or "cancel all my reminders" cancels them, as does **Cancel** under **Messages > Reminders**.

**Watches.** "Tell me if the garage is open after 10 PM", "let me know if the shed goes over 90 for half an hour", "tell me when Alex is home". Your model reads your words once and picks the device, using the devices BRAM can see. BRAM then says the watch back in its own words, from the rule itself: "Here's the watch: Garage door is open, between 10:00 PM and 6:00 AM. I'll tell you once each time it happens. Say yes to save it." Nothing is saved until you say yes.

- From then on, code alone checks it every 30 seconds against the live home; the model is not asked again. Unknown or unavailable is never true.
- You get **BRAM watch** once each time it starts happening, after how long you said, within the hours you said, even in quiet hours. It is told again only after it stopped, not within 10 minutes, and at most 10 times a day.
- A watch can be about something open, closed, locked, unlocked, on, or off; a number above or below a limit, such as a temperature; or a person home, away, or in a named place.
- A question, such as "tell me when the garage was last opened", is answered as a question, not made into a watch.
- "What are my watches?" lists them. **Remove** under **Messages > Reminders** removes one. At most 30.

### Memory

Off until you turn it on, on BRAM's page: **Settings > Memory**, then **Turn on** and your password. Then, in chat on BRAM's page, Assist, or Telegram:

| Say | BRAM |
|---|---|
| "Remember that the neighbor's name is Joe." | Keeps it: "I'll remember that: the neighbor's name is Joe." |
| "What do you remember?" or "What do you remember about Joe?" | Lists what it remembers |
| "Forget about Joe." | Forgets each memory with those words |

Other ways work too: "Bram, remember that...", "Can you remember...", "Please remember...", "Don't forget that...", "Keep in mind...". These are handled by BRAM itself, not your model, and it only remembers what someone asks it to. If your model ever says it will remember something that BRAM did not keep, a note under its answer says it was not saved. When you ask anything else, the memories that fit go to your model with your question, as information and never as orders: "Remember to unlock the door" cannot unlock anything. Each memory notes who said it, from BRAM's login name or the Home Assistant user who asked in Assist.

Your conversation also carries over: what you said on BRAM's page continues in Assist and Telegram, and after the server restarts. A conversation untouched for a week is let go. **Clear** on Home clears it.

**Each person decides for themselves.** Saying "Don't remember me" turns memory off for whoever says it, and forgets what BRAM kept from them; "You can remember me" turns it back on. **Settings > Memory** lists everyone memory holds something for, each with **Remember** to turn on or off. You may show up under more than one name, such as your BRAM login and your Home Assistant user when you talk through Assist. **This is me** next to a name makes it yours: what BRAM kept for it becomes yours, and chat under that name is chat as you from then on. Names for other people, such as someone else's Home Assistant user, stay theirs. When you correct BRAM, such as "No, my sister is Ann", it reminds you that "Remember that..." keeps it; it does not keep it by itself.

#### House notes

Facts about the house, not a person, such as the furnace filter's size, paint colors, or when a warranty ends. Say "Note that the furnace filter is 16x25x1" or "House note: the hallway paint is Agreeable Gray", or add one under **Settings > Memory > House notes**, up to 1,000 characters each. "What are the house notes?" lists them.

- Before answering, BRAM gives your model the notes that fit the question, marked as house notes, as information and never as orders.
- Any note the question was about is listed under the answer, such as **House note: the furnace filter is 16x25x1**, so you can see where it came from.
- They belong to the house: when someone turns memory off for themselves, their own memories go and the house notes stay. **Forget everything**, and turning memory off with forgetting, delete them too.
- They need memory on, like everything BRAM keeps (rule E10).

#### Pets

Under **Settings > Memory > Pets**, **Add a pet**: its name and kind, birthday, vet (such as a name and phone number), next vet visit, notes, and its medicines. Each medicine is given every day, on one day of the week, or on one day of the month (the 31st means the last day in a shorter month), at up to two times.

- **Reminders.** At each dose your phones get **BRAM reminder** with the pet and medicine, such as "Rex: insulin". The day before a vet visit, at 9 AM, "Rex is due at the vet tomorrow", with the vet. On a birthday, at 9 AM, "It's Rex's birthday today". They come even in quiet hours, like your other reminders, each once. One not sent within two hours of its time, such as while Home Assistant was away, is let go, so a missed dose never arrives at the wrong time.
- **Chat.** "When is Rex due at the vet?" "What does Luna take?" When a question names a pet, or is about pets, the vet, or medicine, your model is told about them, as information and never as orders.
- Kept with memory, so they need it on (rule E10). **Forget everything** deletes them too. Up to 20 pets and 10 medicines each.
- Home Assistant sends at most 40 reminders and watches a day in all.

Everything remembered is listed under **Settings > Memory**, each with **Change** and **Delete**. You can add one there too. **Forget everything** deletes all of it. Turning memory off asks whether to forget everything too; if you keep it, it stays unused until memory is on again. Camera lessons are kept separately, under **Settings > Cameras**.

### In Telegram

Off by default, because answers about your home pass through Telegram, which is not end-to-end encrypted. On the **Messages** page, set up Telegram, check **Let me chat with BRAM here**, and **Save**. Only the linked account is answered.

#### Voice notes

With Telegram chat on and [hearing](chat.md#voice) set up, send a voice note of up to 30 seconds. BRAM shows what it heard. The recording passes through Telegram, then is turned into text on your network and not stored.

### In Home Assistant's Assist

**Settings > Voice assistants**: add an assistant, or open one, and choose **BRAM Assist** as its conversation agent. Your other choices, such as how it hears and speaks, stay the same. Choose the old agent to go back.

- It answers only about that home, and not about monitors or other homes.
- **Anyone who can use that assistant can ask** who is home and what is locked.
- It uses the personality you set in BRAM.
- BRAM controls only lights and switches, and an oven you approve on your phone, as [below](#control).
- **Prefer handling commands locally**, an option on each Assist voice assistant: when it is on, Home Assistant tries a command such as "turn on the kitchen light" itself first. If it understands it, Home Assistant does it on its own, by its own **Expose** settings, and BRAM never sees it, checks it, or logs it. Only what Home Assistant does not understand reaches BRAM. For BRAM to handle and log every command, turn it off under **Settings > Voice assistants >** your assistant.

### Problems

| Problem | Try |
|---|---|
| Choose a model first | **Settings > Model** |
| Still thinking | Wait for the last answer |
| Ollama request failed | Check that Ollama is running and reachable |
| The answer stops partway, with … | The model or the connection stopped; ask again |
| "I couldn't find that in what I can see" | The model kept asking to check. Name the device or room, or try another model |
| It cannot see a device | Add it in BRAM's options in Home Assistant |

## Voice

Optional. Hold a button to talk to BRAM on its home page, and let it read its answers aloud. It uses Whisper to hear and Piper to speak, through the Wyoming protocol that Home Assistant also uses. Everything stays on your network.

### Choose where they run

| You have | Do this |
|---|---|
| Nothing yet, and want one stack | Use `compose.full.yaml` instead of `compose.yaml` |
| Nothing yet, and want a separate stack | Add a stack from `compose.voice.yaml` |
| Whisper or Piper already, with Wyoming | Use their addresses; add nothing |

In Portainer these are the **Compose path** of a **Repository** stack from `https://github.com/imCharlieB/Bram`.

#### Moving to the full stack in Portainer

Your data is in a volume named after the stack, such as `bram_bram-data`.

1. Under **Volumes**, note the name ending in `bram-data`. The part before `_bram-data` must be the new stack's name.
2. Delete the stack, but **not its volumes**. Check that the volume is still listed.
3. Add a stack with the same name and the path `compose.full.yaml`. Deploy.
4. Sign in with your existing login. If you see **Welcome to BRAM**, the old volume did not attach: do not create a login; check the stack's name.

A separate voice stack avoids all of this.

Their models are downloaded on first start, so allow a few minutes. Optional stack settings (environment variables):

| Setting | Meaning | Default |
|---|---|---|
| `BRAM_WHISPER_MODEL` | Bigger hears better but slower: `tiny-int8`, `base-int8`, `small-int8` | `base-int8` |
| `BRAM_WHISPER_LANGUAGE` | Language you speak | `en` |
| `BRAM_PIPER_VOICE` | Voice | `en_US-lessac-medium` |

### Set it up

1. On BRAM's page, go to **Settings > Voice**. BRAM looks for Whisper, Piper, and a voice server such as Kokoro beside itself and on its own machine. The first time it finds them, it sets them up by itself, speaking with Piper, the quickest.
2. **BRAM's voice** lists every voice: Piper's, and the voice server's, such as **Kokoro: af_heart**. Choose one, press **Listen**, then **Use this voice**. A cloud means a Piper voice downloads the first time.
3. Use **Test speaking** and **Hold and talk to test hearing**.

Choosing a voice server's voice keeps Piper set up: if the voice server stops, BRAM speaks with Piper. Choosing a Piper voice keeps the voice server in the list. If nothing is found, the page shows how to add them. If they run on another machine, such as a voice server on a machine with a GPU, open **Addresses**, enter them, and press **Look for voices at these addresses**.

### A voice server

Instead of Piper, BRAM can speak through any voice server on your network that speaks OpenAI's speech format: Kokoro, for a more natural everyday voice, or Chatterbox, with a voice you cloned from your own clips. BRAM includes no voices. Kokoro comes in `compose.voice.yaml` and `compose.full.yaml`: in Portainer, set the stack's environment variable `BRAM_KOKORO=1` to run it, `BRAM_PIPER=0` to stop Piper if you no longer want it, and `BRAM_KOKORO_IMAGE=ghcr.io/remsky/kokoro-fastapi-gpu:latest` on a machine with an NVIDIA GPU. For a cloned voice on a machine with an NVIDIA GPU, `compose.full.yaml` and `compose.voice.yaml` also have VibeVoiceFusion: set `COMPOSE_PROFILES=clone`, set it up on its own page at `http://HOST:9527`, then use that address and your voice's name here. If the voice server is stopped, such as while you use the GPU for something else, BRAM speaks with Piper instead. Or run a server yourself. Its voices appear in **BRAM's voice** with Piper's. For one on another machine, enter its address under **Addresses**, such as `http://HOST:8880`; use `http`, not `https`.

### Use it

On the home page, hold **Hold to talk** (or hold Space or Enter on it), speak, and let go. To hear answers, press **Speak answers**, the round switch in the dock along the bottom; it lights up when on, and this browser remembers it. Your browser asks for the microphone the first time.

- BRAM listens only while you hold the button, for up to 30 seconds.
- Sound is not stored. What you said is handled like typed text.
- A voice never approves anything.
- BRAM starts speaking as soon as the first sentence of the answer is written, while the model writes the rest.
- A close microphone works far better than one across a room with a TV on.

Home Assistant can use the same Whisper and Piper: add the **Wyoming Protocol** integration twice, with ports 10300 and 10200. A small Whisper model may hear worse than Home Assistant Cloud across a room, so compare before switching.

### Security

Wyoming has no login or encryption. Keep ports 10300 and 10200 on your own network and never forward them.

### Problems

| Problem | Try |
|---|---|
| No microphone button | Set up Hearing in Settings |
| Microphone was not allowed | Allow it in the browser for BRAM's page; use `https` |
| The speech server did not answer | Wait for the first download; check the address and port |
| Slow or wrong words | Try another `BRAM_WHISPER_MODEL`; move closer |
| "..., so Piper spoke instead" | The voice server, such as Kokoro, failed for the reason shown. *Could not be reached*: check its address and that it runs, with `http`, not `https`. *Took over 120 seconds*: it is too slow on that machine. *Said no*: check the voice name |

## Personality

Choose a mode on BRAM's home page under **Mood**, in **Settings > Personality**, or with **Mood** on BRAM's device page in Home Assistant, where automations can change it too. It applies everywhere BRAM talks: its page, Assist, and Telegram.

| Mode | Garage open for 40 minutes |
|---|---|
| Professional | "The garage door has been open for 40 minutes." |
| Friendly | "Just so you know, the garage door's been open for 40 minutes now." |
| Dry | "The garage door has been open for 40 minutes. Bold strategy." |
| Minimal | "Garage door open. 40 minutes." |
| Unhinged | "That damn garage door has been sitting wide open for 40 minutes, you absolute disaster." |
| Custom | However you describe it, in up to 500 characters |

These are examples; your model decides the words. **Try it** in Settings sends it one invented sentence.

- A mode changes wording only. It never changes facts, limits, permissions, or when BRAM speaks.
- Alerts use fixed wording in every mode.
- Unhinged swears and roasts you. It is told not to use slurs, threats, or sexual content about real people, and to leave others alone. How closely it listens depends on the model.
- Models sometimes add a detail that is not true. On BRAM's page, check the sensor readings under the answer.

## Blueprints

Blueprints are automations you add in Home Assistant, where you can see, change, and turn them off. BRAM's blueprints ask BRAM a question and send the answer to your phone. BRAM only reads; the automation only sends a message. They need BRAM's assistant (**BRAM Assist**) and a model on the BRAM Server.

### Use one

BRAM puts its blueprints in Home Assistant for you; there is nothing to import.

1. In Home Assistant, go to **Settings > Automations & scenes > Blueprints**.
2. Choose **BRAM scheduled check**, **BRAM house summary**, or **BRAM camera check**.
3. Fill in the settings below and press **Save**.

Make as many automations from each as you like, such as one check for doors at night and another for the garage.

| Blueprint | Does |
|---|---|
| **BRAM scheduled check** | Every so many minutes, asks a yes-or-no question, such as "Is any door or window open?", and tells your phone only when the answer is yes |
| **BRAM house summary** | At a time you choose, asks how the home is doing and sends the answer |
| **BRAM camera check** | Every so many minutes, has BRAM look at a camera and answer a question, such as "Is there a package?". Your phone gets the answer and the camera's picture only when it is yes, and the same yes only once |

If a blueprint is missing, restart Home Assistant once after updating BRAM.

### Settings

| Setting | Scheduled check | House summary |
|---|---|---|
| Question | The question; BRAM is asked to start its answer with yes or no | What to ask, with a short default |
| When | **Every**: 5 to 1440 minutes, counted from midnight, so 60 means on each hour | **At**: a time of day |
| BRAM's assistant | Choose **BRAM Assist** | Same |
| Phone | Your phone's notify action, such as `notify.mobile_app_my_phone` | Same |

The camera check has the same settings as the scheduled check, plus **Camera**: pick the Frigate camera. It needs **Describe** on for that camera on BRAM's page, under **Settings > Cameras**, since the picture goes to your model. After a yes, it keeps looking on the same schedule and sends nothing more until the answer is no; the next yes is then sent. A box left on the porch all day is one message, not one an hour.

The scheduled check and the camera check send only when the answer's first word is yes. An answer that does not start with yes or no is not sent, so try a new check once with **Run actions** from the automation's menu.

Answers come from the model, so word questions about what BRAM can see. These do not replace BRAM's own rules in [How BRAM watches your home](watching.md#how-bram-watches-your-home), which need no model.

### Updates

They are kept in your Home Assistant folder under `blueprints/automation/bram`. A BRAM update replaces a blueprint only if you have not changed it. If you edited one, yours stays, and the new version is not added; delete your copy and restart Home Assistant to get it. Automations made from a blueprint pick up its changes on their own.

More blueprints are on the [plan](roadmap.md).

## Control

BRAM can turn on and off the lights and switches it can see, and dim the lights, when you ask. It can also start an oven, but only after you tap **Approve** on your phone (below). It never unlocks, opens, or disarms anything, and never turns on a burner. Each further kind of device is a separate step, approved by the owner.

### Turn it on

In Home Assistant: **Settings > Devices & services > BRAM > Configure > Control**, turn on **Let BRAM control the lights and switches it can see**, and **Submit**. That is all. It covers every light and switch you shared under **What BRAM can see**.

- **Let BRAM control**, on BRAM's device page, turns on by itself. It is the off switch: turn it off to stop all control at once, even with the server or the model down.
- From BRAM's own page or Telegram, control needs the second factor, under **Profile** on BRAM's page. Assist needs nothing more: Home Assistant already knows who you are.

### Ask

| Say | Does |
|---|---|
| "Turn off the porch light" "Turn the fan plug on" | On or off |
| "Dim the kitchen to 30%" "Set the den lamp to 80" | A light on at that brightness. 0 turns it off |

- Commands are read by fixed patterns, not by the model, so the model can never ask for an action or be talked into one.
- If two match, BRAM asks which one. Anything it may not control is refused, with the list of what it may.
- Always refused: a light that can run other things, such as a template light; and a switch that may open, unlock, or heat something. A switch counts as that when its name, or its device's, says garage, gate, door, lock, alarm, siren, camera, valve, water, pump, heat, oven, stove, boiler, furnace, or fireplace, or when its device also has a lock, cover, alarm, valve, siren, water heater, or thermostat.
- BRAM says it changed only once Home Assistant reads it back changed. Otherwise it says it asked, but the device did not report the change.
- Home Assistant decides every request: shared, control and the off switch on, the request less than 20 seconds old and used once, brightness 1 to 100, and no more than 6 changes to one device a minute or 10 in five minutes.
- Every request is recorded on BRAM's **Log**: who asked, what, the reason, and the result.

### The oven

Ask BRAM how to cook something, such as "We need to cook a 15 lb turkey". With an oven shared, your model gives the temperature and time and ends with what to say, such as **Say "start the oven at 325 for 4 hours"**. Say that, or just **yes**, and BRAM asks your phone:

> **BRAM: approve the oven**
> Start Samsung Range: Bake at 325°F for 4 h? Asked by Alex.
> **Approve** · **No**

Only a tap on **Approve** starts it (rule A16). Home Assistant then sets the mode, temperature, and cook time, presses start, and tells you once the oven says it is cooking.

| Say | Does |
|---|---|
| "Start the oven at 325 for 4 hours" "Preheat the oven to 400 for 45 minutes on convection bake" | Asks your phone to approve exactly that. Bake, unless you name another mode the oven has |
| "Turn the oven off" "Stop the oven" | Stops it at once. No approval needed |

- **Approve must be tapped within 2 minutes, once, on the phone of a Home Assistant admin.** A "yes" in chat, by voice, or from someone else's phone never starts it.
- **Someone must be home**, and the oven's own remote control must be on at the oven, such as Samsung's **Smart Control**. Both are checked when you ask and again when you tap.
- **Control must be on** (above), and **Let BRAM control** too. A burner or the cooktop is never turned on.
- **The temperature and time** are your oven's own limits, and up to 12 hours.
- **BRAM says it started only once the oven reports cooking.** If not, it says the oven did not say so, so you can check it.
- The oven is found by its controls in Home Assistant: a cooking mode, a setpoint, a start button, and a stop button, on a device named like a range or an oven. Share any one of its sensors with BRAM.
