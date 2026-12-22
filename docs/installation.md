# Installing

Getting BRAM running: the server, the Home Assistant integration, and connecting them.

On this page: [Installing](#installing-1) · [BRAM Server](#bram-server)

## Installing

BRAM is in early development. It watches and sends alerts, controls only lights and switches you share, and starts an oven only after you tap Approve on your phone; it does not replace certified alarms.

### What you need

| Item | Notes |
|---|---|
| Home Assistant 2026.8 or later | 2026.11 and later install BRAM from the built-in Marketplace; older versions need HACS |
| A 64-bit Intel/AMD machine with Docker | Best separate from Home Assistant, so each can report the other failing |
| The Home Assistant app on your phone | For home alerts |
| A chat model | Optional. Your own in Ollama, or a cloud one. Chat, camera and printer pictures, thinking on its own, and [blueprints](chat.md#blueprints) need it; alerts never do. See [Testing your model](how-it-works.md#testing-your-model) |

No database is needed. A version that runs as a Home Assistant app (add-on) is not built yet.

### 1. Start the server

**Portainer:** Stacks > Add stack > Repository.

| Field | Value |
|---|---|
| Repository URL | `https://github.com/imCharlieB/Bram` |
| Reference | `refs/heads/main` |
| Compose path | `compose.yaml` |

**Docker Compose:**

    git clone https://github.com/imCharlieB/Bram.git
    cd Bram
    docker compose up -d

This starts BRAM on port 8765 and ntfy on port 2586. If you do not want ntfy, remove that service. To add hearing and speaking, see [Voice](chat.md#voice). Never forward either port on your router.

### 2. Create your login

Open `https://SERVER:8765`, with **https**. Your browser warns because the server makes its own certificate; continue only on your own network. Choose a username and a password of at least 12 characters.

Do this right away. Setup closes 15 minutes after the server starts, and until then whoever opens the page first can create the login. If it has closed, restart the container.

### 3. Add the integration

1. Home Assistant 2026.11 or later: **Settings > Marketplace > Add from link**, enter `https://github.com/imCharlieB/Bram`, **Add**, then open **BRAM** and **Install**. Older versions: HACS > three dots > **Custom repositories**, add it as an **Integration**, and download BRAM.
2. Restart Home Assistant.

### 4. Connect them

1. On BRAM's page: **Settings > Connect a Home Assistant > Get code**.
2. In Home Assistant: **Settings > Devices & services > Add integration > BRAM**. Enter the server's address, port 8765, and the code. It works once, for 10 minutes.
3. Open BRAM's options (**Configure > Quick setup**): pick your phone, put anything you do not want to share under **Leave these out**, and **Submit**. For more choices, see [Devices](settings.md#devices) and [Every setting](settings.md#every-setting). Nothing is shared until you do.
4. Open BRAM's device page. **BRAM Server** should say **Connected**. Turn on a light you chose and watch its line change.

### 5. Choose a model (optional)

**Settings > Model**: under **Where your model runs**, keep **On your own network** and enter your Ollama address, such as `http://HOST:11434`, press **Find models**, then **Save model**. Without your own model, choose a cloud provider instead (OpenAI, Anthropic, Google Gemini, xAI Grok, or another OpenAI-compatible service), enter its API key, press **Find models**, pick one, and **Save cloud model**. Then pick a personality and press **Try it**.

With a cloud model, your questions and what BRAM shares about your home to answer them go to that company. Camera pictures go only if you turn on **Let the cloud model see camera pictures**. Safety alerts never use a model.

### 6. Set up alerts and watching

Quick setup turns on a few lock and door rules. To choose devices, turn on more watches, and keep history, follow [Using BRAM day to day](guide.md#using-bram-day-to-day). For every message and button, see [Alerts and messages](watching.md#alerts-and-messages).

### 7. Connect your router (optional)

To see every device on every network and VLAN in the security check: on BRAM's page, **Settings > Router**. OPNsense for now. Step by step: [Connect your router](watching.md#connect-your-router).

### 8. Connect cameras (optional)

With [Frigate](https://frigate.video), on BRAM's page: **Settings > Cameras**, enter Frigate's address, **Connect**, and turn on the cameras to watch. Then turn on camera messages in Home Assistant. Step by step: [Cameras in the guide](guide.md#cameras).

### 9. A wall screen (optional)

BRAM's page can run full screen on a touch screen, with a button to your Home Assistant dashboard and back. The screen only shows the page; BRAM keeps running on your server. A Raspberry Pi 5 runs the Command look, brain and all; on an older Pi, use the Classic look (**Profile > Look**). A 1080p screen is easier on it than 4K.

**Switching to Home Assistant.** On BRAM's page: **Settings > Homes > Your Home Assistant dashboard**, enter the dashboard's address, and **Save**. A **Home Assistant** button appears on BRAM's menu and opens it in the same window. To come back, add a button to the dashboard: edit the dashboard, **Add card > Button**, set **Tap behavior** to **URL**, and enter BRAM's address. Home Assistant opens BRAM in a new tab; BRAM's **Home Assistant** button then closes that tab, so tabs do not pile up.

**A Raspberry Pi as the screen.** With Raspberry Pi OS with desktop:

1. Keep the screen on: run `sudo raspi-config`, then **Display Options > Screen Blanking > No**.
2. Open Chromium. Sign in to BRAM's page, then to Home Assistant with **Keep me logged in** on. Use the address with a trusted certificate (see [Avoiding the browser warning](#avoiding-the-browser-warning-optional)); full screen has no way past the warning. Close Chromium.
3. Run `which chromium chromium-browser` to see which name your system uses. Open `~/.config/labwc/autostart` (create it if it is missing) and add a line, with that name and BRAM's address:

        chromium https://BRAM-ADDRESS/ --kiosk --noerrdialogs --disable-infobars --no-first-run --disable-pinch --overscroll-history-navigation=0 &

4. Restart the Pi. BRAM's page opens full screen, with no browser bars, and pinching and swiping do not zoom or go back. With a keyboard, Alt+F4 closes it.

### Updating

| Part | How |
|---|---|
| Server | Download the new `ghcr.io/imcharlieb/bram-server` image and recreate the container, however you run Docker. Docker Compose: `docker compose pull`, then `docker compose up -d`. Portainer: recreate the container with **Re-pull image** on. Unraid, Synology, and others: their own update or re-pull button. Without re-pulling, Portainer keeps the old image. Each update leaves the old image on disk; remove old images now and then with `docker image prune`, which deletes no data |
| Integration | **Settings > Updates** (HACS on versions before 2026.11): update BRAM, then restart Home Assistant |

Keep both on the same version; BRAM warns on its page and in Home Assistant's Repairs when they differ. The server's is at the bottom of BRAM's home page; the integration's is on its device page. Your login, pairing, and settings are kept in the `bram-data` volume; do not delete it. See [Changes](../CHANGELOG.md).

### Avoiding the browser warning (optional)

If you run a reverse proxy with a trusted certificate, point it at `https://SERVER:8765`, ignore the upstream certificate, and pass the original host name. Keep it reachable only from your own network or VPN. Home Assistant should keep connecting directly to port 8765. Create your login before adding the proxy. Behind a proxy, wrong passwords from anyone count together toward the lockout.

### Problems

| Problem | Try |
|---|---|
| Page does not load | Use `https`; check the server's firewall for port 8765 |
| The wall screen shows a sign-in page | Close it with Alt+F4, open Chromium normally, and sign in again |
| Setup has timed out | Restart the container and reload |
| Someone else created the login, or you forgot it | In the container console run `bram-server --data /data reset-login`, then restart it |
| Too many attempts | Wait 15 minutes |
| Home Assistant cannot connect | Check the address and that Home Assistant can reach port 8765; get a new code |
| Home shows Not connected | Wait up to 5 minutes; then search Home Assistant's log for `bram` |
| Lights or motion sensors are missing from the list | Update the integration and restart Home Assistant |
| A line on the device page says Unknown | That device is not reporting to Home Assistant |
| Every line is Unavailable | The server is not connected |
| Find models fails | The server must be able to reach Ollama on port 11434 |
| Portainer fails to build | Update your copy; the image is now downloaded, not built |
| Logo is missing in Home Assistant | Refresh with Ctrl+F5 |
| Marketplace or HACS shows no icon | Not something BRAM can fix; the icon shows in Home Assistant |
| Configure pages are blank after an update | Refresh the browser with Ctrl+F5 |
| No test message | Choose a phone in **Configure > People and times**; allow notifications for the Home Assistant app |
| An AC has no run times | It must report what it is doing, such as *cooling*, not only its mode |
| Anything else | [Open an issue](https://github.com/imCharlieB/Bram/issues) with both version numbers. Remove addresses, tokens, and names first |

## BRAM Server

The server watches and, if you turn it on, sends messages. It can only ask Home Assistant to change the lights and switches you shared, or to start an oven you approve on your phone, and Home Assistant decides. It does not replace certified alarms.

Everyday setup happens on the config page. These commands are for running the server and for rescue.

    bram-server [--data DIR] COMMAND

| Command | Does |
|---|---|
| `run` | Start the server |
| `pair --name NAME` | Print a one-time code for a Home Assistant, valid 10 minutes |
| `reset-login` | Remove a forgotten config page login and its second factor. Restart the server, then set it up again |
| `houses` | List paired houses |
| `unpair HOUSE_ID` | Remove a house |
| `log [HOUSE_ID]` | Print the audit log, including what BRAM noticed and sent. The ID is optional with one house |

| Option | Meaning | Default |
|---|---|---|
| `--data` | Where the key, certificate, and database live; give it before the command | `data` |
| `--host` | Address to listen on (`run`) | all |
| `--port` | Port to listen on (`run`) | 8765 |
| `--json` | Print full records (`log`) | off |
| `--name` | Your name for the house (`pair`) | required |

The image is built by GitHub for 64-bit Intel/AMD machines; `edge` is the latest. To build it yourself, use `docker compose -f compose.yaml -f compose.build.yaml up -d --build`.

To set it up, see [Installing](installation.md#installing-1) and [Alerts and messages](watching.md#alerts-and-messages).

### Config page

| Page | For |
|---|---|
| Home | [What BRAM is doing](guide.md#brams-home-page): watching, decisions, what needs you, and [chat](chat.md#chat) |
| Messages | Telegram, ntfy, [reminders and watches](chat.md#reminders-and-watches), and monitors |
| Settings | Homes, model, personality, [voice](chat.md#voice), memory, cameras, [floor plan](guide.md#your-floor-plan), router, and the [diagnostics key](guide.md#letting-someone-look-the-diagnostics-key) |
| Findings | [What BRAM found](guide.md#findings) and its story |
| History | [What devices did](guide.md#history-and-trends), heating and cooling, and space used |
| Log | Everything BRAM recorded, with filters |
| Profile | Username, password, second factor, and signed-in devices |

The page cannot approve actions or widen what BRAM may do. Its chat can ask for lights and switches, with the second factor on. Its setup guide can change BRAM's settings in Home Assistant only after you enter your password, and Home Assistant logs each change. **Try it** sends your model one invented sentence and nothing about your home.

- Under **On your own network**, only addresses on your network are accepted, and models that Ollama runs in the cloud are refused. A cloud provider is used only when you choose one.
- If the model is already loaded, BRAM keeps its context size and unload time so other users are not affected.
- Pairing, removing a home, changing the model, setting up Telegram or ntfy, making a diagnostics key, and changing the username or password ask for the password again.
- Sessions end after 30 minutes idle or 12 hours.
- Five wrong passwords from one address, or 20 in all, lock sign-in for 15 minutes. Resetting the login signs everyone out.
- **Second factor:** **Profile > Second factor > Set up**. Scan the code with any authenticator app, enter what it shows, and save the eight recovery codes. Signing in then needs your password and a code. It also signs out every other device. Your phone and the server must have the right time.
- Lost your phone: sign in with a recovery code, turn the second factor off, and set it up again. Lost those too: use `reset-login`.
- Alerts use fixed wording, so personality affects only chat and **Try it**.

### Security

- Traffic is encrypted. The integration accepts only the server that made the code.
- Codes and tokens are stored on the server as hashes. Home Assistant stores its token in its own configuration.
- Keep the data folder private: it contains the server's key. Deleting it means pairing again.
- Do not expose the port to the internet.
