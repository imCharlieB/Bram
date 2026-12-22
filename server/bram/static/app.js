"use strict";
const $ = (id) => document.getElementById(id);
const PAGES = ["overview", "messages", "settings", "findings", "history", "log", "profile"];
// Places inside a page.
const PLACES = { floorplan: "settings", homes: "settings", model: "settings", personality: "settings", voice: "settings", cameras: "settings", router: "settings", diagnostics: "settings", memory: "settings", monitors: "messages", reminders: "messages" };
const STORY = {
  connected: "Home Assistant connected", disconnected: "Home Assistant disconnected", paired: "A home was paired",
  unpaired: "A home was removed", "signed in": "You signed in", "login refused": "Someone entered a wrong login",
  "setup refused": "A setup attempt was refused", "settings saved": "Settings changed", "login created": "Your login was created",
  "code created": "A pairing code was made", "password changed": "Your password changed", "history saved": "History settings changed", "history cleaned": "History was cleaned up", "history deleted": "History was deleted", "database damaged": "The database failed its check", "second factor on": "Second factor turned on", "second factor off": "Second factor turned off", "username changed": "Your username changed",
  "signed out others": "Other devices were signed out", "monitor added": "A monitor was added", "frigate connected": "Frigate was connected", "frigate removed": "Frigate was disconnected", "camera on": "A camera was turned on", "router connected": "Your router was connected", "memory on": "Memory was turned on", "cloud model on": "A cloud model was chosen", "cloud model off": "The cloud model was turned off", "memory off": "Memory was turned off", "memory forgotten": "Everything remembered was forgotten", "router removed": "Your router was disconnected", "camera off": "A camera was turned off", "monitor removed": "A monitor was removed",
};
const ALARMING = new Set(["login refused", "setup refused", "disconnected", "alert", "send failed"]);
let paired = false, modelSaved = false, signedIn = false, oldest = null;

// --- helpers ---

async function api(path, body) {
  const options = body === undefined ? {} : {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  };
  let response, data;
  try {
    response = await fetch("/api/" + path, options);
    data = await response.json();
  } catch {
    throw new Error("The BRAM Server did not answer");
  }
  if (response.status === 401) show("login");
  if (!response.ok) throw new Error(data.error || "Something went wrong");
  return data;
}

function show(name) {
  signedIn = name === "app";
  if (!signedIn) $("chat-log").replaceChildren();
  if (!signedIn) document.body.classList.remove("on-deck");
  for (const id of ["setup", "closed", "login", "app"]) $(id).hidden = id !== name;
}

function say(id, text, kind = "") {
  $(id).textContent = text;
  $(id).className = "message " + kind;
}

function element(tag, text, kind) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (kind) node.className = kind;
  return node;
}

async function busy(button, messageId, work) {
  button.disabled = true;
  say(messageId, "Working...");
  try {
    say(messageId, (await work()) || "", "good");
  } catch (error) {
    say(messageId, error.message, "bad");
  } finally {
    button.disabled = false;
  }
}

function onSubmit(form, button, messageId, work) {
  $(form).addEventListener("submit", (event) => {
    event.preventDefault();
    busy($(button), messageId, work);
  });
}

function onClick(button, messageId, work) {
  $(button).addEventListener("click", () => busy($(button), messageId, work));
}

function askPassword(text) {
  const box = $("confirm"), form = $("confirm-form");
  $("confirm-text").textContent = text;
  $("confirm-password").value = "";
  box.showModal();
  return new Promise((resolve, reject) => {
    let password = null;
    form.onsubmit = (event) => {
      event.preventDefault();
      password = $("confirm-password").value;
      box.close();
    };
    $("confirm-cancel").onclick = () => box.close();
    box.onclose = () => {
      $("confirm-password").value = "";
      if (password === null) reject(new Error("Cancelled"));
      else resolve(password);
    };
  });
}

// --- loading ---

function loadSteps() {
  const steps = [["Create your login", true, "#profile"], ["Connect Home Assistant", paired, "#homes"],
    ["Choose a model", modelSaved, "#model"]];
  $("start").hidden = steps.every(([, done]) => done);
  $("steps").replaceChildren(...steps.map(([text, done, link]) => {
    const row = element("li"), go = element("a", "Set up");
    go.href = link;
    row.append(element("span", text), done ? element("span", "Done", "good") : go);
    return row;
  }));
}

// Fixes (0.12.1) may differ between the two sides; features (0.12) should not.
const release = (text) => text.split(".").slice(0, 2).join(".");

async function loadStatus() {
  const { houses, version } = await api("status");
  $("version").textContent = `BRAM Server ${version}`;
  $("nav-version").textContent = `v${version}`;
  // What is running, on Home: the server, and BRAM in each connected Home Assistant.
  const there = houses.filter((house) => house.connected && house.version);
  const apart = there.some((house) => release(house.version) !== release(version));  // fixes may differ
  $("hud-version").textContent = [`Server ${version}`, ...there.map((house) => `${houses.length > 1 ? house.name : "HA"} ${house.version}`)].join(" · ");
  $("hud-version").classList.toggle("apart", apart);
  $("hud-version").title = apart ? "The two halves of BRAM are on different versions. Update both." : "What is running";
  paired = houses.length > 0;
  loadSteps();
  for (const house of houses) {
    const was = world.houses.find((h) => h.id === house.id);
    if (!house.connected && (!was || was.connected)) {
      seen.downSince = { ...(seen.downSince || {}), [house.id]: Date.now() };
      popUp(`house:${house.id}`, "bad", "Connection", `${houses.length > 1 ? house.name : "Home Assistant"} isn't connected`,
        "BRAM can't see your home or send its messages until it's back. Usually Home Assistant is restarting.");
    } else if (house.connected && was && !was.connected) {
      closePop(`house:${house.id}`);
      popUp(`house-back:${house.id}:${Date.now()}`, "good", "Connection", `${houses.length > 1 ? house.name : "Home Assistant"} is back`);
    }
  }
  world.houses = houses;
  const odd = houses.find((house) => house.connected && release(house.version) !== release(version));
  $("outdated").hidden = !odd;
  if (odd) {
    const old = !odd.version || odd.version.localeCompare(version, undefined, { numeric: true }) < 0;
    $("outdated-text").textContent = `The BRAM Server is ${version}, but BRAM in Home Assistant (${odd.name}) is ${odd.version || "older"}. `
      + (old ? "In HACS, update BRAM, then restart Home Assistant." : "In Portainer, recreate the bram container with Re-pull image turned on.");
  }
  dots("home-houses", houses.map((house) => [house.name, house.connected, house.connected ? "Connected" : "Not connected"]));
  $("houses").replaceChildren(...(houses.length ? houses.map((house) => {
    const row = element("li"), side = element("span"), remove = element("button", "Remove", "quiet small");
    remove.addEventListener("click", () => busy(remove, "pair-message", async () => {
      const confirm = await askPassword(`Remove ${house.name}? It will need a new code to return.`);
      await api("unpair", { house_id: house.id, confirm });
      await loadStatus();
      return "Removed";
    }));
    side.append(element("span", house.connected ? "Connected" : "Not connected", house.connected ? "good" : "bad"), remove);
    row.append(element("span", house.name), side);
    return row;
  }) : [element("li", "None yet")]));
}

function logText(entry) {
  return `${entry.trigger}: ${entry.reason}`;
}

function ago(at) {
  const minutes = Math.round((Date.now() / 1000 - at) / 60);
  if (minutes < 1) return "just now";
  if (minutes < 60) return `${minutes} min ago`;
  if (minutes < 1440) return `${Math.round(minutes / 60)} hr ago`;
  return new Date(at * 1000).toLocaleDateString();
}

async function loadLatest() {
  const { entries } = await api("log?limit=6");
  $("latest").replaceChildren(...(entries.length ? entries.map((entry) => {
    const row = element("li", undefined, ALARMING.has(entry.decision) ? "alarming" : "");
    row.append(element("span", STORY[entry.decision] || entry.reason), element("span", ago(entry.at), "note"));
    return row;
  }) : [element("li", "Quiet so far")]));
}

async function loadLog(more = false) {
  const query = new URLSearchParams({ limit: 50, kind: $("log-kind").value });
  if (more && oldest !== null) query.set("before", oldest);
  const { entries } = await api("log?" + query);
  const rows = entries.map((entry) => {
    const row = element("tr");
    row.append(element("td", new Date(entry.at * 1000).toLocaleString()), element("td", entry.house),
      element("td", entry.decision.replaceAll("_", " ")), element("td", logText(entry)));
    return row;
  });
  if (more) $("log").append(...rows);
  else $("log").replaceChildren(...rows);
  if (entries.length) oldest = entries.at(-1).id;
  $("older").hidden = entries.length < 50;
  return $("log").children.length ? "" : "Nothing here yet";
}

function fillModels(names, chosen) {
  const list = [...names];
  if (chosen && !list.includes(chosen)) list.unshift(chosen);
  $("model").replaceChildren(...list.map((name) => {
    const option = element("option", name);
    option.value = name;
    option.selected = name === chosen;
    return option;
  }));
}

function personality() {
  const chosen = document.querySelector("#modes input:checked");
  return { personality: chosen ? chosen.value : "professional", custom_style: $("custom").value };
}

// The Home Assistant button on the menu, in both looks: shown once its address is saved.
function showDashboard(settings) {
  for (const id of ["nav-dashboard", "dock-dashboard"]) {
    const link = $(id);
    link.hidden = !settings.dashboard_url;
    if (settings.dashboard_url) link.href = settings.dashboard_url;
    else link.removeAttribute("href");
  }
}

// A Home Assistant button card opens BRAM in a new tab. Going back closes that tab, so the
// dashboard that opened it shows again and tabs do not pile up on a wall screen.
for (const id of ["nav-dashboard", "dock-dashboard"]) {
  $(id).addEventListener("click", (event) => {
    if (!window.opener || window.opener.closed) return;
    event.preventDefault();
    window.close();
    setTimeout(() => { if (!window.closed) location.href = $(id).href; }, 300);
  });
}

async function loadSettings() {
  const { settings, modes, custom_limit } = await api("settings");
  showDashboard(settings);
  if (document.activeElement !== $("dashboard-url")) $("dashboard-url").value = settings.dashboard_url || "";
  modelSaved = Boolean(settings.model);
  // BRAM's address for links: what was saved, or the address this page is open at now.
  if (document.activeElement !== $("page-url")) $("page-url").value = settings.page_url || (location.protocol === "https:" ? location.origin + "/" : "");
  $("address-message").textContent = settings.page_url ? "" : "Not saved yet: press Save to use this address.";
  loadSteps();
  $("tile-model").textContent = settings.model || "Not chosen";
  $("tile-personality").textContent = modes.find((mode) => mode.id === settings.personality)?.name || "";
  $("moods").replaceChildren(...modes.filter((mode) => mode.id !== "custom").map((mode) => {
    const chip = element("button", mode.name, mode.id === settings.personality ? "chip on" : "chip");
    chip.addEventListener("click", () => busy(chip, "overview-message", async () => {
      await api("settings", { personality: mode.id });
      await loadSettings();
    }));
    return chip;
  }));
  $("think").checked = Boolean(settings.think);
  $("url").value = settings.model_url;
  $("context").value = settings.context;
  fillModels([], settings.model);
  $("custom").value = settings.custom_style;
  $("custom").maxLength = custom_limit;
  $("modes").replaceChildren(...modes.map((mode) => {
    const label = element("label"), input = element("input");
    input.type = "radio";
    input.name = "mode";
    input.value = mode.id;
    input.checked = mode.id === settings.personality;
    label.append(input, element("b", mode.name), element("span", mode.about));
    return label;
  }));
  $("custom-box").hidden = settings.personality !== "custom";
}

async function loadProfile() {
  const { user, sessions, factor } = await api("profile");
  showFactor(factor);
  for (const id of ["nav-user", "profile-user"]) $(id).textContent = user;
  for (const id of ["avatar", "avatar-big"]) $(id).textContent = ([...user][0] || "?").toUpperCase();
  $("sessions").textContent = sessions === 1 ? "this device only" : `${sessions} devices`;
}

// The owner's reminders and watches, set in chat; cancelled or removed here.
async function loadAsked() {
  const { reminders, watches } = await api("asked");
  const when = (at) => new Date(at * 1000).toLocaleString([], { weekday: "short", hour: "numeric", minute: "2-digit" });
  const list = (items, empty, make) => items.length ? items.map(make) : [element("li", empty, "note")];
  $("reminder-list").replaceChildren(...list(reminders, "None waiting. Say \"remind me in an hour to...\" in chat.", (item) => {
    const line = element("li"), cancel = element("button", "Cancel", "quiet small");
    cancel.addEventListener("click", () => busy(cancel, "asked-message", async () => {
      await api("reminder-cancel", { id: item.id });
      await loadAsked();
      return "Cancelled";
    }));
    const left = element("span", item.text);
    left.append(element("span", when(item.at), "note sub"));
    line.append(left, cancel);
    return line;
  }));
  $("watch-list").replaceChildren(...list(watches, "None yet. Say \"tell me if the garage is open after 10 PM\" in chat.", (item) => {
    const line = element("li"), remove = element("button", "Remove", "quiet small");
    remove.addEventListener("click", () => busy(remove, "asked-message", async () => {
      await api("watch-remove", { id: item.id });
      await loadAsked();
      return "Removed";
    }));
    const left = element("span", item.rule);
    left.append(element("span", `You said: "${item.words}"${item.told ? ` · last told ${when(item.told)}` : ""}`, "note sub"));
    line.append(left, remove);
    return line;
  }));
}

async function loadMonitors() {
  const { monitors } = await api("monitors");
  for (const item of monitors) {
    const before = world.monitors.find((m) => m.id === item.id);
    if (before && before.up !== false && item.up === false) {
      popUp(`monitor:${item.id}`, "bad", "Monitor down", `${item.name} is not answering.`, item.reason || "", { href: "#monitors", label: "Monitors" });
    } else if (before && before.up === false && item.up) {
      closePop(`monitor:${item.id}`);
      popUp(`monitor-back:${item.id}:${Date.now()}`, "good", "Monitor back", `${item.name} is answering again.`);
    }
  }
  world.monitors = monitors;
  $("monitors-pane").hidden = !monitors.length;
  const upCount = monitors.filter((item) => item.up).length;
  $("monitors-count").textContent = monitors.length ? `${upCount} of ${monitors.length} up` : "";
  $("hud-monitors").replaceChildren(...monitors.flatMap((item) => row(item.name,
    item.up === null ? "checking" : item.up ? "up" : "down", item.up === false ? "bad" : item.up === null ? "off" : "",
    item.up === false ? item.reason || "Not answering" : "")));
  dots("home-monitors", monitors.map((item) => [item.name, item.up, item.up === null ? "Checking" : item.up ? "Answering" : "Not answering"]));
  $("monitor-list").replaceChildren(...(monitors.length ? monitors.map((item) => {
    const row = element("li"), side = element("span"), remove = element("button", "Remove", "quiet small");
    remove.hidden = Boolean(item.automatic);  // watched because BRAM relies on it
    remove.addEventListener("click", () => busy(remove, "monitors-message", async () => {
      await api("monitor-remove", { id: item.id });
      await loadMonitors();
      return "Removed";
    }));
    const [text, kind] = item.up === null ? ["Checking", "note"] : item.up ? ["Answering", "good"] : ["Not answering", "bad"];
    side.append(element("span", text, kind), remove);
    const left = element("span", item.name), type = { ollama: "Ollama", frigate: "Frigate", device: "Device" }[item.kind];
    left.append(element("span", `${item.automatic ? "Watched automatically · " : ""}${type} at ${item.url}${item.reason ? `: ${item.reason}` : ""}`, "note sub"));
    row.append(left, side);
    return row;
  }) : [element("li", "None yet")]));
}

function cameraLine(camera) {
  if (camera.offline) return ["Frigate gets no picture", false];
  if (!camera.last) return ["No events yet", null];
  const when = new Date(camera.last.start * 1000).toLocaleString([], { weekday: "short", hour: "numeric", minute: "2-digit" });
  const what = camera.last.who || camera.last.label, where = camera.last.zones.length ? `, ${camera.last.zones.join(", ").replaceAll("_", " ")}` : "";
  return [`${what}${where}, ${when}`, true];
}

// What a camera is for, chosen on its own page. Each only narrows what Home Assistant has on.
const PURPOSES = [
  ["door", "Front door", "People any time, and packages. Animals are held."],
  ["drive", "Driveway", "People, and a car that pulls in and stays. Your own parked cars and cars driving past are held."],
  ["yard", "Yard or outside", "People. Cars and animals are held."],
  ["inside", "Inside", "Only a person while everyone is away. Pets and you at home are never news."],
  ["private", "Back yard", "No one should be here: anyone Frigate does not know, any time, at once. Family only while everyone is away or at night."],
  ["baby", "Baby room", "Anyone Frigate does not know, at once, and crying, if Frigate listens for it on this camera."],
  ["garage", "Garage, inside", "A person while everyone is away or at night. Parked cars are held."],
  ["pool", "Pool", "Anyone at all, any time, at once. Animals are held."],
  ["gate", "Side gate or entry", "People and packages, like a front door. Animals are held."],
  ["off", "Don't tell me", "Nothing from this camera. Frigate still records it."],
];
const PURPOSE_NAME = Object.fromEntries([...PURPOSES.map(([id, name]) => [id, name]), ["custom", "Set up before"]]);
const ALWAYS = {
  door: "Always told at once: a person while everyone is away, at night, or at an open door.",
  drive: "Always told at once: a person while everyone is away, at night, or at an open door.",
  yard: "Always told at once: a person while everyone is away, at night, or at an open door.",
  inside: "A person while everyone is away is told at once, even in quiet hours.",
  private: "Always told at once, even in quiet hours: a stranger any time, and anyone while everyone is away or at night.",
  baby: "Always told at once, even in quiet hours: a stranger, crying, and anyone while everyone is away.",
  garage: "Always told at once: a person while everyone is away, at night, or at an open door.",
  pool: "Always told at once, even in quiet hours: anyone at all.",
  gate: "Always told at once: a person while everyone is away, at night, or at an open door.",
};
let cameraDoors = [], cameraOpen = null;

function when(seconds) {
  const at = new Date(seconds * 1000), today = new Date().toDateString() === at.toDateString();
  return at.toLocaleString([], today ? { hour: "numeric", minute: "2-digit" } : { weekday: "short", hour: "numeric", minute: "2-digit" });
}

function cameraPicture(camera, event) {
  const img = element("img");
  img.loading = "lazy";
  img.alt = event ? `${cameraName(camera.name)}: ${event.who || event.label}` : `${cameraName(camera.name)} now`;
  img.src = event ? `/api/camera-event?camera=${encodeURIComponent(camera.name)}&e=${encodeURIComponent(event.id)}`
    : `/api/camera-live?camera=${encodeURIComponent(camera.name)}&t=${Date.now()}`;
  img.addEventListener("error", () => img.replaceWith(element("span", "No picture", "cam-nopic")));
  return img;
}

function showCameras(view) {
  world.cameraView = view;
  if (view.doors) cameraDoors = view.doors;
  $("frigate-url").value = view.url;
  $("frigate-user").value = view.user;
  $("frigate-password").value = "";
  $("frigate-password").placeholder = view.user ? "Saved; leave empty to keep it" : "";
  $("frigate-off").hidden = !view.url;
  $("frigate-state").textContent = !view.url ? "Frigate not connected" : view.connected ? "Frigate connected" : "Frigate not answering";
  $("frigate-state").className = !view.url ? "note" : view.connected ? "good" : "bad";
  if (!view.url || !view.connected) $("frigate-box").open = true;
  if (view.reason) say("frigate-message", view.reason, "bad");
  if (view.model_problem) say("camera-message", view.model_problem, "bad");
  $("camera-home-box").hidden = world.houses.length < 2;
  $("camera-home").replaceChildren(...[{ id: "", name: "Choose..." }, ...world.houses].map((house) => {
    const option = element("option", house.name);
    option.value = house.id;
    option.selected = house.id === (view.house || "");
    return option;
  }));
  $("camera-grid").replaceChildren(...view.cameras.map((camera) => cameraTile(camera)));
  $("quiet-card").hidden = !view.quiet.length;
  $("quiet-list").replaceChildren(...view.quiet.map((item, index) => {
    const row = element("li"), left = element("span", `${cameraName(item.camera)}: ${item.label}${item.zones.length ? ` in ${item.zones.join(", ")}` : " outside every zone"}`);
    if (item.note) left.append(element("span", item.note, "note sub"));
    const allow = element("button", "Tell me again", "quiet small");
    allow.addEventListener("click", () => busy(allow, "quiet-message", async () => {
      showCameras(await api("camera-allow", { index }));
      return "BRAM tells you about these again";
    }));
    row.append(left, allow);
    return row;
  }));
  // One camera's page stays as it is while you are typing on it.
  const detail = $("camera-detail"), typing = detail.contains(document.activeElement) && /INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName);
  const camera = view.cameras.find((c) => c.name === cameraOpen);
  if (!camera) closeCamera();
  else if (!typing && !detail.querySelector("form.cam-teach")) cameraPage(camera);
  const on = view.cameras.filter((c) => c.on);
  showLooking(view, on);
  $("home-cameras-card").hidden = !on.length;
  dots("home-cameras", on.map((c) => {
    const [text, good] = cameraLine(c);
    return [cameraName(c.name), good, text];
  }));
}

function cameraTile(camera) {
  const tile = element("button", undefined, "cam-tile" + (camera.on ? "" : " off"));
  tile.type = "button";
  const shot = element("div", undefined, "cam-shot");
  if (camera.on && !camera.offline) shot.append(cameraPicture(camera));
  else shot.append(element("span", camera.on ? "No picture from Frigate" : "Not watched", "cam-nopic"));
  if (camera.today?.sent) shot.append(element("span", `${camera.today.sent} sent today`, "cam-badge"));
  const info = element("div", undefined, "cam-info");
  info.append(element("strong", cameraName(camera.name)));
  if (camera.on) {
    info.append(element("span", PURPOSE_NAME[camera.purpose] + (camera.chosen ? "" : " (suggested)"), "cam-for"),
      element("span", `${camera.today.sent} sent · ${camera.today.held} held today`, "note"));
  } else info.append(element("span", "Tap to watch it", "note"));
  tile.append(shot, info);
  tile.setAttribute("aria-label", `${cameraName(camera.name)}${camera.on ? `: ${PURPOSE_NAME[camera.purpose]}` : ", not watched"}`);
  tile.addEventListener("click", () => openCamera(camera.name));
  return tile;
}

function openCamera(name) {
  cameraOpen = name;
  const camera = world.cameraView.cameras.find((c) => c.name === name);
  $("camera-overview").hidden = true;
  $("camera-detail").hidden = false;
  cameraPage(camera);
  $("camera-detail").scrollIntoView({ block: "start" });
}

function closeCamera() {
  cameraOpen = null;
  $("camera-detail").hidden = true;
  $("camera-detail").replaceChildren();
  $("camera-overview").hidden = false;
}

function cameraPage(camera) {
  const page = $("camera-detail"), message = "camera-detail-message";
  const back = element("button", "← All cameras", "quiet cam-back");
  back.type = "button";
  back.addEventListener("click", closeCamera);
  const status = element("p", "", "message");
  status.id = message;
  status.setAttribute("role", "status");
  if (!camera.on) {
    const watch = element("button", "Watch this camera");
    watch.type = "button";
    watch.addEventListener("click", () => busy(watch, message, async () => {
      showCameras(await api("camera", { camera: camera.name, on: true }));
      return "Watching";
    }));
    page.replaceChildren(back, element("h1", cameraName(camera.name)), element("p", "BRAM does not watch this camera. Nothing from it reaches BRAM or your model until you turn it on.", "note"), watch, status);
    return;
  }
  const hero = element("div", undefined, "cam-hero");
  const shot = element("div", undefined, "cam-shot");
  shot.append(cameraPicture(camera));
  const side = element("div", undefined, "cam-side");
  side.append(element("h1", cameraName(camera.name)), element("p", `${camera.today.sent} sent · ${camera.today.held} held today`, "note"),
    element("h2", "What is it for?"));
  const choose = element("div", undefined, "cam-choose");
  choose.setAttribute("role", "radiogroup");
  choose.setAttribute("aria-label", "What is it for?");
  for (const [id, name, says] of PURPOSES) {
    const option = element("button", undefined, "cam-opt");
    option.type = "button";
    option.setAttribute("role", "radio");
    option.setAttribute("aria-checked", String(camera.purpose === id));
    // Names only: what the chosen one does is said once, under them.
    option.append(element("span", undefined, "cam-ring"), element("strong", name));
    option.title = says;
    option.addEventListener("click", () => busy(option, message, async () => {
      showCameras(await api("camera-purpose", { camera: camera.name, purpose: id }));
      return `Saved: ${name}`;
    }));
    choose.append(option);
  }
  side.append(choose);
  const chosen = PURPOSES.find(([id]) => id === camera.purpose);
  if (chosen) side.append(element("p", chosen[2], "cam-says"));
  if (!camera.chosen) side.append(element("p", "Suggested from the camera's name. Tap one to choose.", "note"));
  if (camera.purpose === "custom") side.append(element("p", "Set up before purposes came in. Choose one to replace it.", "note"));
  if (ALWAYS[camera.purpose]) side.append(element("p", ALWAYS[camera.purpose], "cam-always"));
  const look = element("label", undefined, "check"), lookBox = element("input");
  lookBox.type = "checkbox";
  lookBox.checked = camera.describe;
  lookBox.addEventListener("change", () => busy(lookBox, message, async () => {
    const confirm = await askPassword(lookBox.checked ? `Pictures from ${cameraName(camera.name)} will go to your own model, which looks at each one.` : `Stop your model looking at ${cameraName(camera.name)}? Messages then go by the rules alone.`);
    showCameras(await api("camera-describe", { camera: camera.name, on: lookBox.checked, confirm }));
    return lookBox.checked ? "Your model looks at this camera's pictures" : "Your model no longer looks";
  }));
  look.append(lookBox, " Your model looks at each picture");
  side.append(look);
  if (!camera.describe) side.append(element("p", "Off: no animal is held back, and nothing is learned. Turn it on so BRAM can look.", "note"));
  hero.append(shot, side);

  const seen = element("section", undefined, "cam-section");
  seen.append(element("h2", "What it saw"));
  const list = element("div", undefined, "cam-list"), recent = camera.recent || [];
  if (!recent.length) list.append(element("p", "Nothing yet.", "note"));
  const shown = camera.showAll ? recent : recent.slice(0, 6);
  for (const event of shown) list.append(sighting(camera, event, message));
  seen.append(list);
  if (recent.length > shown.length) {
    const more = element("button", "Show earlier", "quiet small");
    more.type = "button";
    more.addEventListener("click", () => { camera.showAll = true; cameraPage(camera); });
    seen.append(more);
  }

  const taught = element("section", undefined, "cam-section");
  taught.append(element("h2", "What you taught it"));
  const lessons = world.cameraView.learned.map((item, index) => ({ item, index })).filter(({ item }) => item.camera === camera.name).reverse();
  if (!lessons.length) taught.append(element("p", "Nothing yet. Answer It matters or Doesn't matter on something it saw. What you teach one camera counts on all of them.", "note"));
  const ul = element("ul", undefined, "cam-lessons");
  for (const { item, index } of lessons) {
    const row = element("li"), left = element("span");
    left.append(element("strong", item.matters ? "Matters" : "Not news", item.matters ? "cam-m" : "cam-n"), ` ${item.note || item.seen}`);
    if (item.note && item.seen) left.append(element("small", `Your model saw: ${item.seen}`));
    const forget = element("button", "Forget", "quiet small");
    forget.type = "button";
    forget.addEventListener("click", () => busy(forget, message, async () => {
      showCameras(await api("camera-forget", { index }));
      return "Forgotten";
    }));
    row.append(left, forget);
    ul.append(row);
  }
  taught.append(ul);

  page.replaceChildren(back, hero, status, seen, taught, cameraAdvanced(camera, message));
}

function sighting(camera, event, message) {
  const card = element("article", undefined, "cam-sight");
  const shot = element("div", undefined, "cam-shot");
  shot.append(cameraPicture(camera, event));
  const body = element("div", undefined, "cam-body");
  const head = element("div", undefined, "row");
  if (event.sent !== null && event.sent !== undefined) head.append(element("span", event.sent ? "Sent" : "Held", `cam-chip ${event.sent ? "sent" : "held"}`));
  head.append(element("small", when(event.start), "note"));
  body.append(head, element("p", `${PEOPLE_AND_THINGS[event.label] || event.label}${event.who ? `: ${event.who}` : ""}${event.zones.length ? ` · ${event.zones.join(", ").replaceAll("_", " ")}` : ""}`, "cam-what"));
  if (event.why) body.append(element("p", event.why, "note"));
  if (event.description) body.append(element("p", `Your model saw: ${event.description}`, "cam-words"));
  if (event.taught !== null && event.taught !== undefined) {
    body.append(element("p", event.taught ? "You said it matters" : "You said it doesn't matter", "good"));
  } else if (event.description) {
    const ask = element("div", undefined, "row");
    for (const [label, matters] of [["It matters", true], ["Doesn't matter", false]]) {
      const button = element("button", label, "quiet small");
      button.type = "button";
      button.addEventListener("click", () => {
        const form = element("form", undefined, "cam-teach row"), note = element("input"), save = element("button", "Teach BRAM", "small");
        note.placeholder = matters ? "What is it? Such as a delivery" : "What is it? Such as my car";
        note.maxLength = 200;
        note.setAttribute("aria-label", "What is it");
        form.addEventListener("submit", (submitted) => {
          submitted.preventDefault();
          busy(save, message, async () => {
            form.remove();
            showCameras(await api("camera-learn", { camera: camera.name, id: event.id, matters, note: note.value }));
            return "Learned. It counts on every camera.";
          });
        });
        form.append(note, save);
        ask.replaceWith(form);
        note.focus();
      });
      ask.append(button);
    }
    body.append(ask);
  }
  card.append(shot, body);
  return card;
}

function cameraAdvanced(camera, message) {
  const box = element("details", undefined, "cam-advanced");
  box.append(element("summary", "Advanced: zones, doors, and describing it"));
  const grid = element("div", undefined, "cam-adv-grid");
  const setup = camera.setup || { doors: [], zones: [] }, boxes = {};
  const group = (title, items, on, note) => {
    const set = element("fieldset");
    set.append(element("legend", title));
    if (note) set.append(element("p", note, "note"));
    boxes[title] = items.map(([id, label]) => {
      const row = element("label", undefined, "check"), input = element("input");
      input.type = "checkbox";
      input.value = id;
      input.checked = on.includes(id);
      row.append(input, ` ${label}`);
      set.append(row);
      return input;
    });
    grid.append(set);
  };
  group("Where counts", camera.zones.map((z) => [z, z.replaceAll("_", " ")]), setup.zones || [],
    camera.zones.length ? "Frigate zones. None chosen: the whole picture. Outside them is left out, such as the street. A camera that moves is better taught than zoned." : "This camera has no zones in Frigate, so the whole picture counts.");
  group("Doors it looks at", cameraDoors.map((d) => [d.entity_id, d.name]), setup.doors || [],
    "Someone here while one is open or unlocked is told at once.");
  const save = element("button", "Save zones and doors", "small");
  save.type = "button";
  const picked = (title) => boxes[title].filter((input) => input.checked).map((input) => input.value);
  save.addEventListener("click", () => busy(save, message, async () => {
    showCameras(await api("camera-setup", { camera: camera.name, zones: picked("Where counts"), doors: picked("Doors it looks at") }));
    return "Saved. Home Assistant uses it from now on, and notes the change in its log.";
  }));
  const scene = element("div");
  const text = element("textarea"), keep = element("button", "Save", "small");
  text.value = camera.scene;
  text.maxLength = 600;
  text.rows = 4;
  text.placeholder = "Ours: the concrete driveway with the basketball hoop. Neighbors': the house with the red door. The street: people walking there.";
  text.setAttribute("aria-label", `What ${cameraName(camera.name)} sees`);
  keep.type = "button";
  keep.addEventListener("click", () => busy(keep, message, async () => {
    showCameras(await api("camera-scene", { camera: camera.name, text: text.value }));
    return "Saved. Your model reads it with each picture from this camera.";
  }));
  scene.append(element("strong", "Describe what it sees"), element("p", "Things your model can spot in any picture, wherever the camera points.", "note"), text, keep);
  const stop = element("button", "Stop watching this camera", "quiet small");
  stop.type = "button";
  stop.addEventListener("click", () => busy(stop, message, async () => {
    showCameras(await api("camera", { camera: camera.name, on: false }));
    return "Not watching. Its events and picture were dropped.";
  }));
  grid.append(scene);
  box.append(grid, save, stop);
  return box;
}

// Does it matter? The answer, and what it was, teach BRAM's model about this camera.
function notNews(camera, event, key) {
  const acts = element("div", undefined, "acts"), ask = element("small", "Does it matter?");
  const yes = element("button", "It matters"), no = element("button", "Doesn't matter"), link = element("a", "Cameras");
  link.href = "#cameras";
  const answer = (matters) => {
    const form = element("form", undefined, "acts"), note = element("input"), save = element("button", "Tell BRAM");
    note.placeholder = matters ? "What is it? Such as a delivery at our door" : "What is it? Such as the neighbor in his driveway";
    note.maxLength = 200;
    note.setAttribute("aria-label", "What is it");
    form.addEventListener("submit", async (submitted) => {
      submitted.preventDefault();
      save.disabled = true;
      try {
        showCameras(await api("camera-learn", { camera: camera.name, id: event.id, matters, note: note.value }));
        closePop(key);
      } catch (error) {
        save.disabled = false;
        save.textContent = error.message;
      }
    });
    form.append(note, save);
    acts.replaceWith(form);
    note.focus();
  };
  for (const [button, matters] of [[yes, true], [no, false]]) {
    button.type = "button";
    button.addEventListener("click", () => answer(matters));
  }
  acts.append(ask, yes, no, link);
  return acts;
}

// Camera names as people say them: RoofCamera is Roof camera.
function cameraName(name) {
  const words = name.replace(/([a-z])([A-Z])/g, "$1 $2").replace(/[_-]+/g, " ").trim().toLowerCase();
  return words.charAt(0).toUpperCase() + words.slice(1);
}

const PEOPLE_AND_THINGS = { person: "Person", car: "Car", package: "Package", dog: "Dog", cat: "Cat" };

function showLooking(view, on) {
  const pretty = cameraName;
  $("look-quiet").hidden = Boolean(on.length);
  $("look-count").textContent = on.length ? `${on.length} camera${on.length === 1 ? "" : "s"}` : "Nothing";
  // No picture here: it shows in the window in the middle. Tap a camera to open its last one.
  const answerable = (target, camera) => {
    target.classList.add("answer");
    target.tabIndex = 0;
    target.setAttribute("role", "button");
    target.title = "Open it, and tell BRAM whether it matters";
    target.onclick = () => cameraWindow(camera, camera.last);
    target.onkeydown = (key) => { if (key.key === "Enter" || key.key === " ") { key.preventDefault(); cameraWindow(camera, camera.last); } };
  };
  $("hud-cameras").replaceChildren(...on.flatMap((camera) => {
    const [text, good] = cameraLine(camera);
    const lines = row(pretty(camera.name), camera.offline ? "no picture" : camera.last ? camera.last.who || camera.last.label : "quiet", good === false ? "bad" : good ? "" : "off", camera.last ? text : "");
    if (camera.last) answerable(lines[0], camera);
    return lines;
  }));
  // Words from the model come later; they fill in a window that is still open.
  for (const camera of on) {
    const words = camera.last?.description, win = words && $("hud-alerts").querySelector(`[data-key="${CSS.escape(`camera:${camera.last.id}`)}"] .body`);
    if (win && !win.querySelector(".words")) win.insertBefore(element("p", words, "words"), win.querySelector("small")?.nextSibling || null);
  }
  // An event BRAM told you about pops up over the brain with its picture. Everything else
  // only updates Looking at. The first look only learns what is there.
  for (const camera of on) {
    const event = camera.last, key = event && `camera:${event.id}`;
    if (!event || seen.cameras.has(key) || !(event.told || !seen.camerasReady)) continue;
    const first = !seen.camerasReady;
    seen.cameras.add(key);
    if (first || Date.now() / 1000 - event.start > 300) continue;
    cameraWindow(camera, event);
  }
  for (const camera of on) {
    const event = camera.last, key = event && `seen:${event.id}`;
    if (!event || seen.cameras.has(key)) continue;
    const fresh = seen.camerasReady && Date.now() / 1000 - event.start <= 300;
    seen.cameras.add(key);
    if (fresh && !event.told) deck.pulse("Cameras");
  }
  seen.camerasReady = true;
}

// One camera window at a time: the picture BRAM looked at, its words, and Does it matter?
function cameraWindow(camera, event) {
  const key = `camera:${event.id}`, pretty = cameraName;
  if ($("hud-alerts").querySelector(`[data-key="${CSS.escape(key)}"]`)) return;
  const what = event.who || PEOPLE_AND_THINGS[event.label] || event.label;
  // A newer camera event does not take away one you are answering.
  if ($("hud-alerts").querySelector('[data-key^="camera:"][data-held]')) return;
  for (const win of [...$("hud-alerts").querySelectorAll('[data-key^="camera:"]')]) win.remove();
  popUp(key, event.label === "person" ? "warn" : "good", `Camera · ${pretty(camera.name)}`, `${what} at ${pretty(camera.name)}`,
    [(event.zones || []).join(", ").replaceAll("_", " "), new Date(event.start * 1000).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })].filter(Boolean).join(" · "),
    null,
    `/api/camera-event?camera=${encodeURIComponent(camera.name)}&e=${encodeURIComponent(event.id)}`,
    notNews(camera, event, key));
  const win = $("hud-alerts").querySelector(`[data-key="${CSS.escape(key)}"] .body`);
  if (win && event.description && !win.querySelector(".words")) win.insertBefore(element("p", event.description, "words"), win.querySelector("small")?.nextSibling || null);
}

// Memory: everything shown here can be changed or deleted (E7).
function showMemory(view) {
  world.memoryOn = view.on;
  $("memory-state").textContent = view.on ? "On" : "Off";
  $("memory-state").className = view.on ? "good" : "note";
  $("memory-toggle").textContent = view.on ? "Turn off" : "Turn on";
  $("memory-forget").hidden = !view.items.length && !view.notes.length;
  $("memory-people-box").hidden = !view.on || !view.people.length;
  $("memory-people").replaceChildren(...view.people.map((person) => {
    const row = element("li"), box = element("label", undefined, "check"), input = element("input");
    input.type = "checkbox";
    input.checked = person.on;
    input.addEventListener("change", () => busy(input, "memory-message", async () => {
      if (!input.checked && !window.confirm(`Turn memory off for ${person.name}, and forget what was theirs?`)) {
        input.checked = true;
        return "";
      }
      showMemory(await api("memory-person", { person: person.name, on: input.checked }));
      return input.checked ? `On for ${person.name}` : `Off for ${person.name}`;
    }));
    box.append(input, " Remember");
    row.append(element("span", person.name + (person.me ? " (you)" : "")), box);
    if (!person.me) {
      // Another name of yours, such as your Home Assistant user: one memory, not several.
      const mine = element("button", "This is me", "small");
      mine.type = "button";
      mine.addEventListener("click", () => busy(mine, "memory-message", async () => {
        if (!window.confirm(`Is ${person.name} you? What BRAM keeps for ${person.name} becomes yours, and chat as ${person.name} is chat as you from now on.`)) return "";
        showMemory(await api("memory-person", { person: person.name, me: true }));
        return `${person.name} is you now`;
      }));
      box.after(mine);
    }
    return row;
  }));
  $("memory-card").hidden = !view.on && !view.items.length;
  $("notes-card").hidden = !view.on && !view.notes.length;
  loadPets().catch(() => {});  // pets are kept with memory, so their card follows it
  $("notes-list").replaceChildren(...(view.notes.length ? view.notes.map((item) => memoryRow(item, "notes-list-message", 1000))
    : [element("li", view.on ? "No notes yet. Say \"Note that...\" in chat, or add one above." : "Nothing.")]));
  $("memory-list").replaceChildren(...(view.items.length ? view.items.map((item) => memoryRow(item, "memory-list-message", 300))
    : [element("li", view.on ? "Nothing yet. Say \"Remember that...\" in chat." : "Nothing.")]));
}

function memoryRow(item, messageId, longest) {
  {
    const row = element("li"), left = element("span", item.text);
    left.append(element("span", `${item.person} · ${item.source} · ${new Date(item.at * 1000).toLocaleDateString()}`, "note sub"));
    left.style.minWidth = "0";
    const side = element("span"), change = element("button", "Change", "quiet small"), remove = element("button", "Delete", "quiet small");
    change.addEventListener("click", () => {
      const form = element("form", undefined, "row"), input = element("input"), save = element("button", "Save", "small");
      input.value = item.text;
      input.maxLength = longest;
      input.setAttribute("aria-label", "What to remember");
      form.addEventListener("submit", (event) => {
        event.preventDefault();
        busy(save, messageId, async () => {
          showMemory(await api("memory-edit", { id: item.id, text: input.value }));
          return "Changed";
        });
      });
      form.append(input, save);
      row.replaceChildren(form);
      input.focus();
    });
    remove.addEventListener("click", () => busy(remove, messageId, async () => {
      showMemory(await api("memory-delete", { id: item.id }));
      return "Deleted";
    }));
    side.append(change, remove);
    row.append(left, side);
    return row;
  }
}

async function loadMemory() {
  showMemory(await api("memory"));
}

function showRouter(view) {
  if (world.router?.url && view.url && Boolean(world.router.connected) !== Boolean(view.connected))
    happen(view.connected ? "Router answering" : "Router not answering", view.connected ? "" : "bad", "", "Router");
  world.router = view;
  $("router-url").value = view.url;
  $("router-secret").value = "";
  $("router-secret").placeholder = view.url ? "Saved; leave empty to keep it" : "";
  $("router-off").hidden = !view.url;
  $("router-state").textContent = !view.url ? "Not connected" : view.connected ? `Connected${view.version ? ` · OPNsense ${view.version}` : ""}${view.update ? " · update waiting" : ""}` : "Not answering";
  $("router-state").className = !view.url ? "note" : view.connected ? "good" : "bad";
  if (view.reason) say("router-message", view.reason, "bad");
  $("router-card").hidden = !view.devices;
  $("router-count").textContent = `${view.devices} device${view.devices === 1 ? "" : "s"} on your networks`;
  let where = null;
  $("router-list").replaceChildren(...view.list.flatMap((item) => {
    const rows = [];
    if (item.where !== where) {
      where = item.where;
      rows.push(element("li", where || "Network", "note"));
    }
    const row = element("li"), left = element("span", item.name || "No name");
    left.append(element("span", `${item.ip} · ${item.mac}`, "note sub"));
    row.append(left);
    rows.push(row);
    return rows;
  }));
}

async function loadRouter() {
  showRouter(await api("router"));
}

async function loadCameras() {
  world.cameraView = await api("cameras");
  showCameras(world.cameraView);
}

function hourSelect(value, label) {
  const select = element("select");
  select.setAttribute("aria-label", label);
  for (let hour = -1; hour < 24; hour += 1) {
    const option = element("option", hour < 0 ? "Off" : new Date(2000, 0, 1, hour).toLocaleTimeString([], { hour: "numeric" }));
    option.value = hour;
    option.selected = hour === (value ?? -1);
    select.append(option);
  }
  return select;
}

function quietRow(channel, quiet, messageId) {
  const row = document.querySelector(`.quiet-row[data-channel=${channel}]`);
  const from = hourSelect(quiet.from, "Quiet from"), to = hourSelect(quiet.to, "Quiet until");
  const save = element("button", "Save quiet hours", "quiet small");
  save.addEventListener("click", () => busy(save, messageId, async () => {
    const start = Number(from.value), end = Number(to.value);
    const off = start < 0 || end < 0;
    await api("quiet", {
      channel, from: off ? null : start, to: off ? null : end,
      timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
    });
    return off ? "Quiet hours are off" : "Saved";
  }));
  row.replaceChildren(element("label", "Quiet hours"), from, element("span", "to"), to, save);
}

async function loadMessages() {
  const { ntfy, telegram, muted } = await api("messages");
  const state = (id, ready) => { $(id).textContent = ready ? "On" : "Off"; $(id).className = ready ? "good" : "note"; };
  state("tg-state", telegram.on && telegram.linked);
  $("tg-on").checked = telegram.on;
  $("tg-chat").checked = telegram.chat;
  $("tg-token").value = "";
  $("tg-token").placeholder = telegram.token_saved ? `Saved (${telegram.bot})` : "";
  $("tg-link").textContent = telegram.linked ? "Link a different account" : "Link my account";
  state("ntfy-state", ntfy.on && ntfy.topic);
  $("ntfy-on").checked = ntfy.on;
  $("ntfy-url").value = ntfy.url;
  $("ntfy-phone").value = ntfy.phone_url || `http://${location.hostname}:2586`;
  $("ntfy-server").textContent = ntfy.phone_url;
  $("ntfy-topic").textContent = ntfy.topic;
  $("ntfy-help").hidden = !ntfy.link;
  if (ntfy.link) {
    $("ntfy-link").href = ntfy.link;
    $("ntfy-qr").src = "/api/ntfy-qr?" + encodeURIComponent(ntfy.topic);
  }
  quietRow("telegram", telegram.quiet, "tg-message");
  quietRow("ntfy", ntfy.quiet, "ntfy-message");
  $("muted").replaceChildren(...(muted.length ? muted.map((item) => {
    const row = element("li"), undo = element("button", "Allow again", "quiet small");
    undo.addEventListener("click", () => busy(undo, "messages-message", async () => {
      await api("unmute", { house_id: item.house_id, key: item.key });
      await loadMessages();
    }));
    row.append(element("span", `${item.house}: ${item.key}`), undo);
    return row;
  }) : [element("li", "None")]));
}

async function saveNtfy(extra = {}) {
  const confirm = await askPassword("This is where BRAM sends your alerts.");
  await api("ntfy", {
    confirm, on: $("ntfy-on").checked, url: $("ntfy-url").value, phone_url: $("ntfy-phone").value, ...extra,
  });
  await loadMessages();
}

// --- home ---

const world = { houses: [], monitors: [], urgent: 0, devices: 0, groups: [], rooms: new Map() };

function dots(id, items) {
  $(id).replaceChildren(...(items.length ? items.map(([name, good, text]) => {
    const row = element("li"), left = element("span");
    left.append(element("i", undefined, good === null ? "dot" : good ? "dot up" : "dot down"), name);
    row.append(left, element("span", text, "note"));
    return row;
  }) : [element("li", "Nothing yet")]));
}

function headline(problem) {
  const hour = new Date().getHours(), user = $("nav-user").textContent;
  $("hello").textContent = `Good ${hour < 12 ? "morning" : hour < 18 ? "afternoon" : "evening"}, ${user}`;
  const down = [...world.houses.filter((house) => !house.connected), ...world.monitors.filter((item) => item.up === false)];
  $("hero").classList.toggle("worried", Boolean(problem) || down.length > 0 || world.urgent > 0);
  $("hud-pulse").textContent = problem ? "No signal" : world.urgent ? "Alert" : down.length ? "Attention" : "Watching";
  document.body.classList.toggle("worried-deck", Boolean(problem) || down.length > 0 || world.urgent > 0);
  $("hud-pulse").className = problem || world.urgent ? "bad" : down.length ? "amber" : "";
  if (world.urgent && !problem) {
    $("headline").textContent = world.urgent === 1 ? "A safety sensor needs you" : `${world.urgent} safety sensors need you`;
    $("detail").textContent = "See Needs you. Home Assistant has messaged your phones if you set that up.";
  } else if (problem) {
    $("headline").textContent = "I can't see clearly";
    $("detail").textContent = problem;
  } else if (!world.houses.length) {
    $("headline").textContent = "Let's get connected";
    $("detail").textContent = "I can't see a home yet.";
  } else if (down.length) {
    $("headline").textContent = down.length === 1 ? `${down[0].name} isn't answering` : `${down.length} things aren't answering`;
    $("detail").textContent = down.map((item) => item.name).join(", ");
  } else {
    $("headline").textContent = "Everything I watch is answering";
    $("detail").textContent = `${world.houses.length} home${world.houses.length === 1 ? "" : "s"}, ${world.monitors.length} monitor${world.monitors.length === 1 ? "" : "s"}. Leaks and other home alerts come straight from Home Assistant.`;
  }
}

function bubble(role, text, facts = []) {
  const box = element("div", undefined, `bubble ${role}`);
  box.append(element("p", text));
  if (facts.length) {
    const list = element("ul", undefined, "facts");
    list.append(...facts.map((fact) => element("li", fact)));
    box.append(list);
  }
  $("chat-log").append(box);
  $("chat-log").scrollTop = $("chat-log").scrollHeight;
  $("chat-clear").hidden = false;
  return box;
}

// --- voice ---

const MAX_TALK = 30000;
let player = null, playing = null, recording = null;

// Every voice in one list: Piper's, and a voice server's such as Kokoro. Found by themselves.
let voiceNow = {}, voiceFound = {};
const serverName = (url) => /8880|kokoro/i.test(url) ? "Kokoro" : /9527|vibe/i.test(url) ? "VibeVoice" : "Voice server";

async function loadVoice(look = true) {
  const voice = await api("speech");
  voiceNow = voice;
  $("voice-hear").value = voice.hear;
  $("voice-speak").value = voice.speak;
  $("voice-server").value = voice.server || "";
  $("hear-dot").className = voice.hear ? "dot up" : "dot";
  $("hear-state").textContent = voice.hear ? `Whisper, at ${voice.hear}` : "Not set up";
  const speaking = voice.server ? `${serverName(voice.server)}: ${voice.server_voice || "its own voice"}`
    : voice.speak ? `Piper: ${voice.voice || "its own voice"}` : "";
  $("speak-dot").className = speaking ? "dot up" : "dot";
  $("speak-state").textContent = !speaking ? "Not set up"
    : speaking + (voice.server && voice.speak ? ", or Piper while it is stopped" : "");
  const speaks = Boolean(voice.speak || voice.server);
  $("voice-test").hidden = !speaks;
  $("hear-test").hidden = !voice.hear;
  $("voice-off").hidden = !(speaks || voice.hear);
  $("talk").hidden = !voice.hear;
  $("aloud-box").hidden = !speaks;
  if (look) await findVoices(voice.server_known ? { server: voice.server_known } : {});
}

async function findVoices(addresses = {}) {
  voiceFound = await api("speech-find", { host: location.hostname, ...addresses });
  if (voiceFound.set_up) { await loadVoice(false); say("voice-message", "Found and set up by itself. Choose a voice below if you like.", "good"); }
  const { hear, speak, server } = voiceFound;
  const options = [];
  if (server) for (const name of server.voices.length ? server.voices : [""]) options.push([`server:${name}`, `${serverName(server.address)}: ${name || "its own voice"}`]);
  if (speak) {
    const language = (navigator.language || "en").slice(0, 2).toLowerCase();
    const mine = speak.voices.filter((v) => v.language.toLowerCase().startsWith(language));
    options.push(["piper:", "Piper: its own voice"], ...(mine.length ? mine : speak.voices).map((v) => [`piper:${v.name}`, `Piper: ${v.ready ? "" : "\u2601 "}${v.name}`]));
  }
  const now = voiceNow.server ? `server:${voiceNow.server_voice || ""}` : `piper:${voiceNow.voice || ""}`;
  $("voice-list").replaceChildren(...options.map(([value, text]) => {
    const option = element("option", text);
    option.value = value;
    option.selected = value === now;
    return option;
  }));
  $("voice-pick").hidden = !options.length;
  $("voice-missing").hidden = Boolean(hear && (speak || server));
  if (!$("voice-hear").value && hear) $("voice-hear").value = hear.address;
  if (!$("voice-speak").value && speak) $("voice-speak").value = speak.address;
  if (!$("voice-server").value && server) $("voice-server").value = server.address;
  return options.length ? "" : "No voices found yet.";
}

function chosenVoice() {
  const [kind, ...rest] = $("voice-list").value.split(":");
  return { kind, name: rest.join(":") };
}

let speaking = 0;  // each new reply, or hush, ends the one before

function hush() {
  speaking += 1;
  if (playing) playing.stop();
  playing = null;
  deck.listen(null);
}

async function sound(path, body) {
  player ??= new AudioContext();
  await player.resume();
  const response = await fetch("/api/" + path, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  });
  if (!response.ok) throw new Error((await response.json()).error || "BRAM could not speak");
  const problem = response.headers.get("X-Voice-Problem");
  if (problem) say("chat-message", `${problem}, so Piper spoke instead.`, "bad");
  return player.decodeAudioData(await response.arrayBuffer());
}

// Plays one sound; done when it ends.
function playSound(buffer) {
  if (playing) playing.stop();
  playing = player.createBufferSource();
  playing.buffer = buffer;
  // BRAM's core moves with its own voice.
  const ear = player.createAnalyser();
  ear.fftSize = 256;
  playing.connect(ear);
  ear.connect(player.destination);
  deck.listen(ear, "speaking");
  const mine = playing;
  return new Promise((done) => {
    playing.addEventListener("ended", () => { if (playing === mine || !playing) deck.listen(null); done(); });
    playing.start();
  });
}

async function play(path, body) {
  const buffer = await sound(path, body);
  hush();
  playSound(buffer);
}

// The first sentence plays as soon as it is ready; the next is made while one plays.
function sentences(text) {
  const parts = [], words = text.slice(0, 1500).match(/[^.!?]+[.!?]*\s*/g) || [text];
  for (const part of words) {
    if (parts.length && parts[parts.length - 1].length < 25) parts[parts.length - 1] += part;  // no tiny pieces
    else parts.push(part);
  }
  return parts.map((part) => part.trim()).filter(Boolean);
}

// Speaks text as it arrives: each sentence is made as soon as it is whole, while the one
// before plays. add() takes more text; end() says the rest and is done when all has played.
function talker() {
  hush();
  const mine = speaking;
  let held = "", said = 0, making = Promise.resolve(), spoken = Promise.resolve();
  const queue = (parts) => {
    for (const part of parts) {
      if (said >= 1500) return;
      said += part.length;
      const made = making.then(() => mine === speaking ? sound("speak", { text: part }) : null);
      made.catch(() => {});
      making = made.catch(() => {});  // one at a time, so a voice server is not swamped
      spoken = spoken.then(async () => {
        const buffer = await made;
        if (buffer && mine === speaking) await playSound(buffer);  // hushed, or a newer reply
      });
    }
  };
  return {
    add(text) {
      held += text;
      const whole = held.match(/^[\s\S]*[.!?]["')]*\s/);  // up to the last finished sentence
      if (!whole || whole[0].trim().length < 25) return;  // no tiny pieces
      held = held.slice(whole[0].length);
      queue(sentences(whole[0]));
    },
    now(text) {  // said at once, such as "Let me check."
      queue([text]);
    },
    end() {
      queue(sentences(held));
      held = "";
      return spoken;
    },
  };
}

function speak(text) {
  const voice = talker();
  voice.add(text);
  return voice.end();
}

// A chat answer as the model writes it: onPiece gets each piece, the end gets the whole reply.
async function ask(body, onPiece, onCheck) {
  let response;
  try {
    response = await fetch("/api/chat", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ...body, stream: true }),
    });
  } catch {
    throw new Error("The BRAM Server did not answer");
  }
  if (response.status === 401) show("login");
  if (!(response.headers.get("Content-Type") || "").includes("ndjson")) {
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.error || "Something went wrong");
    return data;
  }
  const reader = response.body.getReader(), decoder = new TextDecoder();
  let held = "";
  for (;;) {
    let chunk;
    try {
      chunk = await reader.read();
    } catch {
      throw new Error("The BRAM Server stopped answering");
    }
    held += decoder.decode(chunk.value || new Uint8Array(), { stream: !chunk.done });
    const lines = held.split("\n");
    held = chunk.done ? "" : lines.pop();
    for (const line of lines) {
      if (!line.trim()) continue;
      const data = JSON.parse(line);
      if (data.error) throw new Error(data.error);
      if (data.done) return data;
      if (data.piece) onPiece(data.piece);
      if (data.checking) onCheck?.(data.checking);
    }
    if (chunk.done) throw new Error("The answer was cut off");
  }
}

async function openMicrophone() {
  if (!navigator.mediaDevices) throw new Error("This browser only allows the microphone over https");
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, channelCount: 1 } });
  } catch {
    throw new Error("The microphone was not allowed");
  }
  const context = new AudioContext(), parts = [];
  const stop = async () => {
    deck.listen(null);
    for (const track of stream.getTracks()) track.stop();
    await context.close();
    return toPcm(parts, context.sampleRate);
  };
  try {
    await context.audioWorklet.addModule("recorder.js");
    const node = new AudioWorkletNode(context, "recorder");
    node.port.onmessage = (event) => parts.push(event.data);
    const input = context.createMediaStreamSource(stream), ear = context.createAnalyser();
    ear.fftSize = 256;
    input.connect(node);
    input.connect(ear);
    deck.listen(ear, "listening");
  } catch (error) {
    await stop();
    throw error;
  }
  return stop;
}

// To 16 kHz, 16-bit, mono.
function toPcm(parts, rate) {
  const all = new Float32Array(parts.reduce((sum, part) => sum + part.length, 0));
  let at = 0;
  for (const part of parts) { all.set(part, at); at += part.length; }
  const step = rate / 16000, out = new Int16Array(Math.min(Math.floor(all.length / step), 480000));
  for (let i = 0; i < out.length; i += 1) {
    const from = Math.floor(i * step), to = Math.max(from + 1, Math.floor((i + 1) * step));
    let sum = 0;
    for (let j = from; j < to; j += 1) sum += all[j];
    out[i] = Math.max(-1, Math.min(1, sum / (to - from))) * 32767;
  }
  return out;
}

function talkStart(button, messageId, done) {
  if (recording || $("chat-send").disabled) return;
  hush();
  player ??= new AudioContext();  // created by a press, so the browser lets it play later
  player.resume();
  button.classList.add("live");
  say(messageId, "Listening. Let go when you are done.");
  const opening = openMicrophone();
  opening.catch(() => {});
  recording = { opening, button, messageId, done, timer: setTimeout(talkStop, MAX_TALK) };
}

async function talkStop() {
  if (!recording) return;
  const { opening, button, messageId, done, timer } = recording;
  recording = null;
  clearTimeout(timer);
  button.classList.remove("live");
  button.disabled = true;
  try {
    const pcm = await (await opening)();
    if (pcm.length < 4000) throw new Error("Hold the button while you speak");
    say(messageId, "Working out what you said...");
    const response = await fetch("/api/hear", { method: "POST", headers: { "Content-Type": "application/octet-stream" }, body: pcm });
    const data = await response.json();
    if (response.status === 401) show("login");
    if (!response.ok) throw new Error(data.error || "Something went wrong");
    if (!data.text) throw new Error("I didn't catch that");
    say(messageId, "");
    done(data.text);
  } catch (error) {
    say(messageId, error.message, "bad");
  } finally {
    button.disabled = false;
  }
}

function holdToTalk(button, messageId, done) {
  const begin = () => talkStart(button, messageId, done);
  button.addEventListener("pointerdown", (event) => {
    if (event.button !== 0) return;
    button.setPointerCapture(event.pointerId);
    begin();
  });
  for (const name of ["pointerup", "pointercancel"]) button.addEventListener(name, talkStop);
  button.addEventListener("keydown", (event) => {
    if (event.key !== " " && event.key !== "Enter") return;
    event.preventDefault();
    if (!event.repeat) begin();
  });
  button.addEventListener("keyup", (event) => {
    if (event.key === " " || event.key === "Enter") talkStop();
  });
  button.addEventListener("contextmenu", (event) => event.preventDefault());
}

// BRAM's questions: how many are waiting, and how to answer them.
let questionsVoice = false;  // answering out loud: each question is spoken, then BRAM listens

async function loadQuestions() {
  const view = await api("questions");
  $("questions").checked = view.on;
  $("questions-remind").checked = view.remind;
  $("questions-remind-box").hidden = !view.on || !view.telegram;
  const show = view.on && view.count > 0 && !view.asking;
  $("questions-bar").hidden = !show;
  $("questions-count").textContent = `BRAM has ${view.count} question${view.count === 1 ? "" : "s"} for you`;
  if (show) questionArc(view.count);
  $("ask-telegram").hidden = !view.telegram;
  $("ask-voice").hidden = $("talk").hidden || $("aloud-box").hidden;  // needs hearing and speaking
}

// On the brain screen: an arc under the brain, a tick for each question waiting, and the count
// in a reticle. Tapped, holographic nodes fly out of the reticle, one for each way to answer.
let arcCount = null;
function questionArc(count) {
  if (count === arcCount && $("questions-arc").firstChild) return;
  arcCount = count;
  const NS = "http://www.w3.org/2000/svg", svg = document.createElementNS(NS, "svg");
  const node = (name, attrs, text) => {
    const n = document.createElementNS(NS, name);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
    if (text !== undefined) n.textContent = text;
    return n;
  };
  svg.setAttribute("viewBox", "0 0 420 84");
  svg.setAttribute("aria-hidden", "true");
  const at = (t, y0, dip) => {  // a point on the curve, and the way out from it
    const x = 20 + t * 380, y = y0 + 4 * dip * t * (1 - t), slope = 4 * dip * (1 - 2 * t) / 380;
    const len = Math.hypot(1, slope);
    return [x, y, -slope / len, 1 / len];
  };
  const curve = (y0, dip) => `M 20 ${y0} Q 210 ${y0 + 2 * dip} 400 ${y0}`;
  const defs = node("defs", {});
  defs.append(node("path", { id: "q-path", d: curve(48, 24) }));
  svg.append(defs, node("path", { d: curve(8, 24), class: "q-rail" }), node("path", { d: curve(8, 24), class: "q-pulse" }));
  const shown = Math.min(count, 24), left = Math.ceil(shown / 2);
  for (let i = 0; i < shown; i += 1) {
    const side = i < left, k = side ? i : i - left, n = side ? left : shown - left;
    const t = side ? .1 + (n === 1 ? .15 : k * .3 / (n - 1)) : .6 + (n === 1 ? .15 : k * .3 / (n - 1));
    const [x, y, nx, ny] = at(t, 8, 24);
    const tick = node("line", { x1: x, y1: y, x2: x + nx * 9, y2: y + ny * 9, class: "q-tick" });
    tick.style.animationDelay = `${(i * .13).toFixed(2)}s`;
    svg.append(tick);
  }
  const reticle = node("g", { transform: "translate(210 32)" });
  reticle.append(node("circle", { r: 23, class: "q-ring2" }), node("circle", { r: 18, class: "q-ring1" }),
    node("circle", { r: 13, class: "q-core" }), node("text", { class: "q-count" }, String(count)));
  const label = node("text", { class: "q-label" });
  const words = `QUESTION${count === 1 ? "" : "S"} INCOMING`, path = node("textPath", { href: "#q-path", startOffset: "50%", "text-anchor": "middle" }, words);
  label.append(path);
  svg.append(reticle, label);
  $("questions-arc").replaceChildren(svg);
  $("questions-arc").setAttribute("aria-label", `BRAM has ${count} question${count === 1 ? "" : "s"} for you`);
  // The words come in scrambled, then settle, like a signal being decoded.
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const noise = "#%&@$*+=<>/\\01", started = performance.now();
  const step = (now) => {
    const done = Math.min(1, (now - started) / 900);
    path.textContent = [...words].map((c, i) => c === " " || i < done * words.length ? c : noise[Math.floor(Math.random() * noise.length)]).join("");
    if (done < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}

// Each way to answer, as a node: an icon and a short name. The full words stay for the classic look.
const ASK_NODES = {
  "ask-here": ["Type", '<rect x="3" y="6" width="18" height="12" rx="2"/><path d="M7 10h.01M11 10h.01M15 10h.01M7 14h10"/>'],
  "ask-voice": ["Out loud", '<path d="M4 12h.01M8 8v8M12 5v14M16 9v6M20 12h.01"/>'],
  "ask-telegram": ["Telegram", '<path d="M21 4 3 11l6 2.5L11.5 20l3.5-4.5L19.5 19z"/><path d="m9 13.5 12-9.5"/>'],
};
for (const [id, [short, icon]] of Object.entries(ASK_NODES)) {
  const button = $(id), full = button.textContent;
  const ico = element("span", undefined, "q-ico");
  ico.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true">${icon}</svg>`;
  button.replaceChildren(ico, element("span", full, "q-full"), element("span", short, "q-name q-short"));
  button.setAttribute("aria-label", full);
}

// Lines of light from the reticle to each node, drawn where the nodes are.
function questionTraces() {
  const card = $("questions-bar").querySelector(".q-card");
  const NS = "http://www.w3.org/2000/svg";
  let svg = card.querySelector(".q-traces");
  if (!svg) {
    svg = document.createElementNS(NS, "svg");
    svg.setAttribute("class", "q-traces");
    svg.setAttribute("aria-hidden", "true");
    card.prepend(svg);
  }
  const from = card.clientWidth / 2;
  svg.replaceChildren(...[...card.querySelectorAll("button")].filter((b) => !b.hidden).flatMap((button, i) => {
    // Where it sits, not where it is flying from: offsets ignore its transform.
    const x = button.offsetLeft + button.offsetWidth / 2, y = button.offsetTop - 4;
    button.style.setProperty("--from-x", `${from - x}px`);
    const d = `M ${from} 12 C ${from} ${y * .7}, ${x} ${y * .4}, ${x} ${y}`;
    return ["q-trace", "q-trace spark"].map((kind) => {
      const path = document.createElementNS(NS, "path");
      path.setAttribute("d", d);
      path.setAttribute("class", kind);
      path.style.animationDelay = `${i * .25}s`;
      return path;
    });
  }));
}

$("questions-arc").addEventListener("click", () => {
  const open = $("questions-bar").classList.toggle("open");
  if (open) questionTraces();
  $("questions-arc").setAttribute("aria-expanded", String(open));
});

async function startQuestions(via) {
  if (via === "voice") {
    player ??= new AudioContext();  // made by this press, so the browser lets it play
    player.resume();
  }
  const reply = await api("questions-start", { via });
  $("questions-bar").hidden = true;
  $("questions-bar").classList.remove("open");
  if (via === "telegram") return say("chat-message", reply.text, "good");
  bubble("assistant", reply.text);
  deck.say(reply.text);  // the brain screen shows it too
  questionsVoice = via === "voice" && reply.asking;
  if (questionsVoice) speakThenListen(reply.text);
  else $("chat-text").focus();
}

// Says it, then opens the microphone by itself for an answer; tap the microphone to finish.
async function speakThenListen(text) {
  try {
    await speak(text);
  } catch (error) {
    say("chat-message", error.message, "bad");
  }
  if (!questionsVoice || recording) return;
  talkStart($("talk"), "chat-message", (heard) => {
    $("chat-text").value = heard;
    $("chat-form").requestSubmit();
  });
  if (!recording) return;
  say("chat-message", "Listening for your answer. Tap the microphone when you're done.");
  clearTimeout(recording.timer);
  recording.timer = setTimeout(talkStop, 8000);
}

for (const [id, via] of [["ask-here", "page"], ["ask-voice", "voice"], ["ask-telegram", "telegram"]]) {
  $(id).addEventListener("click", () => busy($(id), "chat-message", () => startQuestions(via)));
}

$("questions").addEventListener("change", () => busy($("questions"), "questions-message", async () => {
  await api("questions", { on: $("questions").checked });
  await loadQuestions();
  return $("questions").checked ? "BRAM will ask when it has questions. They show on Home." : "BRAM won't ask questions.";
}));
$("questions-remind").addEventListener("change", () => busy($("questions-remind"), "questions-message", async () => {
  await api("questions", { remind: $("questions-remind").checked });
  await loadQuestions();
  return $("questions-remind").checked ? "BRAM will remind you in Telegram, once a day at most." : "No reminders.";
}));

async function loadChat() {
  const { messages } = await api("chat");
  $("chat-log").replaceChildren();
  $("chat-clear").hidden = true;
  for (const message of messages) bubble(message.role, message.text);
}

const TITLES = {
  leak: "Safety", smoke: "Safety", co: "Safety", gas: "Safety", heat: "Safety", hazard: "Safety",
  lock: "Locks and doors", opening: "Locks and doors", person: "People", motion: "Motion", light: "Lights",
  switch: "Switches and fans", fan: "Switches and fans", media: "Media", satellite: "Voice",
  climate: "Climate", temperature: "Climate", humidity: "Climate", appliance: "Appliances", valve: "Appliances", cooking: "Appliances", other: "Other",
};
const ORDER = ["Safety", "Locks and doors", "People", "Motion", "Climate", "Lights", "Switches and fans", "Media", "Voice", "Appliances", "Other"];

function arrange() {
  deck.update(world.groups.filter((group) => group.title !== "People"));
  // Readings the brain points out in turn, such as LIVING ROOM 74°.
  const readings = (world.devicesNow || []).filter((d) => ["temperature", "humidity"].includes(d.kind) && typeof d.values?.now === "number")
    .map((d) => ({ label: d.area || d.name, value: d.kind === "humidity" ? `${Math.round(d.values.now)}%` : `${Math.round(d.values.now)}°` }));
  deck.points(readings);
}

const PRINTER = { printing: "Printing", paused: "Paused", finished: "Finished", failed: "Failed", stopped: "Stopped", idle: "Idle", off: "Off", unknown: "Unknown", failing: "Integration failing" };
const RUNNING = ["cooling", "heating", "fan", "drying"];
const SAFETY = new Set(["leak", "smoke", "co", "gas", "heat", "hazard"]);
// A stove's parts: on while its own state says so. Its lamp, child lock, and Smart Control are
// not it cooking, and neither is a hot surface or the door.
const NOT_COOKING = /smart control|child lock|lamp|light|door|pan detected|hot surface|cloud|energy saving|sound|update|alarm|remote|wi-?fi|power$/i;
function cookingNow(devices) {
  const parts = devices.filter((d) => d.kind === "cooking");
  const on = parts.filter((d) => /^(sensor|binary_sensor)\./.test(d.id) && !NOT_COOKING.test(d.name)
    && /\b(on|active|running|run|cooking|baking|broiling|preheat\w*|heating|roasting|grilling|warming)\b/i.test(d.says || "")
    && !/\b(not running|off|idle|ready|finished|done|paused|stopped|standby|complete\w*|end)\b/i.test(d.says || ""));
  // Named for people: "Burner 3", "Cooktop", "Oven", not the whole device name each time.
  const words = parts.length ? parts.map((d) => d.name.split(" ")) : [];
  let shared = 0;
  while (words.length && words.every((w) => w[shared] && w[shared] === words[0][shared])) shared += 1;
  const name = (d) => d.name.split(" ").slice(shared).join(" ").replace(/ (state|machine state|running)$/i, "").replace(/^(Machine|Cavity|Running)$/i, "Oven") || d.name;
  // The oven: its mode and temperature, when its parts are shared.
  const oven = on.some((d) => /oven|cavity|machine/i.test(name(d)) || name(d) === "Oven");
  const mode = parts.find((d) => d.id.startsWith("select.") && /mode/i.test(d.name) && !/no operation/i.test(d.says || ""));
  const heat = parts.find((d) => d.id.startsWith("sensor.") && /temperature/i.test(d.name) && /\d/.test(d.says || ""));
  const ovenText = oven ? ["Oven", mode?.says, heat && heat.says.replace(/\.0\b/, "").replace(/\s+/g, "")].filter(Boolean).join(" ") : "";
  const burners = [...new Set(on.map(name))].filter((n) => n !== "Oven");
  return { parts, on: [...new Set(on.map(name))], oven: ovenText, burners, device: words.length ? words[0].slice(0, shared).join(" ") : "" };
}

// A row on one of the side screens: what, a value, and why underneath.
function row(text, value, kind = "", why = "", tip = false) {
  const line = element("div", undefined, `row ${kind}`);
  line.append(element("span", text), element("b", value));
  line.title = text;
  const out = [line];
  if (why) out.push(element("span", why, tip ? "why tip" : "why"));
  return out;
}

function bar(share, kind = "") {
  const box = element("div", undefined, `bar ${kind}`), fill = element("i");
  fill.style.width = `${Math.round(Math.max(0, Math.min(1, share)) * 100)}%`;
  box.append(fill);
  return box;
}

function meterRow(word, share, text) {
  const line = element("div", undefined, "meter"), track = element("i"), fill = element("em");
  fill.style.width = `${Math.round(Math.max(0, Math.min(1, share)) * 100)}%`;
  track.append(fill);
  line.append(element("span", word), track, element("b", text));
  return line;
}

// Which of the systems around the brain a device belongs to.
function systemOf(device) {
  if (SAFETY.has(device.kind)) return "Safety";
  if (device.kind === "person") return "People";
  if (device.kind === "lock" || device.kind === "opening") return "Security";
  if (device.kind === "climate") return "Climate";
  if (device.kind === "light") return "Lights";
  // A camera's own detections are seeing, at the back; other sensors are feeling what comes in.
  if (device.kind === "motion" && CAMERA_WORDS.test(`${device.name || ""} ${device.id || ""}`)) return "Cameras";
  return "Home Assistant";
}
const CAMERA_WORDS = /\b(?:person|people|animal|pet|dog|cat|vehicle|car|package|face|visitor|doorbell|cam(?:era)?)\b/i;

async function loadHouse() {
  const { homes, alerts, printers, rooms: occupancy } = await api("house");
  if (!world.plan) world.plan = await api("plan").catch(() => null);
  world.rooms = new Map(occupancy.map((room) => [room.room, room]));
  const groups = new Map(), urgent = [];
  let total = 0, unseen = 0;
  for (const home of homes) {
    for (const device of home.devices) {
      total += 1;
      if (device.state === "unknown") unseen += 1;
      if (device.state === "alert") urgent.push(device);
      const title = TITLES[device.kind] || "Other";
      if (!groups.has(title)) groups.set(title, []);
      const photo = device.picture ? `/api/picture?${new URLSearchParams({ home: home.id, id: device.id, v: device.picture })}` : "";
      groups.get(title).push({ ...device, photo, age: device.since && device.state !== "unknown" ? ago(device.since) : "" });
    }
  }
  const devices = [...groups.values()].flat();
  world.devicesNow = devices;
  for (const p of printers) {
    const before = (world.printersNow || []).find((x) => x.id === p.id);
    if (before && before.state !== p.state && p.state !== "unknown" && before.state !== "unknown")
      happen(`${p.name || "Printer"}: ${PRINTER[p.state] || p.state}`, p.state === "failed" ? "warn" : "", p.area || "", "Printers");
  }
  world.printersNow = printers;
  world.alertsNow = alerts;
  world.urgentNow = urgent;
  world.seen = [total - unseen, total];
  happenings(devices);
  world.groups = ORDER.filter((title) => groups.has(title)).map((title) => ({ title, devices: groups.get(title) }));
  arrange();
  world.devices = total;
  world.urgent = urgent.length;
  // The alert list for the classic look
  const rows = [...urgent.map((d) => [`${d.name}: ${d.says}`, "now", true]),
    ...alerts.map((alert) => [alert.text, ago(alert.created), Boolean(alert.safety)])];
  $("alert-count").textContent = rows.length ? String(rows.length) : "";
  $("alerts-panel").classList.toggle("red", rows.some(([, , bad]) => bad));
  $("open-alerts").replaceChildren(...(rows.length ? rows.map(([text, when, bad]) => {
    const line = element("li", undefined, bad ? "bad" : "");
    line.append(element("span", text), element("span", when, "note"));
    return line;
  }) : [element("li", "Nothing needs you", "note")]));
  showHouse(devices);
  showPrinters(printers);
}

// The house: each room from Home Assistant's areas, lit where someone moves, amber where something is open.
function showHouse(devices) {
  const areas = new Map();
  for (const d of devices) {
    if (!d.area) continue;
    const room = areas.get(d.area) || { name: d.area, lit: false, open: false, people: [] };
    if (d.kind === "opening" && d.state === "warn") room.open = true;
    areas.set(d.area, room);
  }
  for (const [name, seen] of world.rooms) {
    const room = areas.get(name) || { name, lit: false, open: false, people: [] };
    room.lit = seen.state === "occupied";
    room.people = seen.people;
    areas.set(name, room);
  }
  const rooms = [...areas.values()].sort((a, b) => a.name.localeCompare(b.name));
  $("house-pane").hidden = !rooms.length;
  deck.house(rooms, world.plan);
  const people = devices.filter((d) => d.kind === "person"), home = people.filter((d) => d.state === "on");
  const open = devices.filter((d) => d.kind === "opening" && d.state === "warn").length;
  $("house-count").textContent = [people.length && `${home.length} home`, `${open} open`].filter(Boolean).join(" · ");
}

// --- the floor plan: a picture of the house, and a box over each room ---

function planLink() {
  const link = element("a", world.plan?.picture ? "Change the floor plan" : "Draw my house", "more");
  link.href = "#floorplan";
  return link;
}

const planEdit = { rooms: {}, names: [], chosen: "", start: null };

async function loadPlanEditor() {
  const [plan, house] = await Promise.all([api("plan"), api("house")]);
  world.plan = plan;
  planEdit.rooms = { ...plan.rooms };
  const names = new Set(Object.keys(plan.rooms));
  for (const home of house.homes) for (const d of home.devices) if (d.area) names.add(d.area);
  for (const room of house.rooms) names.add(room.room);
  planEdit.names = [...names].sort((a, b) => a.localeCompare(b));
  if (!planEdit.names.includes(planEdit.chosen))
    planEdit.chosen = planEdit.names.find((name) => !planEdit.rooms[name]) || planEdit.names[0] || "";
  $("plan-remove").hidden = $("plan-draw-card").hidden = !plan.picture;
  $("plan-choose").textContent = plan.picture ? "Choose a new picture" : "Choose a picture";
  const src = plan.picture ? `/api/plan-picture?v=${plan.picture}` : "";
  if (src && $("plan-img").getAttribute("src") !== src) $("plan-img").src = src;
  drawPlanEditor();
}

function drawPlanEditor() {
  $("plan-rooms").replaceChildren(...(planEdit.names.length ? planEdit.names.map((name) => {
    const chip = element("button", planEdit.rooms[name] ? `✓ ${name}` : name, `chip${name === planEdit.chosen ? " on" : ""}`);
    chip.type = "button";
    chip.addEventListener("click", () => { planEdit.chosen = name; drawPlanEditor(); });
    return chip;
  }) : [element("p", "No rooms yet. Give your devices an area in Home Assistant, and they show here.", "note")]));
  $("plan-clear").hidden = !planEdit.rooms[planEdit.chosen];
  const area = $("plan-canvas");
  for (const old of area.querySelectorAll(".plan-box")) old.remove();
  for (const [name, [x, y, w, h]] of Object.entries(planEdit.rooms)) {
    const box = element("div", name, `plan-box${name === planEdit.chosen ? " on" : ""}`);
    Object.assign(box.style, { left: `${x * 100}%`, top: `${y * 100}%`, width: `${w * 100}%`, height: `${h * 100}%` });
    area.append(box);
  }
}

// Where a finger or the mouse is on the picture, as a share of it.
function planPoint(event) {
  const box = $("plan-img").getBoundingClientRect(), keep = (v) => Math.min(1, Math.max(0, v));
  return [keep((event.clientX - box.left) / box.width), keep((event.clientY - box.top) / box.height)];
}

$("plan-canvas").addEventListener("pointerdown", (event) => {
  if (!planEdit.chosen || event.button > 0) return;
  event.preventDefault();
  $("plan-canvas").setPointerCapture(event.pointerId);
  planEdit.start = { at: planPoint(event), before: planEdit.rooms[planEdit.chosen] };
});
$("plan-canvas").addEventListener("pointermove", (event) => {
  if (!planEdit.start) return;
  const [x0, y0] = planEdit.start.at, [x1, y1] = planPoint(event);
  const round = (v) => Math.round(v * 10000) / 10000;
  planEdit.rooms[planEdit.chosen] = [round(Math.min(x0, x1)), round(Math.min(y0, y1)), round(Math.abs(x1 - x0)), round(Math.abs(y1 - y0))];
  drawPlanEditor();
});
for (const end of ["pointerup", "pointercancel"]) {
  $("plan-canvas").addEventListener(end, () => {
    if (!planEdit.start) return;
    const box = planEdit.rooms[planEdit.chosen];
    // A tap or a slip is not a box: the room keeps the one it had.
    if (!box || box[2] < 0.02 || box[3] < 0.02) {
      if (planEdit.start.before) planEdit.rooms[planEdit.chosen] = planEdit.start.before;
      else delete planEdit.rooms[planEdit.chosen];
    } else {
      say("plan-save-message", `${planEdit.chosen} drawn. Save to keep it.`);
    }
    planEdit.start = null;
    drawPlanEditor();
  });
}

// A phone photo can be huge: made smaller here, on a white page, before it is sent.
async function planPicture(file) {
  let bitmap;
  try {
    bitmap = await createImageBitmap(file);
  } catch {
    throw new Error("That is not a picture BRAM can use. Use a JPEG, PNG, or WebP");
  }
  const scale = Math.min(1, 2000 / Math.max(bitmap.width, bitmap.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.max(1, Math.round(bitmap.width * scale));
  canvas.height = Math.max(1, Math.round(bitmap.height * scale));
  const g = canvas.getContext("2d");
  g.fillStyle = "#fff";
  g.fillRect(0, 0, canvas.width, canvas.height);
  g.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
  return new Promise((resolve, reject) => canvas.toBlob(
    (blob) => (blob ? resolve(blob) : reject(new Error("That picture could not be read"))), "image/jpeg", 0.9));
}

$("plan-choose").addEventListener("click", () => $("plan-file").click());
$("plan-file").addEventListener("change", () => busy($("plan-choose"), "plan-message", async () => {
  const file = $("plan-file").files[0];
  if (!file) return "";
  const blob = await planPicture(file);
  let response, data;
  try {
    response = await fetch("/api/plan-picture", { method: "POST", body: blob });
    data = await response.json();
  } catch {
    throw new Error("The BRAM Server did not answer");
  }
  if (response.status === 401) show("login");
  if (!response.ok) throw new Error(data.error || "Something went wrong");
  $("plan-file").value = "";
  await loadPlanEditor();
  return Object.keys(data.rooms).length ? "New picture saved. Your rooms are kept: check they still line up." : "Saved. Now draw your rooms below.";
}));
onClick("plan-save", "plan-save-message", async () => {
  await api("plan", { rooms: planEdit.rooms });
  await loadPlanEditor();
  return "Saved. Your rooms light up on Home.";
});
onClick("plan-clear", "plan-save-message", async () => {
  delete planEdit.rooms[planEdit.chosen];
  drawPlanEditor();
  return "Box removed. Save to keep it that way.";
});
onClick("plan-remove", "plan-message", async () => {
  await api("plan-remove", {});
  $("plan-img").removeAttribute("src");
  await loadPlanEditor();
  return "Removed. Home shows the room tiles again.";
});

function setLook(look) {
  const command = look !== "classic";
  document.body.classList.toggle("command", command);
  // One chat and one alert list, moved to where the look wants them.
  if (command) {
    $("slot-chat").append($("chat-form"), $("aloud-box"));
    $("slot-message").append($("chat-message"));
    $("thought").append($("questions-bar"));  // BRAM's questions, under the brain
    $("slot-start").append($("start"));
  } else {
    $("chat-log").after($("chat-form"), $("aloud-box"), $("chat-message"));
    $("chat-log").before($("questions-bar"));
    $("hero").after($("alerts-panel"), $("chat"), $("start"));
  }
  for (const chip of document.querySelectorAll("#looks button")) chip.classList.toggle("on", chip.dataset.look === (command ? "command" : "classic"));
  deck.draw();
}

function setHue(hue) {
  document.body.dataset.hue = hue;
  for (const chip of document.querySelectorAll("#hues button")) chip.classList.toggle("on", chip.dataset.hue === hue);
  deck.colors();
  deck.draw();
}

function tick() {
  const now = new Date();
  $("clock").textContent = now.toLocaleString([], { weekday: "short", month: "short", day: "numeric", hour: "numeric", minute: "2-digit" });
  $("day-name").textContent = now.toLocaleDateString([], { weekday: "long" });
  $("day-num").textContent = String(now.getDate());
  $("day-month").textContent = now.toLocaleDateString([], { month: "short" });
  $("time-now").textContent = now.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", hour12: false });
  $("time-sec").textContent = `:${String(now.getSeconds()).padStart(2, "0")}`;
  // Countdowns move every second, between visits to the server.
  for (const node of document.querySelectorAll("[data-due]")) node.textContent = countdown(Number(node.dataset.due) - Date.now() / 1000);
}

function countdown(seconds) {
  if (seconds <= 0) return "now";
  const h = Math.floor(seconds / 3600), m = Math.floor(seconds % 3600 / 60), s = Math.floor(seconds % 60);
  return h ? `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}` : `${m}:${String(s).padStart(2, "0")}`;
}

function days() {
  const today = new Date(), list = [];
  for (let d = -10; d <= 10; d += 1) {
    const day = new Date(today);
    day.setDate(today.getDate() + d);
    list.push(element("span", String(day.getDate()).padStart(2, "0"), d === 0 ? "today" : ""));
  }
  $("hud-days").replaceChildren(...list);
}

// --- what BRAM is doing ---

const seen = { states: null, decisions: new Set(), watching: new Set(), said: "", cameras: new Set(), camerasReady: false, needs: null, spot: 0 };

// Alerts open as windows over the brain. Red ones stay until closed; others close by themselves.
function popUp(key, kind, title, text, detail = "", link = null, picture = "", acts = null) {
  const box = $("hud-alerts");
  if (!box || $("deck").hidden || box.querySelector(`[data-key="${CSS.escape(key)}"]`)) return;
  // Too many: the oldest goes, but never one you are using.
  while (box.children.length >= 3) {
    const old = [...box.children].find((w) => !w.dataset.held);
    if (!old) break;
    old.remove();
  }
  const win = element("section", undefined, `window ${kind}`), frame = element("div", undefined, "frame"), bar = element("div", undefined, "bar"), body = element("div", undefined, "body");
  win.dataset.key = key;
  win.setAttribute("role", kind === "bad" ? "alert" : "status");
  // Touched, clicked, or typed in: it stays until you close it.
  for (const name of ["pointerdown", "focusin", "keydown"]) win.addEventListener(name, () => { win.dataset.held = "1"; });
  const close = element("button", "×");
  close.type = "button";
  close.setAttribute("aria-label", "Close");
  close.addEventListener("click", () => closePop(key));
  const label = element("span", title);
  label.title = "Open";
  label.addEventListener("click", () => unfold(win));
  bar.append(label, element("small", new Date().toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })), close);
  if (picture) {
    const shot = element("div", undefined, "shot"), img = element("img");
    img.src = picture;
    img.alt = text;
    img.addEventListener("error", () => shot.remove());  // no picture yet: just the words
    shot.append(img);
    body.append(shot);
  }
  body.append(element("b", text));
  if (detail) body.append(element("small", detail));
  const row = acts || element("div", undefined, "acts");
  if (link) {
    const a = element("a", link.label);
    a.href = link.href;
    a.addEventListener("click", () => closePop(key));
    row.append(a);
  }
  if (row.children.length) body.append(row);
  frame.append(element("i", undefined, "ticks"), bar, body);
  win.append(frame, element("i", undefined, "wire"));
  box.append(win);
  unfold(win);
  const system = { camera: "Cameras", monitor: "Monitors", "monitor-back": "Monitors", house: "Home Assistant", "house-back": "Home Assistant" }[key.split(":")[0]] || "";
  deck.pulse(system, kind === "bad" ? "bad" : kind === "warn" ? "warn" : "main");
  if (kind !== "bad") setTimeout(() => { if (!win.dataset.held) closePop(key); }, kind === "warn" ? 30000 : 15000);
}

// One window open at a time; the others fold to their title bar.
function unfold(win) {
  for (const other of $("hud-alerts").children) other.classList.toggle("folded", other !== win && !other.dataset.held);  // never the one you are using
}

function closePop(key) {
  const win = $("hud-alerts")?.querySelector(`[data-key="${CSS.escape(key)}"]`);
  if (!win || win.classList.contains("going")) return;
  win.classList.add("going");
  setTimeout(() => win.remove(), 800);
}
const DID = { sent: "Told your phone", "not sent": "Could not send", held: "Held back", acked: "Acknowledged", stopped: "You stopped", snoozed: "Snoozed" };

const SPOTS = [[34, 17], [66, 17], [34, 61], [66, 61]];

// Something happened: a card comes, stays a moment, and goes, and a pulse runs from that system into the brain.
function happen(text, kind = "", detail = "", system = "") {
  const box = $("hud-events");
  if (!box || $("deck").hidden) return;
  while (box.children.length >= 4) box.firstChild.remove();
  // Four places around the brain, taken in turn, so cards never land on each other.
  const card = element("div", undefined, `event ${kind}`), [x, y] = SPOTS[seen.spot++ % SPOTS.length];
  for (const other of box.children) if (other.dataset.spot === `${x},${y}`) other.remove();
  card.dataset.spot = `${x},${y}`;
  card.style.setProperty("--x", `${x}%`);
  card.style.setProperty("--y", `${y}%`);
  const frame = element("div", undefined, "frame");
  frame.append(element("small", detail || "BRAM"), element("b", text));
  card.append(frame);
  box.append(card);
  deck.pulse(system, kind === "bad" ? "bad" : kind === "warn" ? "warn" : "main");
  setTimeout(() => card.classList.add("going"), 9000);
  setTimeout(() => card.remove(), 10500);
}

// The room is on the card's tab, so the words do not say it again: under MASTER BEDROOM,
// "Master Bedroom motion: motion detected" is "Motion detected", and a bed lamp is "Bed lamp: on".
function cardText(device) {
  const area = (device.area || "").toLowerCase();
  let rest = device.name;
  if (area && rest.toLowerCase().startsWith(area)) rest = rest.slice(area.length).trim();
  const says = device.says || "";
  const text = !rest || says.toLowerCase().includes(rest.toLowerCase()) ? says : `${rest}: ${says}`;
  return text.charAt(0).toUpperCase() + text.slice(1);
}

function happenings(devices) {
  const now = new Map(devices.map((d) => [d.id, d]));
  if (seen.states) {
    for (const [id, device] of now) {
      const before = seen.states.get(id);
      if (!before || before.says === device.says || device.state === "unknown" || before.state === "unknown") continue;
      // Readings drift all day; those are for the charts, not for cards. Motion ending is
      // not news either: only motion starting gets a card.
      if (["temperature", "humidity", "other"].includes(device.kind)) continue;
      if (device.kind === "motion" && /^(no motion|clear|not detected|no presence)/i.test(device.says)) continue;
      const kind = device.state === "alert" ? "bad" : device.state === "warn" ? "warn" : "";
      happen(cardText(device), kind, device.area || "", systemOf(device));
    }
  }
  seen.states = new Map([...now].map(([id, d]) => [id, { says: d.says, state: d.state }]));
}

const WHY = { rule: "I tell you when the time is up.", night: "Until night ends, I tell you about any lock left unlocked.", problem: "It is a problem if it lasts." };

function showWatching(brain) {
  const printers = world.printersNow || [];
  // Night shows only while it is night; an older Home Assistant sends a countdown to it.
  brain = { ...brain, watching: brain.watching.filter((item) => item.kind !== "night" || !item.due) };
  $("watch-count").textContent = brain.watching.length ? String(brain.watching.length) : "";
  $("hud-watch").replaceChildren(...(brain.watching.length ? brain.watching.flatMap((item) => {
    const key = `${item.kind}:${item.text}`, fresh = seen.watching.size && !seen.watching.has(key);
    const [line] = row(item.text, item.told ? "told" : item.due ? countdown(item.due - brain.now) : "", `${item.kind === "rule" && !item.told ? "warn" : ""}${fresh ? " new" : ""}`);
    if (item.due && !item.told) line.lastChild.dataset.due = String(item.due);
    const out = [line];
    if (item.due && item.since) out.push(bar((brain.now - item.since) / Math.max(1, item.due - item.since), item.kind === "printer" ? "printer" : ""));
    let why = item.told ? "I told you. Watching until it ends." : WHY[item.kind] || "";
    if (item.kind === "printer") {
      const p = printers.find((x) => item.text.startsWith(`${x.name}:`));
      const heat = p && "nozzle" in p ? `Nozzle ${p.nozzle}${p.nozzle_target ? `/${p.nozzle_target}` : ""}${p.unit || ""}` : "";
      why = [p && "progress" in p && `${p.progress}% done`, heat, "I tell you when it finishes"].filter(Boolean).join(" · ") + ".";
    }
    out.push(element("span", why, "why"));
    return out;
  }) : [element("p", "Nothing counting down. All quiet.", "quiet")]));
  for (const item of brain.watching) {
    const key = `${item.kind}:${item.text}`;
    if (seen.watching.size && !seen.watching.has(key)) happen(`Watching: ${item.text}`, "", item.due ? `due in ${countdown(item.due - brain.now)}` : "", item.kind === "printer" ? "Printers" : "Security");
    seen.watching.add(key);
  }
}

function showDid(brain) {
  const first = !seen.decisions.size;
  $("did-count").textContent = brain.sent_today ? `${brain.sent_today} sent today` : "Today";
  $("hud-did").replaceChildren(...(brain.decisions.length ? brain.decisions.flatMap((d) => {
    const fresh = !first && !seen.decisions.has(`${d.at}:${d.what}`);
    const when = new Date(d.at * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", hour12: false });
    return row(`${DID[d.what] || d.what}: ${d.about}`, when, `${d.what === "held" || d.what === "not sent" ? "warn" : ""}${fresh ? " new" : ""}`,
      d.what === "held" || d.what === "not sent" ? d.text : "");
  }) : [element("p", "Nothing to tell you yet today.", "quiet")]));
  for (const d of brain.decisions) {
    const key = `${d.at}:${d.what}`;
    if (!first && !seen.decisions.has(key)) happen(DID[d.what] || d.what, d.what === "held" ? "warn" : "", d.about, "Messages");
    seen.decisions.add(key);
  }
}

// What you can do about a finding from Home: read its story, or hide it from the list.
function needActs(need) {
  const box = element("div", undefined, "acts"), story = element("a", "Story"), hide = element("button", "Hide");
  story.href = need.key ? `#finding=${encodeURIComponent(need.key)}` : "#findings";
  hide.type = "button";
  hide.title = "Off this list until it happens again. It does not change what is sent to your phone.";
  hide.addEventListener("click", async () => {
    hide.disabled = true;
    try {
      await api("finding-ignore", { id: need.id, on: true });
      await loadBrain();
    } catch (error) {
      hide.disabled = false;
      hide.textContent = error.message;
    }
  });
  box.append(story, ...pressButtons(need, loadBrain), hide);
  return box;
}

// The same Stop these and Less often the phone was given. Home Assistant checks each press.
const PRESS_TIP = { "Acknowledge": "Stops the reminders for this alert, as on your phone.", "Stop these": "No more messages like this. Undo in Home Assistant with the BRAM button Allow stopped messages.", "Less often": "At most once a day from now on." };
function pressButtons(item, reload) {
  return (item.buttons || []).map((offered) => {
    const button = element("button", offered.title, "quiet small");
    button.type = "button";
    button.title = PRESS_TIP[offered.title] || "";
    button.addEventListener("click", async () => {
      button.disabled = true;
      try {
        await api("press", { id: item.id, action: offered.action });
        await reload();
      } catch (error) {
        button.disabled = false;
        button.textContent = error.message;
      }
    });
    return button;
  });
}

// Printers only while they print, or when one has a problem.
function showPrinters(list) {
  const shown = list.filter((p) => ["printing", "paused"].includes(p.state));
  $("printers-pane").hidden = !shown.length;
  $("printers-count").textContent = shown.length > 1 ? String(shown.length) : "";
  $("hud-printers").replaceChildren(...shown.map((p) => {
    const box = element("div", undefined, `printer ${p.problem ? "problem" : p.state}`);
    const head = element("div", undefined, "row");
    head.append(element("span", p.name || "Printer"), element("em", PRINTER[p.state] || p.state));
    box.append(head);
    if ("progress" in p) {
      box.append(...row(p.file || "Print", `${p.progress}%`, "", "left" in p ? `${lasted(p.left)} left` : ""));
      box.append(bar(p.progress / 100, "printer"));
    } else if (p.file) {
      box.append(element("span", p.file, "why"));
    }
    for (const [key, word] of [["nozzle", "Nozzle"], ["nozzle2", "Left nozzle"], ["bed", "Bed"], ["chamber", "Chamber"]]) {
      if (!(key in p)) continue;
      const target = p[`${key}_target`];
      box.append(meterRow(word, target ? p[key] / target : Math.min(1, p[key] / 300), `${p[key]}${target ? `/${target}` : ""}${p.unit || ""}`));
    }
    if (p.problem) box.append(element("span", p.problem_text ? `Problem: ${p.problem_text}` : "It reports a problem.", "why tip"));
    if (p.state === "failing") box.append(element("span", "Its integration cannot start in Home Assistant.", "why tip"));
    return box;
  }));
}

function showNeeds(brain) {
  const rows = [
    ...(world.urgentNow || []).map((d) => row(`${d.name}: ${d.says}`, "now", "bad", d.area ? `In ${d.area}. Home Assistant has messaged your phones if you set that up.` : "", true)),
    ...(world.alertsNow || []).map((a) => row(a.text, ago(a.created), a.safety ? "bad" : "warn")),
    ...brain.needs.map((n) => [...row(n.text, n.times > 1 ? `${n.times} times` : ago(n.first), n.severity === "high" ? "bad" : "warn",
      `${n.cause ? `Likely: ${n.cause} ` : ""}${n.times === 1 ? "Since" : "First"} ${ago(n.first)}${n.told ? ". I told you" : ""}.${n.routine ? ` Listed, not popped up: ${n.routine}` : ""}`, true), needActs(n)]),
  ];
  $("needs-pane").hidden = !rows.length;
  const urgent = world.urgentNow || [], alerts = world.alertsNow || [];
  const keys = new Map([
    ...urgent.map((d) => [`urgent:${d.id}`, ["bad", d.area ? `${d.area} · alert` : "Alert", `${d.name}: ${d.says}`, "Home Assistant has messaged your phones if you set that up.", null]]),
    ...alerts.map((a) => [`alert:${a.text}`, [a.safety ? "bad" : "warn", a.safety ? "Safety" : "Needs you", a.text, ago(a.created), null]]),
    ...brain.needs.map((n) => [`need:${n.id}`, [n.severity === "high" ? "bad" : "warn", FROM[n.source] || "Needs you", n.text, [n.cause && `Likely: ${n.cause}`, n.told ? "I told your phone." : ""].filter(Boolean).join(" "), needActs(n), n.routine]]),
  ]);
  if (seen.needs) {
    for (const [key, [kind, title, text, detail, acts, routine]] of keys) {
      // What BRAM learned is routine stays in the list, without a window.
      if (!seen.needs.has(key) && !routine) popUp(key, kind, title, text, detail, null, "", acts);
    }
    for (const key of seen.needs) if (!keys.has(key)) closePop(key);
  }
  seen.needs = new Set(keys.keys());
  const down = (world.monitors || []).some((m) => m.up === false);
  const lost = world.houses.some((h) => !h.connected);
  deck.alert(lost || urgent.length || alerts.some((a) => a.safety) || brain.needs.some((n) => n.severity === "high") ? "bad"
    : alerts.length || brain.needs.length || down ? "warn" : "");
  $("needs-count").textContent = String((world.urgentNow || []).length + (world.alertsNow || []).length + brain.needs.length);
  $("hud-needs").replaceChildren(...rows.flat());
}

let thinkingAlone = false;  // BRAM thinking by itself, not answering you
function showNoticed(brain) {
  const notes = [];
  // What BRAM thought by itself: the newest two, each marked when it is a guess.
  for (const thought of (brain.thoughts || []).slice(0, 2)) notes.push(["Thinking", thought.text + (thought.kind === "guess" ? " (a guess)" : "")]);
  const busy = Boolean(brain.thinking?.busy) && !document.body.classList.contains("thinking");
  if (busy !== thinkingAlone) { thinkingAlone = busy; deck.think(busy); }
  for (const text of brain.unusual || []) notes.push(["Unusual", text]);
  for (const text of brain.harder || []) notes.push(["Working harder", text]);
  for (const c of brain.compare || []) {
    if (Math.abs(c.apart) < 1.5) continue;
    notes.push(["Climate", `In ${c.area}, ${c.sensor} reads ${Math.abs(c.apart)}${c.unit} ${c.apart > 0 ? "warmer" : "cooler"} than ${c.climate} on average this week.`]);
  }
  if (brain.nights < 14) {
    // the main reason nights did not count, so a stuck count explains itself
    const why = brain.nights_why || {}, busy = (why.ignored || []).length;
    const parts = [];
    if (why.no_quiet) parts.push(`${why.no_quiet} night${why.no_quiet === 1 ? " was" : "s were"} never quiet for 3 hours`);
    if (why.unwatched) parts.push(`${why.unwatched} night${why.unwatched === 1 ? " was" : "s were"} not fully recorded`);
    if (busy) parts.push(`${busy} busy sensor${busy === 1 ? " is" : "s are"} left out`);
    const reason = parts.length ? ` ${parts.join("; ")}. Tap here for details.` : " Then I know when the house goes quiet.";
    notes.push(["Nights", `${brain.nights} of 14 nights learned.${reason}`, "Learning"]);
  }
  const [seenNow, total] = world.seen || [0, 0];
  if (total && total - seenNow) notes.push(["Sensors", `${total - seenNow} of ${total} things are not reporting a state right now.`]);
  $("noticed-pane").hidden = !notes.length;
  $("hud-noticed").replaceChildren(...notes.slice(0, 4).map(([what, text, opens]) => {
    const line = element("span", undefined, "why");
    line.append(element("b", what), ` ${text}`);
    if (opens) {  // tap the line itself for the details
      line.classList.add("opens");
      line.tabIndex = 0;
      line.setAttribute("role", "button");
      line.onclick = () => openFocus(opens);
      line.onkeydown = (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); openFocus(opens); } };
    }
    return line;
  }));
}

function showClimate(brain) {
  const inside = brain.series.map((s) => s.inside), outside = brain.series.map((s) => s.outside);
  // What the weather says, only when the yard's own sensors give out: its own ring and line.
  const said = brain.series.map((s) => s.weather ?? null);
  const places = (brain.places || []).slice(0, 2), hues = ["violet", "pink"];
  const placeLines = places.map((p) => brain.series.map((s) => s.places?.[p.name] ?? null));
  const known = [...inside, ...outside, ...said, ...placeLines.flat()].filter((v) => v !== null && v !== undefined);
  $("climate-pane").hidden = brain.history && !known.length && !brain.climate.length;
  $("climate-start").hidden = brain.history;
  if ($("climate-pane").hidden) return;
  const last = (list) => [...list].reverse().find((v) => v !== null && v !== undefined);
  const out = last(outside), inn = last(inside), weather = last(said);
  // One dial: out on the outside ring, the house, then an outbuilding such as the shed. The
  // house in the middle, the others beside it in their rings' colors.
  deck.weather(out ?? null, [[out ?? null, "warn"], ...(weather === undefined ? [] : [[weather, "green"]]),
    [inn ?? null, "sky"], ...places.map((p, i) => [p.value, hues[i]])]);
  $("temp-in").textContent = inn === undefined ? "--" : `${Math.round(inn)}°`;
  const side = [[out, "Out", "var(--hud-warn)"], ...places.map((p, i) => [p.value, p.name, ["#b88cff", "#ff7ad9"][i]])]
    .filter(([v]) => v !== undefined && v !== null).map(([v, name, hue]) => {
      const tag = element("i", `${name} ${Math.round(v)}°`);
      tag.style.color = hue;
      return tag;
    });
  $("temp-side").replaceChildren(...side);
  $("climate-now").textContent = [out !== undefined && `${out}° out`, inn !== undefined && `${inn}° in`].filter(Boolean).join(" · ");
  const NS = "http://www.w3.org/2000/svg", svg = document.createElementNS(NS, "svg");
  svg.setAttribute("viewBox", "0 0 300 46");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("preserveAspectRatio", "none");
  const low = Math.min(...known) - 1, high = Math.max(...known) + 1;
  for (const [values, kind] of [[outside, "outside"], [said, "said"], [inside, "inside"],
    ...placeLines.map((values, i) => [values, `place${i}`])]) {
    const points = values.map((v, i) => v === null ? null : `${(i / Math.max(1, values.length - 1)) * 300},${46 - ((v - low) / (high - low || 1)) * 42 - 2}`).filter(Boolean);
    if (points.length < 2) continue;
    const path = document.createElementNS(NS, "polyline");
    path.setAttribute("points", points.join(" "));
    path.setAttribute("class", kind);
    svg.append(path);
  }
  const running = (world.devicesNow || []).filter((d) => d.kind === "climate" && RUNNING.includes(d.values?.action));
  const rows = brain.climate.slice(0, 4).flatMap((day) => {
    const ran = Object.values(day.seconds).reduce((x, y) => x + y, 0);
    const now = running.find((d) => d.name === day.name);
    return row(day.name, now ? `${now.values.action} · ${lasted(ran)}` : ran ? lasted(ran) : "idle", now ? "" : "off");
  });
  $("hud-climate").replaceChildren(...(known.length > 1 ? [svg] : []), ...rows);
  const total = brain.climate.reduce((sum, day) => sum + Object.values(day.seconds).reduce((x, y) => x + y, 0), 0);
  $("climate-why").textContent = known.length ? `Last 24 hours: inside solid, outside dashed.${total ? ` Ran ${lasted(total)} in all today.` : ""}${out === undefined ? " For outside, share a temperature sensor in your yard, or a weather entity, under What BRAM can see in Home Assistant." : ""}` : brain.history ? "Nothing recorded in the last 24 hours yet." : "History is off, so BRAM cannot show the day.";
}

// The system screen and the systems around the brain, from what is real.
function showSystems(brain) {
  const devices = world.devicesNow || [], printers = world.printersNow || [];
  const links = [...world.houses.map((house) => [house.name, house.connected]), ...world.monitors.map((item) => [item.name, item.up])];
  const up = links.filter(([, good]) => good).length, checking = links.filter(([, good]) => good === null).length;
  $("links-count").textContent = links.length ? `${up} of ${links.length} linked${checking ? `, ${checking} checking` : ""}` : "";
  $("hud-systems").replaceChildren(...links.map(([name, good]) => {
    const tag = element("span");
    tag.append(element("i", undefined, good === null ? "dot checking" : good ? "dot" : "dot down"), name);
    return tag;
  }));
  const down = links.find(([, good]) => good === false);
  $("links-why").textContent = down ? `${down[0]} is not answering. What it tells me is paused until it does.` : brain.model ? `Thinking with ${brain.model}, on your own network.` : "Choose a brain under Settings.";
  const [seenNow, total] = world.seen || [0, 0];
  const shut = devices.filter((d) => d.kind === "lock" || d.kind === "opening"), secure = shut.filter((d) => d.state === "off").length;
  $("hud-meters").replaceChildren(
    meterRow("Seeing", total ? seenNow / total : 0, `${seenNow}/${total}`),
    ...(shut.length ? [meterRow("Secured", secure / shut.length, `${secure}/${shut.length}`)] : []),
    meterRow("Learned", brain.nights / 14, `${Math.min(brain.nights, 14)}/14`),
    meterRow("Told you", Math.min(1, brain.sent_today / 20), String(brain.sent_today)));
  const people = devices.filter((d) => d.kind === "person"), home = people.filter((d) => d.state === "on");
  const cool = devices.filter((d) => d.kind === "climate" && d.state !== "unknown"), busy = cool.filter((d) => RUNNING.includes(d.values?.action));
  const safety = devices.filter((d) => SAFETY.has(d.kind)), alarm = safety.filter((d) => d.state === "alert");
  const lights = devices.filter((d) => d.kind === "light"), lit = lights.filter((d) => d.state === "on");
  const open = shut.length - secure;
  const list = [];
  list.push({ name: "Home Assistant", value: world.houses.every((h) => h.connected) && world.houses.length ? "linked" : "not linked", hot: world.houses.every((h) => h.connected) ? "" : "bad" });
  if (people.length) list.push({ name: "People", value: `${home.length} of ${people.length} home`, hot: "" });
  if (shut.length) list.push({ name: "Security", value: open ? `${open} open` : "all shut", hot: open ? "warn" : "" });
  if (safety.length) list.push({ name: "Safety", value: alarm.length ? `${alarm.length} alarm` : "all clear", hot: alarm.length ? "bad" : "" });
  if (cool.length) list.push({ name: "Climate", value: `${busy.length} running`, hot: "", on: busy.length > 0 });
  if (lights.length) list.push({ name: "Lights", value: `${lit.length} on`, hot: "", on: lit.length > 0 });
  if (printers.length) {
    const printing = printers.filter((p) => p.state === "printing"), wrong = printers.find((p) => p.state === "failing" || p.problem);
    // Amber says why: which printer, and what it reports.
    const why = wrong && `${wrong.name || "Printer"}: ${wrong.state === "failing" ? "integration failing" : wrong.problem_text || "problem"}`;
    list.push({ name: "Printers", value: why ? (why.length > 28 ? why.slice(0, 27) + "…" : why) : printing.length ? `${printing[0].progress ?? "--"}%` : PRINTER[printers[0].state] || "idle", hot: wrong ? "warn" : "", on: printing.length > 0 });
  }
  const kitchen = cookingNow(devices);
  if (kitchen.parts.length) {
    const said = [kitchen.oven, kitchen.burners.length ? `${kitchen.burners.slice(0, 2).join(", ")} on` : ""].filter(Boolean).join(" · ");
    list.push({ name: "Stove", value: said || "off", hot: "", on: kitchen.on.length > 0 });
  }
  if (world.monitors.length) {
    const upNow = world.monitors.filter((m) => m.up).length, down = world.monitors.filter((m) => m.up === false);
    const checking = world.monitors.some((m) => m.up === null);
    list.push({ name: "Monitors", value: down.length ? `${down[0].name} down` : checking ? "checking" : `${upNow} of ${world.monitors.length} up`, hot: down.length ? "bad" : "" });
  }
  const router = world.router;
  if (router?.url) list.push({ name: "Router", value: router.connected ? `${router.devices} devices` : "not answering", hot: router.connected ? (router.update ? "warn" : "") : "bad" });
  const cams = (world.cameraView?.cameras || []).filter((c) => c.on);
  if (cams.length) {
    const blind = cams.filter((c) => c.offline);
    // Seeing something now: a detection in the last two minutes.
    const looking = cams.some((c) => c.last && Date.now() / 1000 - c.last.start < 120);
    list.push({ name: "Cameras", value: blind.length ? `${cameraName(blind[0].name)}: no picture` : `${cams.length} watching`, hot: blind.length ? "warn" : "", on: looking });
  }
  list.push({ name: "Model", value: brain.model ? brain.model.split(":")[0].slice(0, 16) : "none", hot: brain.model ? "" : "warn" });
  list.push({ name: "Messages", value: `${brain.sent_today} today`, hot: "", on: (brain.decisions || []).some((d) => d.what === "sent" && brain.now - d.at < 120) });
  list.push({ name: "Learning", value: `${Math.min(brain.nights, 14)} of 14 nights`, hot: "" });
  deck.orbit(list);
}

async function loadBrain() {
  const brain = await api("brain");
  world.brain = brain;
  showWatching(brain);
  showDid(brain);
  showNeeds(brain);
  showClimate(brain);
  showNoticed(brain);
  showSystems(brain);
  showFocus();
}

async function loadHome() {
  let problem = "";
  try {
    await Promise.all([loadStatus(), loadMonitors(), loadSettings(), loadLatest(), loadHouse(), loadCameras(), loadRouter()]);
    await loadBrain();
  } catch (error) {
    problem = error.message;
  }
  headline(problem);
  // BRAM says it when it changes, not every few seconds.
  const offline = world.houses.filter((h) => !h.connected);
  const since = offline.length && seen.downSince?.[offline[0].id] ? ` since ${new Date(seen.downSince[offline[0].id]).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })}` : "";
  const words = offline.length && !problem && !world.urgent
    ? `${offline.length === 1 && world.houses.length === 1 ? "Home Assistant" : offline.map((h) => h.name).join(", ")} isn't answering${since}. I can't see your home until it's back.`
    : `${$("headline").textContent}. ${problem || world.urgent ? $("detail").textContent : world.devices ? `Watching ${world.devices} things.` : "Nothing is shared yet. In Home Assistant: BRAM, Configure, Recommended setup."}`;
  if (words !== seen.said && !document.body.classList.contains("thinking")) {
    seen.said = words;
    $("thought-facts").textContent = "";
    deck.say(words);
  }
}

// --- a closer look: click a system on the orbit, or a screen, and its detail opens over the brain ---

let focused = "";
const STATE_KIND = { warn: "warn", alert: "bad", unknown: "off" };

function deviceRows(list, empty) {
  if (!list.length) return [element("p", empty, "quiet")];
  const order = { alert: 0, warn: 1, on: 2, off: 3, unknown: 4 };
  return [...list].sort((a, b) => (order[a.state] ?? 5) - (order[b.state] ?? 5) || a.name.localeCompare(b.name))
    .flatMap((d) => row(d.name, d.says || d.state, STATE_KIND[d.state] || "", [d.area, d.age && `for ${d.age}`].filter(Boolean).join(" · ")));
}

const FOCUS = {
  People: (devices) => ["Who is home, and where.", deviceRows(devices.filter((d) => d.kind === "person"), "No people shared.")],
  Security: (devices) => ["Every lock, door, and window shared with BRAM. Open and unlocked first.", deviceRows(devices.filter((d) => d.kind === "lock" || d.kind === "opening"), "No locks or doors shared.")],
  Safety: (devices) => ["Leak, smoke, CO, gas, and heat sensors. These alert straight from Home Assistant.", deviceRows(devices.filter((d) => SAFETY.has(d.kind)), "No safety sensors shared.")],
  Lights: (devices) => ["Lights that are on come first.", deviceRows(devices.filter((d) => d.kind === "light"), "No lights shared.")],
  House: (devices) => ["Each room and what is in it.", [planLink(), ...[...new Set(devices.map((d) => d.area).filter(Boolean))].sort().flatMap((area) => {
    const here = devices.filter((d) => d.area === area), seen = world.rooms.get(area);
    const head = element("h3", area);
    const busy = [seen?.state === "occupied" && "someone there", ...here.filter((d) => d.state === "warn" || d.state === "alert").map((d) => `${d.name} ${d.says}`)].filter(Boolean);
    return [head, element("span", busy.length ? busy.join(" · ") : `${here.length} things, all quiet`, "why"), ...deviceRows(here, "")];
  })]],
  Climate: (devices) => {
    const brain = world.brain || { climate: [] };
    const units = devices.filter((d) => d.kind === "climate").flatMap((d) => {
      const v = d.values || {}, day = brain.climate.find((c) => c.name === d.name);
      const ran = day ? Object.entries(day.seconds).map(([what, t]) => `${what} ${lasted(t)}`).join(", ") : "";
      return row(d.name, v.action || d.says, RUNNING.includes(v.action) ? "" : "off",
        [d.area, v.now !== undefined && `${v.now}° now`, v.target !== undefined && `set ${v.target}°`, ran && `today: ${ran}`].filter(Boolean).join(" · "));
    });
    const rooms = deviceRows(devices.filter((d) => d.kind === "temperature" || d.kind === "humidity"), "No room sensors shared.");
    return ["Each thermostat, what it is doing, and how long it ran today. Then the rooms' own sensors.", [...units, element("h3", "Room sensors"), ...rooms]];
  },
  Stove: (devices) => {
    const kitchen = cookingNow(devices);
    const said = [kitchen.oven, kitchen.burners.length ? `${kitchen.burners.join(", ")} on` : ""].filter(Boolean).join(", ");
    return [said ? `${kitchen.device || "The stove"}: ${said}.` : `${kitchen.device || "The stove"} is off.`,
      deviceRows(kitchen.parts.filter((d) => !d.id.startsWith("switch.") && !/hot surface|child lock|lamp|pan detected/i.test(d.name)), "Nothing from the stove is shared.")];
  },
  Printers: () => ["Every printer, printing or not.", (world.printersNow || []).length ? world.printersNow.flatMap((p) => {
    const out = row(p.name || "Printer", PRINTER[p.state] || p.state, p.state === "failing" || p.problem ? "warn" : ["printing", "paused"].includes(p.state) ? "" : "off",
      [p.problem && (p.problem_text || "Reports a problem"), p.area, p.file, "progress" in p && `${p.progress}%`, "left" in p && `${lasted(p.left)} left`, "nozzle" in p && `nozzle ${p.nozzle}${p.unit || ""}`, "bed" in p && `bed ${p.bed}${p.unit || ""}`].filter(Boolean).join(" · "));
    return out;
  }) : [element("p", "No printers found.", "quiet")]],
  "Home Assistant": (devices) => {
    const quiet = devices.filter((d) => d.state === "unknown");
    return [world.houses.map((h) => `${h.name}: ${h.connected ? "linked" : "not linked"}`).join(". ") + `. ${devices.length} things shared.`,
      [element("h3", "Not reporting"), ...deviceRows(quiet, "Everything shared is reporting.")]];
  },
  System: () => {
    const links = [...world.houses.map((h) => [h.name, h.connected]), ...world.monitors.map((m) => [m.name, m.up])];
    return ["Everything BRAM depends on, and whether it answers.", links.flatMap(([name, good]) => row(name, good === null ? "checking" : good ? "answering" : "not answering", good === false ? "bad" : ""))];
  },
  Messages: () => {
    const brain = world.brain || { decisions: [] };
    return [`${brain.sent_today || 0} sent today. Everything BRAM told you, held back, or was told to stop since yesterday, and why.`,
      brain.decisions.length ? brain.decisions.flatMap((d) => row(`${DID[d.what] || d.what}: ${d.about}`,
        new Date(d.at * 1000).toLocaleString([], { weekday: "short", hour: "2-digit", minute: "2-digit" }), d.what === "held" || d.what === "not sent" ? "warn" : "", d.text)) : [element("p", "Nothing yet.", "quiet")]];
  },
  Learning: () => {
    const nights = world.brain?.nights || 0;
    return [`${nights} of 14 nights learned. After 14, BRAM suggests your night hours from when the house really goes quiet. See Learning in Home Assistant.${nightsWhy(world.brain?.nights_why)}`, []];
  },
};

// Why nights did not count, in plain words.
function nightsWhy(why) {
  if (!why) return "";
  const parts = [];
  if (why.no_quiet) parts.push(`${why.no_quiet} night${why.no_quiet === 1 ? " was" : "s were"} never quiet for 3 hours`);
  if (why.unwatched) parts.push(`${why.unwatched} night${why.unwatched === 1 ? " was" : "s were"} not fully recorded, such as while the server or Home Assistant was restarting`);
  const ignored = (why.ignored || []).length ? ` Left out, because ${why.ignored.length === 1 ? "it is" : "they are"} busy all night, such as presence sensors: ${why.ignored.join(", ")}.` : "";
  return (parts.length ? ` Not counted: ${parts.join("; ")}.` : "") + ignored;
}

function showFocus() {
  if (!focused) return;
  const make = FOCUS[focused];
  if (!make) return closeFocus();
  const [why, body] = make(world.devicesNow || []);
  $("focus-title").textContent = focused;
  $("focus-why").textContent = why;
  $("focus-body").replaceChildren(...body);
}

function openFocus(name) {
  if (!FOCUS[name]) return;
  focused = name;
  $("focus").hidden = false;
  showFocus();
  $("focus-close").focus();
}

function closeFocus() {
  focused = "";
  $("focus").hidden = true;
}

$("focus-close").addEventListener("click", closeFocus);
addEventListener("keydown", (event) => { if (event.key === "Escape" && focused) closeFocus(); });
for (const pane of document.querySelectorAll("[data-focus]")) {
  pane.addEventListener("click", (event) => { if (!event.target.closest("a, button, h2")) openFocus(pane.dataset.focus); });
}
// Click a screen's tab to fold it down to just the tab. Remembered in this browser only.
const FOLDED = "bram-folded";
function foldedNames() {
  try { return JSON.parse(localStorage.getItem(FOLDED) || "[]"); } catch { return []; }
}
for (const tab of document.querySelectorAll("#hud .side .glass > h2")) {
  const pane = tab.parentElement, name = tab.firstChild.textContent.trim();
  const set = (folded) => { pane.classList.toggle("folded", folded); tab.setAttribute("aria-expanded", String(!folded)); };
  tab.tabIndex = 0;
  tab.setAttribute("role", "button");
  tab.title = "Fold or open";
  set(foldedNames().includes(name));
  const toggle = (event) => {
    event.stopPropagation();
    const folded = !pane.classList.contains("folded"), names = foldedNames().filter((n) => n !== name);
    set(folded);
    try { localStorage.setItem(FOLDED, JSON.stringify(folded ? [...names, name] : names)); } catch { /* not kept */ }
  };
  tab.addEventListener("click", toggle);
  tab.addEventListener("keydown", (event) => { if (event.key === "Enter" || event.key === " ") { event.preventDefault(); toggle(event); } });
}
$("scope").addEventListener("click", (event) => {
  const box = $("scope").getBoundingClientRect(), name = deck.at(event.clientX - box.left, event.clientY - box.top);
  if (name) openFocus(name);
});
$("scope").addEventListener("mousemove", (event) => {
  const box = $("scope").getBoundingClientRect();
  $("scope").style.cursor = deck.at(event.clientX - box.left, event.clientY - box.top) ? "pointer" : "";
});

setInterval(() => {
  const home = signedIn && !document.hidden && !$("deck").hidden;
  if (home) loadHome();
}, 5000);
setInterval(() => {
  if (signedIn && !document.hidden && !$("deck").hidden && !questionsVoice) loadQuestions().catch(() => {});
}, 120000);
setInterval(tick, 1000);

const lasted = (seconds) => seconds >= 3600 ? `${Math.floor(seconds / 3600)} h ${Math.round(seconds % 3600 / 60)} min` : `${Math.round(seconds / 60)} min`;

function cells(values) {
  const row = element("tr");
  row.append(...values.map((value) => element("td", value)));
  return row;
}

async function loadCleanup() {
  const { devices, plans } = await api("cleanup");
  $("clean-plans").replaceChildren(...plans.map((plan) => {
    const row = element("li"), side = element("span"), yes = element("button", "Confirm", "small"), no = element("button", "Cancel", "quiet small");
    yes.addEventListener("click", () => busy(yes, "clean-message", async () => {
      const confirm = await askPassword(`${plan.text}. This cannot be undone.`);
      await api("cleanup-apply", { id: plan.id, confirm });
      await loadHistory();
      return "Done.";
    }));
    no.addEventListener("click", () => busy(no, "clean-message", async () => {
      await api("cleanup-drop", { id: plan.id });
      await loadCleanup();
    }));
    side.append(yes, no);
    row.append(element("span", `${plan.text}. Frees about ${(plan.bytes / 1e6).toFixed(1)} MB.`), side);
    return row;
  }));
  $("clean-devices").replaceChildren(...devices.map((device) => {
    const row = cells(["", device.name + (device.keep ? "" : " (not kept)"), device.area || "", device.rows.toLocaleString(),
      `${(device.bytes / 1e6).toFixed(1)} MB`, device.first ? new Date(device.first * 1000).toLocaleDateString() : ""]);
    const box = element("input");
    box.type = "checkbox";
    box.value = device.id;
    box.setAttribute("aria-label", device.name);
    row.firstChild.append(box);
    return row;
  }));
}

async function loadHistory() {
  await loadCleanup();
  const data = await api("history");
  $("history-on").checked = data.on;
  $("history-off").hidden = data.on;
  $("history-limit").value = data.limit_mb;
  const { reading, hourly, change, run } = data.counts;
  $("history-size").textContent = `Using ${(data.size / 1e6).toFixed(1)} MB: ${(reading + hourly).toLocaleString()} readings, ${change.toLocaleString()} changes, ${run.toLocaleString()} heating and cooling runs.`
    + (data.shortened ? " The limit was reached, so the oldest readings are now hourly." : "")
    + (data.healthy ? "" : " THE DATABASE FAILED ITS CHECK. Restore a backup.");
  const days = data.homes.flatMap((home) => home.days), pairs = data.homes.flatMap((home) => home.compare);
  $("history-days").replaceChildren(...days.map((day) => cells([
    new Date(day.day + "T12:00").toLocaleDateString([], { weekday: "short", month: "short", day: "numeric" }), day.name,
    Object.entries(day.seconds).map(([what, time]) => `${what} ${lasted(time)}`).join(", ") + (day.cut ? " (not all seen)" : ""),
    Object.entries(day.targets).sort((a, b) => b[1] - a[1]).map(([set, time]) => `${set} for ${lasted(time)}`).join(", "),
    day.starts, day.outside ?? "unknown"])));
  $("history-compare").replaceChildren(...pairs.map((pair) => cells([
    pair.area, `${pair.climate}: ${pair.climate_avg}${pair.unit}`, `${pair.sensor}: ${pair.sensor_avg}${pair.unit}`,
    `${pair.apart > 0 ? "+" : ""}${pair.apart}${pair.unit}`, `${pair.most}${pair.unit}`])));
  const meters = data.homes.flatMap((home) => home.usage || []);
  const used = (value, unit) => `${value >= 100 ? Math.round(value).toLocaleString() : +value.toFixed(1)} ${unit}`;
  $("history-usage").replaceChildren(...meters.map((meter) => {
    const week = meter.days.slice(1, 8).reduce((a, b) => a + b, 0), before = meter.days.slice(8, 15);
    const seen = before.length === 7 && meter.hours.slice(8, 15).every((h) => h >= 20), last = before.reduce((a, b) => a + b, 0);
    const change = seen && last ? Math.round((week - last) / last * 100) : null;
    return cells([meter.name + (meter.from_power ? " (from power)" : ""), used(meter.days[0], meter.unit), used(meter.days[1], meter.unit),
      used(week, meter.unit), seen ? used(last, meter.unit) : "not all seen",
      change === null ? "" : Math.abs(change) < 5 ? "about the same" : `${change > 0 ? "+" : ""}${change}%`]);
  }));
  if (!meters.length) $("history-usage").append(cells(["Share an energy, power, or water meter to see what is used"]));
  const nights = Math.max(0, ...data.homes.map((home) => home.nights)), waiting = data.homes.map((home) => home.suggestion).filter(Boolean);
  const why = data.homes[0]?.why;
  $("learning-card").hidden = !nights && !waiting.length && !why?.no_quiet && !why?.unwatched;
  $("learning-state").textContent = waiting.length ? `Waiting for you: ${waiting.join(" ")}` : nights >= 14 ? `${nights} nights noted. Nothing worth changing yet.` : `${nights} of 14 nights noted before the first suggestion.${nightsWhy(why)}`;
  const prints = data.homes.flatMap((home) => home.prints);
  $("prints-card").hidden = !prints.length;
  $("history-prints").replaceChildren(...prints.map((print) => cells([new Date(print.end * 1000).toLocaleString(), print.printer, print.file || "unknown",
    print.result + (print.result !== "finished" && print.progress !== null ? ` at ${print.progress}%` : ""), print.whole ? lasted(print.end - print.start) : "not all seen",
    print.weight !== null ? `${print.weight} g` : ""])));
  if (!days.length) $("history-days").append(cells(["Nothing recorded yet"]));
  if (!pairs.length) $("history-compare").append(cells(["Share a thermostat and a temperature sensor in the same room"]));
}

const WHAT = { open: "Found", closed: "Over", sent: "Told", "not sent": "Could not be sent", acked: "Acknowledged", stopped: "Stopped", snoozed: "Snoozed" };
const FROM = { safety: "Safety", silent: "Silent sensor", rules: "Locks and doors", security: "Security", monitors: "Monitor", connection: "Connection", message: "Message", learning: "Learning", problems: "Problem", printers: "Printer", cameras: "Camera", incident: "Possible incident", thinking: "BRAM thinks" };
let lastFinding = null;

// Why it happened and what to do: fixed words, and BRAM's own record. No model.
function explained(why) {
  if (!why || !(why.cause || why.pattern || why.before?.length)) return [];
  const box = element("li", undefined, "explain");
  if (why.cause) box.append(element("p", `Likely cause: ${why.cause}`));
  if (why.steps?.length) {
    const steps = element("ol");
    steps.append(...why.steps.map((step) => element("li", step)));
    box.append(element("p", "What to do:"), steps);
  }
  if (why.pattern) box.append(element("p", why.pattern));
  if (why.before?.length) box.append(element("p", `Just before: ${why.before.join("; ")}.`));
  return [box];
}

const LEVEL = { high: "Urgent. ", medium: "Important. ", low: "Routine. " };

function findingRow(item) {
  const row = element("li", undefined, item.severity), head = element("div", undefined, "head"), side = element("span");
  const told = item.told ? `told ${ago(item.told)}` : "not told", over = item.closed && !item.is_open ? `, over ${ago(item.closed)}` : "";
  const story = element("button", "Story", "quiet small"), hide = element("button", item.ignored ? "Show again" : "Hide", "quiet small");
  const list = element("ol");
  list.hidden = true;
  story.addEventListener("click", () => busy(story, "findings-message", async () => {
    list.hidden = !list.hidden;
    if (list.hidden) return;
    const data = await api("finding?id=" + item.id);
    list.replaceChildren(...explained(data.explain), ...data.story.map((part) => element("li", `${new Date(part.at * 1000).toLocaleString()}: ${WHAT[part.what] || part.what}. ${part.text}`)));
  }));
  hide.addEventListener("click", () => busy(hide, "findings-message", async () => {
    await api("finding-ignore", { id: item.id, on: !item.ignored });
    return loadFindings();
  }));
  row.dataset.key = item.key || "";
  side.append(story, ...pressButtons(item, loadFindings), hide);
  head.append(element("b", item.text), side);
  row.append(head, element("span", `${LEVEL[item.severity] || ""}${FROM[item.source] || item.source}${item.home ? ", " + item.home : ""}: ${item.times === 1 ? "once" : item.times + " times"}, first ${ago(item.first)}, last ${ago(item.last)}, ${told}${item.acked ? ", acknowledged" : ""}${item.stopped ? ", messages stopped" : ""}${over}`, "note"), list);
  return row;
}

async function loadFindings(more = false) {
  const show = $("findings-show").value, query = new URLSearchParams({ show });
  if (more && lastFinding !== null) query.set("before", lastFinding);
  const { findings } = await api("findings?" + query);
  if (more) $("findings").append(...findings.map(findingRow));
  else $("findings").replaceChildren(...findings.map(findingRow));
  if (findings.length) lastFinding = findings.at(-1).last;
  $("findings-older").hidden = findings.length < 50;
  return $("findings").children.length ? "" : show === "open" ? "Nothing open that BRAM checks for." : "Nothing here.";
}

function safeDecode(text) {
  try { return decodeURIComponent(text); } catch { return ""; }
}

// Tapped from a phone message: that finding, with its story open.
async function showFinding(key) {
  const find = () => [...$("findings").children].find((row) => row.dataset.key === key);
  let row = find();
  if (!row && $("findings-show").value !== "closed") {
    $("findings-show").value = "closed";
    await loadFindings();
    row = find();
  }
  if (!row) return say("findings-message", "That message is no longer listed.");
  row.classList.add("picked");
  row.querySelector("button")?.click();
  row.scrollIntoView({ block: "center" });
}

// --- pages ---

const LOADERS = {
  overview: () => Promise.all([loadChat(), loadVoice(), loadHome(), loadQuestions()]),
  settings: () => Promise.all([loadStatus(), loadSettings(), loadVoice(), loadCameras(), loadRouter(), loadMemory(), loadCloud(), loadPlanEditor(), loadDiagnostics(), loadPets()]),
  messages: () => Promise.all([loadMonitors(), loadMessages(), loadAsked()]),
  findings: async () => say("findings-message", await loadFindings()), history: loadHistory,
  log: async () => say("log-message", await loadLog()), profile: loadProfile,
};
const MESSAGES = {
  overview: "overview-message", settings: "pair-message", messages: "messages-message",
  findings: "findings-message", history: "history-message", log: "log-message", profile: "session-message",
};

// A page with several sections shows one at a time, with tabs across the top.
const TABS = {
  settings: [["homes", "Homes"], ["model", "Model"], ["personality", "Personality"], ["voice", "Voice"], ["memory", "Memory"], ["cameras", "Cameras"], ["floorplan", "Floor plan"], ["router", "Router"], ["diagnostics", "Diagnostics"]],
  messages: [["messages", "Messages"], ["reminders", "Reminders"], ["monitors", "Monitors"]],
};

function showTabs(page, wanted) {
  const tabs = TABS[page];
  document.getElementById("pages").classList.toggle("tabbed", Boolean(tabs));
  const bar = $("page-tabs");  // a div, not a nav: the main menu owns those
  if (!tabs) {
    bar.hidden = true;
    return;
  }
  const chosen = tabs.some(([place]) => place === wanted) ? wanted : (tabs.find(([place]) => place === seen.tab?.[page]) || tabs[0])[0];
  seen.tab = { ...(seen.tab || {}), [page]: chosen };
  bar.hidden = false;
  bar.replaceChildren(...tabs.map(([place, words]) => {
    const link = element("a", words);
    link.href = `#${place}`;
    if (place === chosen) link.setAttribute("aria-current", "page");
    return link;
  }));
  for (const [place] of tabs) $(`at-${place}`).hidden = place !== chosen;
}

// Like a command center's screens: panels fold into a line and go, then the next page's
// panels unfold one after another, with a moment of hologram flicker.
const calm = matchMedia("(prefers-reduced-motion: reduce)");
let shownPage = "";

async function foldAway(page) {
  if (calm.matches || !shownPage || shownPage === page || !document.body.classList.contains("command")) return;
  const going = [...document.querySelectorAll("#pages [data-page]:not([hidden]) .card, #pages [data-page]:not([hidden]) > h1")];
  for (const panel of going) panel.classList.add("folding");
  if (going.length) await new Promise((done) => setTimeout(done, 200));
  for (const panel of going) panel.classList.remove("folding");
}

function unfold(page) {
  const changed = shownPage !== page;
  shownPage = page;
  if (calm.matches || !changed || page === "overview") return;
  const coming = [...document.querySelectorAll(`#pages [data-page="${page}"]:not([hidden]) > h1, #pages [data-page="${page}"]:not([hidden]) .card:not([hidden])`)];
  coming.forEach((panel, i) => {
    panel.style.setProperty("--i", String(Math.min(i, 8)));
    panel.classList.remove("unfolding");
    void panel.offsetWidth;  // start the animation again
    panel.classList.add("unfolding");
    panel.addEventListener("animationend", () => panel.classList.remove("unfolding"), { once: true });
  });
}

async function openPage() {
  if (!signedIn) return;
  if (location.hash === "#setup") {
    history.replaceState(null, "", "#homes");
    openGuide().catch((error) => say("overview-message", error.message, "bad"));
  }
  const wanted = location.hash.slice(1), target = wanted.startsWith("finding=") ? safeDecode(wanted.slice(8)) : null;
  const page = target !== null ? "findings" : PLACES[wanted] || (PAGES.includes(wanted) ? wanted : "overview");
  if (wanted === "messages") PLACES.messages = "messages";
  // Cleared before the panels fold away, so nothing that arrives meanwhile is wiped.
  for (const node of document.querySelectorAll("#pages .message")) say(node.id, "");
  await foldAway(page);
  for (const section of document.querySelectorAll("[data-page]")) section.hidden = section.dataset.page !== page;
  showTabs(page, wanted);
  unfold(page);
  for (const link of document.querySelectorAll("nav a:not(.brand)")) {
    if (link.hash === "#" + page) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  document.body.classList.toggle("on-deck", page === "overview");
  // Never leave a pairing code or a typed password behind.
  $("code-box").hidden = true;
  $("code").textContent = "";
  $("sample").hidden = true;
  $("tg-link-box").hidden = true;
  $("change-form").reset();
  $("factor-codes").hidden = true;
  $("factor-recovery").textContent = "";
  scrollTo(0, 0);
  try {
    await LOADERS[page]();

    if (target !== null) await showFinding(target);
  } catch (error) {
    say(MESSAGES[page], error.message, "bad");
  }
}

// --- the setup guide: one question at a time, the recommended answer already picked ---

const GUIDE_KINDS = { person: "People", lock: "Locks and doors", opening: "Locks and doors", leak: "Safety", smoke: "Safety", co: "Safety", gas: "Safety", heat: "Safety", hazard: "Safety", motion: "Motion", light: "Lights", switch: "Switches and fans", fan: "Switches and fans", climate: "Climate", temperature: "Climate", humidity: "Climate", cooking: "Stove", appliance: "Appliances", valve: "Appliances", media: "Speakers", satellite: "Voice" };
// Every check BRAM has, on: what the owner shares is what they want watched.
const GUIDE_RULES = ["night", "away", "left_open", "offline", "open_night", "open_climate", "motion_away", "too_hot", "too_cold", "freezing", "humid", "unusual", "cooking_on", "camera_away", "camera_door", "camera_night", "camera_stranger", "camera_package", "camera_car", "camera_anyone", "camera_private", "camera_crying", "problem_watch", "printers"];
let guide = null;

async function openGuide() {
  const view = await api("guide");
  const ha = view.ha || {}, now = ha.settings || {}, server = view.server;
  const answers = {
    phones: now.phones?.length ? [...now.phones] : (ha.phones || []).map((p) => p.id),
    // What BRAM recommends, room by room; the rest is the owner's to pick.
    entities: [...(ha.suggested || [])],
    history: true, memory: true, think: true, learn: true, questions: true,
    cameras: (view.cameras.cameras || []).map((c) => ({ name: c.name, on: true, purpose: c.purpose, describe: true })),
    night_from: (now.night_from || "22:00:00").slice(0, 5), night_to: (now.night_to || "06:00:00").slice(0, 5),
    control: now.stage === "lights",
  };
  const steps = [];
  if (!view.linked || !view.ha_ready) steps.push("connect");
  else steps.push("phones", "watch");
  steps.push("model", "smart");
  if (view.cameras.url && view.cameras.connected && answers.cameras.length) steps.push("cameras");
  if (view.ha_ready) steps.push("night", "control");
  steps.push("done");
  guide = { view, answers, steps, at: 0 };
  showGuideStep();
  if (!$("guide").open) $("guide").showModal();
}

function yesNo(label, why, key) {
  const box = element("div", undefined, "yesno"), words = element("span"), pick = element("span");
  words.append(element("strong", label), element("small", why));
  for (const [text, value] of [["Yes", true], ["No", false]]) {
    const chip = element("button", text, `chip${guide.answers[key] === value ? " on" : ""}`);
    chip.type = "button";
    chip.addEventListener("click", () => { guide.answers[key] = value; showGuideStep(); });
    pick.append(chip);
  }
  box.append(words, pick);
  return box;
}

function guideTick(label, checked, change, sub = "") {
  const row = element("label", undefined, "check"), box = element("input");
  box.type = "checkbox";
  box.checked = checked;
  box.addEventListener("change", () => change(box.checked));
  row.append(box, ` ${label}`);
  if (sub) row.append(element("small", ` ${sub}`, "note"));
  return row;
}

function showGuideStep() {
  const { view, answers, steps } = guide, step = steps[guide.at], ha = view.ha || {};
  const body = $("guide-body");
  body.replaceChildren();
  say("guide-message", "");
  $("guide-count").textContent = `Step ${guide.at + 1} of ${steps.length}`;
  $("guide-back").hidden = guide.at === 0;
  $("guide-next").textContent = step === "done" ? "Set it all up" : "Next";
  const head = (title, note) => { $("guide-title").textContent = title; $("guide-note").textContent = note; };
  if (step === "connect") {
    head("Connect Home Assistant", !view.paired
      ? "Install BRAM in Home Assistant from HACS first. Then get a code here, and in Home Assistant go to Settings, Devices & services, Add integration, BRAM, and enter it."
      : view.linked ? `Home Assistant's BRAM is ${view.ha_version || "older"}. Update it in HACS to 0.99 or later and restart Home Assistant.`
        : "Home Assistant is paired but not connected right now. Check that Home Assistant is running.");
    const again = element("button", "Check again", "quiet");
    again.type = "button";
    again.addEventListener("click", () => busy(again, "guide-message", async () => { await openGuide(); }));
    if (!view.paired) {
      const get = element("button", "Get code");
      get.type = "button";
      get.addEventListener("click", () => busy(get, "guide-message", async () => {
        const confirm = await askPassword("This lets a Home Assistant connect to BRAM.");
        const { code, minutes } = await api("pair", { name: "Home", confirm });
        const shown = element("div");
        shown.append(element("pre", code), element("p", `Server address ${location.hostname}, port ${location.port || "443"}. The code works once, for ${minutes} minutes. When Home Assistant says it is connected, select Check again.`, "note"));
        get.replaceWith(shown);
        return "";
      }));
      body.append(get);
    }
    body.append(again);
  } else if (step === "phones") {
    head("Which phones should I message?", "Alerts and messages go to these phones through the Home Assistant app.");
    if (!(ha.phones || []).length) body.append(element("p", "No phones with the Home Assistant app were found. Install it on a phone and sign in, then run setup again.", "note"));
    for (const phone of ha.phones || []) {
      body.append(guideTick(phone.person || phone.id.replace("mobile_app_", "").replaceAll("_", " "), answers.phones.includes(phone.id), (on) => {
        answers.phones = on ? [...answers.phones, phone.id] : answers.phones.filter((p) => p !== phone.id);
      }, phone.person ? phone.id.replace("mobile_app_", "") : ""));
    }
  } else if (step === "watch") {
    // Room by room, in plain words: what BRAM picked in each, and the rest folded away.
    const rooms = {};
    for (const device of ha.devices || []) (rooms[device.area || "Whole home"] ||= []).push(device);
    const names = Object.keys(rooms).sort((a, b) => (a === "Whole home" ? -1 : b === "Whole home" ? 1 : a.localeCompare(b)));
    const total = element("p", "", "good");
    const count = () => {
      const watched = (ha.devices || []).filter((d) => answers.entities.includes(d.entity_id));
      total.textContent = `I'll watch ${watched.length} things in ${new Set(watched.map((d) => d.area || "Whole home")).size} rooms.`;
    };
    head("What should I watch?", "For each room I picked what matters: doors, windows, locks, safety sensors, the thermostat, and one temperature, humidity, and motion sensor. Tap one to turn it off, or open \"more\" to add something.");
    body.append(total);
    for (const room of names) {
      const list = rooms[room], card = element("div", undefined, "guide-room");
      card.append(element("h3", room));
      const picked = list.filter((d) => answers.entities.includes(d.entity_id) || (ha.suggested || []).includes(d.entity_id));
      const rest = list.filter((d) => !picked.includes(d));
      // The stove is one line, however many parts it has.
      const stove = picked.filter((d) => d.kind === "cooking"), lines = picked.filter((d) => d.kind !== "cooking");
      const line = (what, label, ids) => {
        const row = element("label", undefined, "check guide-line"), box = element("input");
        box.type = "checkbox";
        box.checked = ids.some((id) => answers.entities.includes(id));
        box.addEventListener("change", () => {
          answers.entities = box.checked ? [...new Set([...answers.entities, ...ids])] : answers.entities.filter((e) => !ids.includes(e));
          count();
        });
        row.append(box, element("strong", what), element("span", label, "note"));
        return row;
      };
      for (const device of lines.sort((a, b) => a.what.localeCompare(b.what))) card.append(line(device.what, device.name, [device.entity_id]));
      if (stove.length) card.append(line("Stove", stove[0].name.split(" ").slice(0, 3).join(" "), stove.map((d) => d.entity_id)));
      if (!picked.length) card.append(element("p", "Nothing here I'd watch.", "note"));
      if (rest.length) {
        const more = element("details");
        more.append(element("summary", `${rest.length} more in this room, not watched`));
        for (const device of rest.sort((a, b) => (a.what + a.name).localeCompare(b.what + b.name))) more.append(line(device.what, device.name, [device.entity_id]));
        card.append(more);
      }
      body.append(card);
    }
    body.append(element("p", "Want the full list of everything? In Home Assistant: Settings, Devices & services, BRAM, Configure, What BRAM can see.", "note"));
    count();
  } else if (step === "model") {
    head("Your AI model", view.server.model ? `I'm using ${view.server.model}, on your own network.`
      : "BRAM thinks with an AI model on your own network, such as Ollama. Choose one under Settings, Model, then come back; everything else works without it.");
  } else if (step === "smart") {
    head("How smart should I be?", "Each is recommended. You can change any of them later.");
    body.append(yesNo("Keep a history, so I can learn your home", "What your devices did, kept on this server.", "history"),
      yesNo("Remember what you tell me", "Say \"remember that...\" and I keep it.", "memory"),
      yesNo("Think on my own and tell you what I notice", "Your model looks over the home every 15 minutes.", "think"),
      yesNo("Learn your routines and suggest better settings", "Nothing changes until you approve it.", "learn"),
      yesNo("Ask you questions now and then", "About noisy messages and devices gone quiet.", "questions"));
  } else if (step === "cameras") {
    head("Your cameras", "Pick what each one is for. Your model looks at each picture, so a cat or your own car sends nothing.");
    for (const camera of answers.cameras) {
      const row = element("div", undefined, "yesno"), words = element("span"), pick = element("select");
      words.append(element("strong", cameraName(camera.name)));
      for (const [id, name] of [...PURPOSES]) {
        const option = element("option", name);
        option.value = id;
        option.selected = camera.purpose === id;
        pick.append(option);
      }
      pick.setAttribute("aria-label", `What ${cameraName(camera.name)} is for`);
      pick.addEventListener("change", () => { camera.purpose = pick.value; });
      row.append(words, pick);
      body.append(row);
    }
    if (!view.server.model) body.append(element("p", "With no model chosen yet, the rules alone decide what is sent.", "note"));
  } else if (step === "night") {
    head("When is night?", "Night is when an unlocked door or an open window matters most. Quiet hours follow it.");
    for (const [key, label] of [["night_from", "Night starts"], ["night_to", "Night ends"]]) {
      const row = element("label", label), input = element("input");
      input.type = "time";
      input.value = answers[key];
      input.addEventListener("change", () => { answers[key] = input.value; });
      row.append(input);
      body.append(row);
    }
  } else if (step === "control") {
    head("Should I turn lights on and off when you ask?", "Only the lights and switches you shared, and only when you ask. Starting the oven also asks your phone first.");
    body.append(yesNo("Let me control lights and switches", "You can turn it off any time with Let BRAM control in Home Assistant.", "control"));
  } else {
    head("Ready", "This is what I'll set up. You'll be asked for your password once.");
    const lines = [
      view.ha_ready && `${answers.phones.length} phone${answers.phones.length === 1 ? "" : "s"} get messages`,
      view.ha_ready && `${answers.entities.length} things to watch, with every check on`,
      ["history", "memory", "think", "learn", "questions"].filter((k) => answers[k]).length && `On: ${[["history", "history"], ["memory", "memory"], ["think", "thinking"], ["learn", "learning"], ["questions", "questions"]].filter(([k]) => answers[k]).map(([, w]) => w).join(", ")}`,
      steps.includes("cameras") && `${answers.cameras.length} cameras watched, each with what it is for`,
      view.ha_ready && `Night from ${answers.night_from} to ${answers.night_to}`,
      view.ha_ready && (answers.control ? "I can turn lights on and off when you ask" : "No control of lights"),
    ].filter(Boolean);
    body.append(...lines.map((line) => element("p", line)));
  }
}

async function applyGuide() {
  const { view, answers, steps } = guide;
  const confirm = await askPassword("Set all of this up now? Home Assistant writes each change to its log.");
  const ha = view.ha_ready ? {
    phones: answers.phones, entities: answers.entities,
    night_from: `${answers.night_from}:00`, night_to: `${answers.night_to}:00`,
    stage: answers.control ? "lights" : "messages", learn: answers.learn, share_history: answers.history,
    ...Object.fromEntries(GUIDE_RULES.map((rule) => [rule, true])),
  } : null;
  const result = await api("guide", {
    confirm, ha,
    server: { keep_history: answers.history, timezone: Intl.DateTimeFormat().resolvedOptions().timeZone, memory: answers.memory,
      think: answers.think, questions: answers.questions, page_url: location.origin + "/" },
    cameras: steps.includes("cameras") ? answers.cameras : [],
  });
  if (ha && result.ha?.result !== "done") throw new Error(`BRAM's own settings are saved, but Home Assistant said: ${result.ha?.reason || "nothing"}. Run setup again.`);
  return "All set. Home Assistant reloads BRAM to use it.";
}

$("guide-next").addEventListener("click", () => busy($("guide-next"), "guide-message", async () => {
  if (guide.steps[guide.at] !== "done") {
    guide.at += 1;
    showGuideStep();
    return "";
  }
  const said = await applyGuide();
  $("guide").close();
  say("overview-message", said, "good");
  return said;
}));
$("guide-back").addEventListener("click", () => { guide.at = Math.max(0, guide.at - 1); showGuideStep(); });
$("guide-close").addEventListener("click", () => $("guide").close());
$("guide-open").addEventListener("click", () => busy($("guide-open"), "address-message", async () => { await openGuide(); }));

async function start() {
  const state = await api("state");
  if (!state.login_exists) return show(state.setup_open ? "setup" : "closed");
  if (!state.signed_in) return show("login");
  show("app");
  await loadProfile();
  api("settings").then(({ settings }) => showDashboard(settings)).catch(() => {});
  await openPage();
  // The first time, the guide opens by itself; later, from Settings, Homes, or chat.
  try {
    const view = await api("guide");
    if (!view.done && !sessionStorage.getItem("guide-shown")) {
      sessionStorage.setItem("guide-shown", "1");
      await openGuide();
    }
  } catch { /* setup can wait */ }
}

addEventListener("hashchange", openPage);

// --- actions ---

onSubmit("setup-form", "create", "setup-message", async () => {
  const password = $("new-password").value;
  if (password !== $("new-again").value) throw new Error("The passwords do not match");
  await api("setup", { user: $("new-user").value, password });
  $("setup-form").reset();
  await start();
});

onSubmit("login-form", "signin", "login-message", async () => {
  const { need_code } = await api("login", {
    user: $("user").value, password: $("password").value, code: $("login-code").value,
  });
  if (need_code) {
    $("login-code-box").hidden = false;
    $("login-code").focus();
    return "Enter your code";
  }
  $("login-form").reset();
  $("login-code-box").hidden = true;
  await start();
});

onSubmit("pair-form", "pair", "pair-message", async () => {
  const confirm = await askPassword("This lets a Home Assistant connect to BRAM.");
  const { code, minutes } = await api("pair", { name: $("home").value, confirm });
  $("code").textContent = code;
  $("address").textContent = location.hostname;
  $("port").textContent = location.port || "443";
  $("minutes").textContent = minutes;
  $("code-box").hidden = false;
});

// --- the read-only diagnostics key ---

function showDiagnostics(view) {
  const when = (seconds) => new Date(seconds * 1000).toLocaleString([], { dateStyle: "medium", timeStyle: "short" });
  $("diag-state").textContent = view.on ? `On until ${when(view.expires)}` : "Off";
  $("diag-state").className = view.on ? "good" : "note";
  $("diag-used").textContent = !view.on ? "" : view.used ? `Last read ${when(view.used)}.` : "Not read yet.";
  $("diag-make").textContent = view.on ? "Make a new key" : "Make a key";
  $("diag-remove").hidden = !view.on;
  if (!view.on) $("diag-key-box").hidden = true;
}

async function loadDiagnostics() {
  showDiagnostics(await api("diagnostics-key"));
}

onClick("diag-make", "diag-message", async () => {
  const confirm = await askPassword("Make a read-only diagnostics key? It works for 7 days, and any key made before stops working.");
  const made = await api("diagnostics-key", { confirm });
  showDiagnostics(made);
  $("diag-key").value = made.key;
  $("diag-where").textContent = `${location.origin}/api/diagnostics`;
  $("diag-key-box").hidden = false;
  return "Copy it now. It is not shown again.";
});

onClick("diag-remove", "diag-message", async () => {
  showDiagnostics(await api("diagnostics-key-remove", {}));
  $("diag-key").value = "";
  return "Removed. The key no longer works.";
});

$("diag-copy").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText($("diag-key").value);
    say("diag-message", "Copied", "good");
  } catch {
    $("diag-key").select();
    say("diag-message", "Selected. Copy it by hand", "bad");
  }
});

$("copy").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText($("code").textContent);
    say("pair-message", "Copied", "good");
  } catch {
    say("pair-message", "Select the code and copy it by hand", "bad");
  }
});

onSubmit("chat-form", "chat-send", "chat-message", async () => {
  const text = $("chat-text").value.trim();
  if (!text) return "";
  const mine = bubble("user", text);
  $("chat-text").value = "";
  document.body.classList.add("thinking");
  deck.think(true);
  const answering = questionsVoice;
  const aloud = $("aloud").checked && !$("aloud-box").hidden && !answering;
  let voice = aloud ? talker() : null;
  let answer = null, written = "";
  try {
    // The answer shows, and is spoken, as the model writes it.
    const reply = await ask({ text, timezone: Intl.DateTimeFormat().resolvedOptions().timeZone }, (piece) => {
      answer ??= bubble("assistant", "");
      if (!written) {
        document.body.classList.remove("thinking");
        deck.think(false);
        deck.spell();  // BRAM's name forms as it answers you
      }
      written += piece;
      answer.querySelector("p").textContent = written;
      $("chat-log").scrollTop = $("chat-log").scrollHeight;
      voice?.add(piece);
    }, () => {
      // The model asked BRAM to look something up; it answers once it has it.
      answer ??= bubble("assistant", "");
      written = "";  // anything written before it checked is not the answer
      answer.querySelector("p").textContent = "Let me check…";
      document.body.classList.add("thinking");
      deck.think(true);
      if (voice) voice = talker();  // stops anything already said
      voice?.now("Let me check.");
    });
    answer?.remove();
    bubble("assistant", reply.text, reply.facts);
    if (!answer) deck.spell();
    deck.say(reply.text);
    $("thought-facts").textContent = (reply.facts || []).slice(0, 3).join(" · ");
    if (answering) {
      questionsVoice = Boolean(reply.asking);  // the next question, or the end
      if (questionsVoice) speakThenListen(reply.text);
      else speak(reply.text).catch(() => {});
    }
    if (voice) {
      if (!written) voice.add(reply.text);
      voice.end().catch((error) => say("chat-message", error.message, "bad"));
    }
  } catch (error) {
    if (voice) hush();
    if (answer) {
      answer.querySelector("p").textContent = written + " …";  // what came before it stopped
      throw error;
    }
    mine.remove();
    if (!$("chat-text").value) $("chat-text").value = text;
    throw error;
  } finally {
    document.body.classList.remove("thinking");
    deck.think(false);
    $("chat-text").focus();
  }
});
holdToTalk($("talk"), "chat-message", (text) => {
  $("chat-text").value = text;
  $("chat-form").requestSubmit();
});
holdToTalk($("hear-test"), "voice-message", (text) => say("voice-message", `I heard: ${text}`, "good"));
addEventListener("blur", talkStop);
try { $("aloud").checked = localStorage.getItem("aloud") === "yes"; } catch { /* not remembered */ }
$("aloud").addEventListener("change", () => {
  if (!$("aloud").checked) hush();
  try { localStorage.setItem("aloud", $("aloud").checked ? "yes" : "no"); } catch { /* not remembered */ }
});
onClick("voice-find", "voice-message", async () => findVoices());
onClick("voice-load", "voice-message", async () => findVoices({ hear: $("voice-hear").value, speak: $("voice-speak").value, server: $("voice-server").value }));
onClick("voice-preview", "voice-message", async () => {
  const { kind, name } = chosenVoice();
  if (kind === "server") await play("speech-server-preview", { server: voiceFound.server.address, voice: name });
  else await play("speech-preview", { address: voiceFound.speak?.address || $("voice-speak").value, voice: name });
});
onClick("voice-save", "voice-message", async () => {
  const { kind, name } = chosenVoice();
  const confirm = await askPassword("BRAM's words go to this voice, on your own network.");
  await api("speech", { confirm, hear: voiceFound.hear?.address || $("voice-hear").value,
    speak: voiceFound.speak?.address || $("voice-speak").value,
    voice: kind === "piper" ? name : voiceNow.voice || "",
    server: kind === "server" ? voiceFound.server.address : "", server_voice: kind === "server" ? name : "",
    server_known: voiceFound.server?.address || "" });
  await loadVoice(false);
  return "BRAM speaks with this voice now. Test it above.";
});
onClick("voice-off", "voice-message", async () => {
  const confirm = await askPassword("Turn off hearing and speaking?");
  await api("speech", { confirm, hear: "", speak: "", voice: "", server: "", server_voice: "" });
  await loadVoice(false);
  return "Voice is off.";
});
onClick("voice-test", "voice-message", async () => {
  await speak("Good evening. This is BRAM.");
  return "You should hear BRAM now";
});
for (const chip of document.querySelectorAll("#looks button")) {
  chip.addEventListener("click", () => {
    setLook(chip.dataset.look);
    try { localStorage.setItem("look", chip.dataset.look); } catch { /* not remembered */ }
  });
}
for (const chip of document.querySelectorAll("#hues button")) {
  chip.addEventListener("click", () => {
    setHue(chip.dataset.hue);
    try { localStorage.setItem("hue", chip.dataset.hue); } catch { /* not remembered */ }
  });
}
arrange();
try { setHue(localStorage.getItem("hue") || "cyan"); } catch { setHue("cyan"); }
try { setLook(localStorage.getItem("look") || "command"); } catch { setLook("command"); }
tick();
days();
deck.start();
onClick("chat-clear", "chat-message", async () => {
  await api("chat-clear", {});
  await loadChat();
});

// Where the model runs: your own network, or a cloud provider you choose (E1).
function showCloud(view) {
  world.cloud = view;
  const where = $("brain-where").dataset.picked ?? view.provider;
  $("brain-where").value = where;
  $("local-card").hidden = Boolean(where);
  $("cloud-card").hidden = !where;
  $("cloud-url").hidden = $("cloud-url-label").hidden = where !== "other";
  if (where === view.provider) {
    $("cloud-url").value = view.url;
    $("cloud-model").value = view.model;
    $("cloud-images").checked = view.images;
    $("cloud-key").placeholder = view.has_key ? "Saved; leave empty to keep it" : "";
  }
}

async function loadCloud() {
  showCloud(await api("cloud"));
}

$("brain-where").addEventListener("change", async () => {
  $("brain-where").dataset.picked = $("brain-where").value;
  if (!$("brain-where").value && world.cloud?.on) {
    const confirm = await askPassword("Use your own model again? BRAM stops using the cloud and forgets its key.");
    showCloud(await api("cloud", { confirm, provider: "" }));
    say("model-message", "Choose your model below.", "good");
  }
  showCloud(world.cloud || {});
});
onClick("cloud-find", "cloud-message", async () => {
  const { models } = await api("cloud-models", { provider: $("brain-where").value, key: $("cloud-key").value, url: $("cloud-url").value });
  $("cloud-models").replaceChildren(...models.map((name) => { const o = element("option"); o.value = name; return o; }));
  return `Found ${models.length}. Pick one in the Model box.`;
});
onClick("cloud-save", "cloud-message", async () => {
  const name = $("brain-where").selectedOptions[0].textContent;
  const confirm = await askPassword(`${name}: your questions and what BRAM shares about your home to answer them will go to this company.`);
  showCloud(await api("cloud", { confirm, provider: $("brain-where").value, key: $("cloud-key").value, url: $("cloud-url").value, model: $("cloud-model").value, images: $("cloud-images").checked }));
  delete $("brain-where").dataset.picked;
  $("cloud-key").value = "";
  return "Saved. BRAM tried it, and it answered.";
});

onClick("find", "model-message", async () => {
  const { models } = await api("models", { url: $("url").value });
  fillModels(models, models.includes($("model").value) ? $("model").value : models[0]);
  return models.length ? `Found ${models.length}` : "No local models found there";
});

$("think").addEventListener("change", () => busy($("think"), "think-message", async () => {
  await api("settings", { think: $("think").checked });
  return $("think").checked ? "BRAM thinks on its own now. Its thoughts show on Home under I noticed." : "BRAM thinks only when you ask it something.";
}));

onClick("save-model", "model-message", async () => {
  const confirm = await askPassword("The model will see what BRAM says about your home.");
  await api("settings", {
    confirm, model_url: $("url").value, model: $("model").value, context: Number($("context").value),
  });
  return "Saved";
});

onClick("memory-toggle", "memory-message", async () => {
  if (world.memoryOn) {
    const confirm = await askPassword("Turn memory off? BRAM stops keeping anything new.");
    const forget = window.confirm("Also forget everything BRAM remembers? Cancel keeps it, off and unused, until you turn memory on again.");
    showMemory(await api("memory-on", { confirm, on: false, forget }));
    return forget ? "Off, and everything is forgotten" : "Off. What was remembered is kept but not used";
  }
  const confirm = await askPassword("Turn memory on? BRAM keeps what you ask it to remember, and your conversation, on this server.");
  showMemory(await api("memory-on", { confirm, on: true }));
  return "Say \"Remember that...\" in chat to keep something.";
});
onClick("memory-forget", "memory-message", async () => {
  const confirm = await askPassword("Forget everything BRAM remembers, and your conversation? This cannot be undone.");
  showMemory(await api("memory-forget-all", { confirm }));
  return "Everything is forgotten";
});
// --- pets ---

const PET_DAYS = [["daily", "Every day"], ...["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"].map((d) => [d, "Every " + d[0].toUpperCase() + d.slice(1)]),
  ...Array.from({ length: 31 }, (_, i) => [String(i + 1), `Day ${i + 1} of each month`])];
let petEditing = null;

function showPets(view) {
  $("pets-card").hidden = !view.on && !view.pets.length;
  $("pet-new").hidden = !view.on;
  $("pets-list").replaceChildren(...(view.pets.length ? view.pets.map((pet) => {
    const row = element("li"), left = element("span", pet.name);
    left.append(element("span", pet.about.split("; ").slice(1).join(" · ") || pet.kind || "", "note sub"));
    const side = element("span"), change = element("button", "Change", "quiet small"), remove = element("button", "Delete", "quiet small");
    change.type = remove.type = "button";
    change.addEventListener("click", () => editPet(pet));
    remove.addEventListener("click", () => busy(remove, "pets-message", async () => {
      if (!window.confirm(`Delete ${pet.name}, with its medicines and reminders?`)) return "";
      showPets(await api("pet-remove", { id: pet.id }));
      return "Deleted";
    }));
    side.append(change, remove);
    row.append(left, side);
    return row;
  }) : [element("li", view.on ? "No pets yet." : "Nothing.")]));
}

async function loadPets() {
  showPets(await api("pets"));
}

function medRow(med) {
  const row = element("div", undefined, "med"), name = element("input"), days = element("select");
  name.type = "text";
  name.maxLength = 60;
  name.placeholder = "Medicine, such as heartworm pill";
  name.setAttribute("aria-label", "Medicine");
  name.value = med?.name || "";
  days.setAttribute("aria-label", "When it is given");
  days.append(...PET_DAYS.map(([value, words]) => {
    const option = element("option", words);
    option.value = value;
    return option;
  }));
  days.value = med?.days || "daily";
  const times = (med?.times?.length ? med.times : ["08:00"]).concat([""]).slice(0, 2).map((value, i) => {
    const time = element("input");
    time.type = "time";
    time.value = value;
    time.setAttribute("aria-label", i ? "A second time, if any" : "Time");
    return time;
  });
  const drop = element("button", "Remove", "quiet small");
  drop.type = "button";
  drop.addEventListener("click", () => row.remove());
  row.dataset.id = med?.id || "";
  row.append(name, days, ...times, drop);
  return row;
}

function editPet(pet) {
  petEditing = pet;
  $("pet-name").value = pet?.name || "";
  $("pet-kind").value = pet?.kind || "";
  $("pet-birthday").value = pet?.birthday ? `2024-${pet.birthday}` : "";
  $("pet-vet-due").value = pet?.vet_due || "";
  $("pet-vet").value = pet?.vet || "";
  $("pet-notes").value = pet?.notes || "";
  $("pet-meds").replaceChildren(...(pet?.meds || []).map(medRow));
  $("pet-form").hidden = false;
  $("pet-new").hidden = true;
  $("pet-name").focus();
}

$("pet-new").addEventListener("click", () => editPet(null));
$("pet-med-add").addEventListener("click", () => $("pet-meds").append(medRow(null)));
$("pet-cancel").addEventListener("click", () => {
  $("pet-form").hidden = true;
  $("pet-new").hidden = false;
});
onSubmit("pet-form", "pet-save", "pets-message", async () => {
  const meds = [...$("pet-meds").querySelectorAll(".med")].map((row) => ({
    id: row.dataset.id, name: row.querySelector("input[type=text]").value, days: row.querySelector("select").value,
    times: [...row.querySelectorAll("input[type=time]")].map((t) => t.value).filter(Boolean),
  })).filter((med) => med.name.trim());
  const pet = { id: petEditing?.id || "", name: $("pet-name").value, kind: $("pet-kind").value,
    birthday: $("pet-birthday").value, vet_due: $("pet-vet-due").value, vet: $("pet-vet").value,
    notes: $("pet-notes").value, meds };
  showPets(await api("pets", { pet }));
  $("pet-form").hidden = true;
  return `Saved ${pet.name}`;
});

onSubmit("notes-form", "notes-add", "notes-list-message", async () => {
  showMemory(await api("memory-add", { text: $("notes-text").value, kind: "house" }));
  $("notes-text").value = "";
  return "Noted";
});
onSubmit("memory-form", "memory-add", "memory-list-message", async () => {
  showMemory(await api("memory-add", { text: $("memory-text").value }));
  $("memory-text").value = "";
  return "Remembered";
});
onSubmit("router-form", "router-save", "router-message", async () => {
  const confirm = await askPassword("BRAM will read your router's device list and firmware status. It never changes the router.");
  showRouter(await api("router", { confirm, url: $("router-url").value, key: $("router-key").value, secret: $("router-secret").value }));
  $("router-key").value = "";
  return "Connected. The security check now sees every network.";
});
onClick("router-off", "router-message", async () => {
  const confirm = await askPassword("Disconnect the router? BRAM forgets its address and key.");
  showRouter(await api("router-off", { confirm }));
  return "Disconnected";
});
onSubmit("address-form", "address-save", "address-message", async () => {
  await api("settings", { page_url: $("page-url").value });
  await loadSettings();
  return "Saved. Tapping a BRAM message opens this address.";
});
onSubmit("dashboard-form", "dashboard-save", "dashboard-message", async () => {
  const address = $("dashboard-url").value;
  await api("settings", { dashboard_url: address });
  await loadSettings();
  return address.trim() ? "Saved. Home Assistant is on the menu." : "Removed from the menu.";
});
onSubmit("frigate-form", "frigate-save", "frigate-message", async () => {
  const confirm = await askPassword("BRAM will read Frigate's cameras and events. It never changes Frigate.");
  showCameras(await api("cameras", {
    confirm, url: $("frigate-url").value, user: $("frigate-user").value, password: $("frigate-password").value,
  }));
  return "Connected. Turn on the cameras BRAM should watch.";
});
$("camera-home").addEventListener("change", () => busy($("camera-home"), "camera-message", async () => {
  showCameras(await api("camera-home", { house: $("camera-home").value }));
  return "Saved. Only that home's Home Assistant gets these cameras.";
}));
onClick("frigate-off", "frigate-message", async () => {
  const confirm = await askPassword("Disconnect Frigate? BRAM forgets its address, login, and camera choices.");
  showCameras(await api("cameras-off", { confirm }));
  return "Disconnected";
});

$("monitor-kind").addEventListener("change", () => {
  $("monitor-url").placeholder = {
    ollama: "http://HOST:11434", frigate: "https://HOST:8971", device: "HOST:80",
  }[$("monitor-kind").value] || "HOST:PORT";
});
onSubmit("monitor-form", "monitor-add", "monitor-message", async () => {
  await api("monitors", {
    kind: $("monitor-kind").value, name: $("monitor-name").value, url: $("monitor-url").value,
  });
  $("monitor-form").reset();
  await loadMonitors();
  return "Added";
});
onClick("tg-save", "tg-message", async () => {
  const confirm = await askPassword("This is where BRAM sends your alerts.");
  await api("telegram", { confirm, on: $("tg-on").checked, chat: $("tg-chat").checked, token: $("tg-token").value });
  await loadMessages();
  return "Saved";
});
onClick("tg-remove", "tg-message", async () => {
  const confirm = await askPassword("Remove the Telegram bot from BRAM?");
  await api("telegram", { confirm, remove: true });
  await loadMessages();
  return "Removed";
});
onClick("tg-link", "tg-message", async () => {
  const confirm = await askPassword("The account that opens this link will get your alerts.");
  $("tg-url").href = (await api("telegram-link", { confirm })).url;
  $("tg-link-box").hidden = false;
});
for (const [button, channel] of [["tg-test", "telegram"], ["ntfy-test", "ntfy"]]) {
  onClick(button, channel === "ntfy" ? "ntfy-message" : "tg-message", async () => {
    await api("test-message", { channel });
    return "Sent";
  });
}
onClick("ntfy-copy", "ntfy-message", async () => {
  await navigator.clipboard.writeText($("ntfy-topic").textContent);
  return "Copied";
});
onClick("ntfy-save", "ntfy-message", async () => { await saveNtfy(); return "Saved"; });
onClick("ntfy-new", "ntfy-message", async () => {
  await saveNtfy({ new_topic: true });
  return "New topic made. Subscribe to it on your phone.";
});

$("modes").addEventListener("change", () => {
  $("custom-box").hidden = personality().personality !== "custom";
});

onClick("save-personality", "personality-message", async () => {
  await api("settings", personality());
  return "Saved";
});

onClick("try", "personality-message", async () => {
  $("sample").hidden = true;
  const { text } = await api("sample", personality());
  $("sample").textContent = text || "(The model said nothing)";
  $("sample").hidden = false;
});

onSubmit("history-form", "history-save", "history-message", async () => {
  const confirm = await askPassword("This changes what BRAM remembers about your home.");
  await api("history", { confirm, on: $("history-on").checked, limit_mb: Number($("history-limit").value),
    timezone: Intl.DateTimeFormat().resolvedOptions().timeZone });
  await loadHistory();
  return $("history-on").checked ? "Saved." : "Saved. What was kept is still here until you delete it.";
});

onClick("history-start", "history-start-message", async () => {
  const confirm = await askPassword("BRAM will remember what your shared devices do, on this server.");
  await api("history", { confirm, on: true, limit_mb: Number($("history-limit").value),
    timezone: Intl.DateTimeFormat().resolvedOptions().timeZone });
  await loadHistory();
  return "On. BRAM is keeping history from now on.";
});

onClick("clean-plan", "clean-message", async () => {
  const devices = [...$("clean-devices").querySelectorAll("input:checked")].map((box) => Number(box.value));
  await api("cleanup-plan", { action: $("clean-action").value, devices, older_days: $("clean-age").value ? Number($("clean-age").value) : null });
  await loadCleanup();
  return "Check the list above, then confirm it.";
});

onClick("clean-later", "clean-message", async () => {
  await api("cleanup-later", {});
  return "I will ask again in 30 days if it is still nearly full.";
});

onClick("history-delete", "history-message", async () => {
  const confirm = await askPassword("Delete everything BRAM recorded about your devices? This cannot be undone.");
  await api("history-delete", { confirm });
  await loadHistory();
  return "Deleted.";
});

onClick("findings-refresh", "findings-message", () => loadFindings());
onClick("findings-older", "findings-message", () => loadFindings(true));
$("findings-show").addEventListener("change", () => busy($("findings-refresh"), "findings-message", () => loadFindings()));
onClick("refresh", "log-message", () => loadLog());
onClick("older", "log-message", () => loadLog(true));
$("log-kind").addEventListener("change", () => busy($("refresh"), "log-message", () => loadLog()));

onSubmit("name-form", "rename", "name-message", async () => {
  const confirm = await askPassword("Enter your password to change your username.");
  await api("username", { new: $("name-new").value, confirm });
  $("name-form").reset();
  await loadProfile();
  return "Changed. Every other device has been signed out.";
});

let factorOn = false;

function showFactor(on) {
  factorOn = on;
  $("factor-note").textContent = on
    ? "On. Signing in needs a code from your phone. To turn it off, enter a code."
    : "Off. Add a code from an authenticator app to signing in. BRAM will need this before it can control anything.";
  $("factor-start").hidden = on;
  $("factor-form").hidden = !on;
  $("factor-go").textContent = on ? "Turn off" : "Turn on";
  $("factor-setup").hidden = true;
  $("factor-secret").textContent = "";
  $("factor-qr").removeAttribute("src");
  $("factor-form").reset();
}

onClick("factor-start", "factor-message", async () => {
  const confirm = await askPassword("This adds a second step to signing in.");
  const { secret } = await api("factor-start", { confirm });
  $("factor-secret").textContent = secret;
  $("factor-qr").src = "/api/factor-qr?" + Date.now();
  $("factor-setup").hidden = $("factor-form").hidden = false;
  $("factor-start").hidden = true;
});

onSubmit("factor-form", "factor-go", "factor-message", async () => {
  const code = $("factor-code").value;
  if (factorOn) {
    const confirm = await askPassword("Turn off the second factor?");
    await api("factor-off", { confirm, code });
    $("factor-codes").hidden = true;
    showFactor(false);
    return "Turned off.";
  }
  const { recovery } = await api("factor-on", { code });
  showFactor(true);
  $("factor-recovery").textContent = recovery.join("\n");
  $("factor-codes").hidden = false;
  return "Turned on. Every other device has been signed out.";
});

onSubmit("change-form", "change", "change-message", async () => {
  const password = $("change-new").value;
  if (password !== $("change-again").value) throw new Error("The passwords do not match");
  const confirm = await askPassword("Enter your current password.");
  await api("password", { new: password, confirm });
  $("change-form").reset();
  await loadProfile();
  return "Changed. Every other device has been signed out.";
});

$("logout").addEventListener("click", async () => {
  hush();
  $("chat-log").replaceChildren();
  try { await api("logout", {}); } finally { location.assign("/ui/"); }
});

onClick("logout-others", "session-message", async () => {
  await api("logout-others", {});
  await loadProfile();
  return "Every other device has been signed out.";
});

start().catch((error) => { show("login"); say("login-message", error.message, "bad"); });

// The brain on Home: the 3D hologram, or the threads of light, for this browser.
function showBrains() {
  for (const chip of document.querySelectorAll("#brains button")) chip.classList.toggle("on", chip.dataset.brain === deck.brain());
}
for (const chip of document.querySelectorAll("#brains button")) {
  chip.addEventListener("click", () => { deck.setBrain(chip.dataset.brain); showBrains(); });
}
showBrains();
