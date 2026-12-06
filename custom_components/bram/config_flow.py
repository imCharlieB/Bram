"""Pairing and entity selection."""
from __future__ import annotations

import time
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.core import callback
from homeassistant.data_entry_flow import section
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from . import printers
from .camera_watch import DEFAULT_REPEAT, describe_setup, place
from .camera_watch import RULES as CAMERA_RULES
from .checks import spoken_hour
from .client import CannotConnect, InvalidCode, pair
from .const import (
    CONF_CODE,
    CONF_DIGEST,
    CONF_ENTITIES,
    CONF_ESCALATE,
    CONF_HISTORY,
    CONF_LEARN,
    CONF_PETS,
    CONF_PHONES,
    CONF_PRINTERS,
    CONF_PRINTERS_CHOSEN,
    CONF_PRINTERS_LOOK,
    CONF_PROBLEM_WATCH,
    CONF_PROBLEMS,
    CONF_QUIET_FROM,
    CONF_QUIET_TO,
    CONF_ROOMS,
    CONF_SAFETY_PHONES,
    CONF_SECURITY,
    CONF_SECURITY_WATCH,
    CONF_WEEKEND_FROM,
    CONF_WEEKEND_TO,
    DEFAULT_DIGEST,
    DEFAULT_NIGHT_FROM,
    DEFAULT_NIGHT_TO,
    DEFAULT_OPEN_MINUTES,
    DEFAULT_PORT,
    DOMAIN,
    GROUPS,
    OPEN_TYPES,
)
from .details import room_sensors
from .discover import find, picked_as, suggest
from .feed import kind_of
from .gate import CONF_STAGE, CONF_TURNED_ON
from .house_rules import limits
from .names import name_of
from .notifier import PREFIX, phones
from .places import CONF_LOCATE, CONF_MAP
from .shared import of_devices


class BramConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors = {}
        if user_input is not None:
            host, port = user_input["host"].strip(), user_input["port"]
            try:
                data = await pair(async_get_clientsession(self.hass), host, port,
                                  user_input[CONF_CODE])
            except InvalidCode:
                errors["base"] = "invalid_code"
            except CannotConnect:
                errors["base"] = "cannot_connect"
            else:
                # Nothing is shared until the owner picks entities (F5).
                return self.async_create_entry(title="BRAM", data={
                    "host": host, "port": port, **data}, options={CONF_ENTITIES: []})
        return self.async_show_form(step_id="user", errors=errors, data_schema=vol.Schema({
            vol.Required("host"): str,
            vol.Required("port", default=DEFAULT_PORT): vol.All(int, vol.Range(1, 65535)),
            vol.Required(CONF_CODE): str,
        }))

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> BramOptionsFlow:
        return BramOptionsFlow()


class BramOptionsFlow(OptionsFlowWithReload):
    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return self.async_show_menu(step_id="init", menu_options=[
            "basic", "devices", "alerts", "watching", "learn", "control", "chat"])

    async def async_step_control(self, user_input: dict[str, Any] | None = None,
                                 ) -> ConfigFlowResult:
        """One stage at a time (F6), chosen only here, never by the server (A10). Lights only:
        nothing that runs other things, such as template lights, can be picked (A3, A7)."""
        options = dict(self.config_entry.options)
        if user_input is not None:
            stage = "lights" if user_input.get("lights_on") else "messages"
            if stage == "lights" and options.get(CONF_STAGE) != "lights":
                options[CONF_TURNED_ON] = time.time()  # the off switch starts on, once
            return self.async_create_entry(data={**options, CONF_STAGE: stage})
        return self.async_show_form(step_id="control", data_schema=vol.Schema({
            vol.Required("lights_on", default=options.get(CONF_STAGE) == "lights"): bool,
        }))

    async def async_step_devices(self, user_input: dict[str, Any] | None = None,
                                 ) -> ConfigFlowResult:
        return self.async_show_menu(step_id="devices", menu_options=[
            "suggest", "add_devices", "quick", "see", "rooms", "init"])

    _devices: list[str] = []

    async def async_step_add_devices(self, user_input: dict[str, Any] | None = None,
                                     ) -> ConfigFlowResult:
        """Devices first: BRAM keeps the readings it understands, and the owner may leave
        any of them out on the next page."""
        options = dict(self.config_entry.options)
        if user_input is not None:
            self._devices = user_input.get("devices", [])
            return await self.async_step_readings()
        return self.async_show_form(step_id="add_devices", data_schema=vol.Schema({
            vol.Optional("devices", description={"suggested_value": options.get(
                "devices", [])}): selector.DeviceSelector(
                    selector.DeviceSelectorConfig(multiple=True))}))

    async def async_step_readings(self, user_input: dict[str, Any] | None = None,
                                  ) -> ConfigFlowResult:
        options = dict(self.config_entry.options)
        before = set(of_devices(self.hass, options.get("devices", [])))
        readings = of_devices(self.hass, self._devices)
        if user_input is not None or not readings:
            kept = set(user_input.get("readings", []) if user_input else [])
            left_out = sorted(set(readings) - kept)
            # Picked one by one stays picked; what came with a device follows the device.
            single = [e for e in options.get(CONF_ENTITIES, []) if e not in before]
            chosen = single + [e for e in readings if e in kept and e not in single]
            return self.async_create_entry(data={**options, CONF_ENTITIES: chosen,
                                                 "devices": self._devices,
                                                 "left_out": left_out})
        was_out = set(options.get("left_out", []))
        names = {e: name_of(self.hass, e) for e in readings}
        return self.async_show_form(step_id="readings", data_schema=vol.Schema({
            vol.Optional("readings", default=[e for e in readings if e not in was_out]):
                cv.multi_select(names)}))

    async def async_step_watching(self, user_input: dict[str, Any] | None = None,
                                  ) -> ConfigFlowResult:
        return self.async_show_menu(step_id="watching",
                                    menu_options=["watch_ha", "watch", "comfort", "cameras",
                                                  "printers", "init"])

    async def async_step_watch_ha(self, user_input: dict[str, Any] | None = None,
                                  ) -> ConfigFlowResult:
        options = dict(self.config_entry.options)
        if user_input is not None:
            return self.async_create_entry(data={**options, **user_input})
        return self.async_show_form(step_id="watch_ha", data_schema=vol.Schema({
            vol.Required(key, default=options.get(key, False)): bool
            for key in (CONF_PROBLEM_WATCH, CONF_SECURITY_WATCH)}))

    _found: list[str] = []

    async def async_step_basic(
        self, user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Everything most people want, on one page."""
        options = dict(self.config_entry.options)
        chosen = options.get(CONF_ENTITIES, [])
        offered = suggest(self.hass, chosen)
        known = phones(self.hass)
        saved = options.get(CONF_PHONES, [])
        if user_input is not None:
            skip = user_input.pop("skip", [])
            add = [e for e in offered if e not in skip]
            if user_input.pop("summary"):
                user_input[CONF_DIGEST] = options.get(CONF_DIGEST, DEFAULT_DIGEST)
            else:
                options.pop(CONF_DIGEST, None)
            return self.async_create_entry(data={
                **options, **user_input, CONF_ENTITIES: [*chosen, *add]})
        schema = {
            vol.Required(CONF_PHONES, default=saved or (known if len(known) == 1 else [])):
                self._phone_list(sorted({*known, *saved})),
        }
        if offered:
            schema[vol.Optional("skip")] = self._picker(offered)
        # Away stays off here: it is wrong until everyone who lives there is shared.
        schema |= {vol.Required(key, default=options.get(key, True)): bool
                   for key in ("night", "left_open", "offline", CONF_PROBLEM_WATCH, CONF_HISTORY)}
        if printers.find(self.hass):
            schema[vol.Required(CONF_PRINTERS, default=options.get(CONF_PRINTERS, True))] = bool
        schema[vol.Required("summary", default=True)] = bool
        return self.async_show_form(step_id="basic", data_schema=vol.Schema(schema),
                                    description_placeholders={"found": self._names(offered)})

    # Picking what to leave out, because Home Assistant fills an emptied list of suggestions
    # back in, which would share everything the owner removed.
    @staticmethod
    def _picker(offered: list[str]) -> selector.EntitySelector:
        return selector.EntitySelector(selector.EntitySelectorConfig(
            include_entities=offered, multiple=True))

    def _names(self, offered: list[str]) -> str:
        if not offered:
            return "Nothing new to share."
        names = sorted(name_of(self.hass, e) for e in offered)
        more = f"\n- and {len(names) - 40} more" if len(names) > 40 else ""
        return "\n".join(f"- {n}" for n in names[:40]) + more

    @staticmethod
    def _phone_list(listed: list[str]) -> selector.SelectSelector:
        return selector.SelectSelector(selector.SelectSelectorConfig(multiple=True, options=[
            selector.SelectOptionDict(
                value=p, label=p.removeprefix(PREFIX).replace("_", " ").title())
            for p in listed]))

    async def async_step_quick(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors = {}
        if user_input is not None:
            chosen = self.config_entry.options.get(CONF_ENTITIES, [])
            self._found = [e for e in find(self.hass, user_input["groups"],
                                           user_input.get("areas", [])) if e not in chosen]
            if self._found:
                return await self.async_step_review()
            errors["base"] = "nothing_found"
        return self.async_show_form(step_id="quick", errors=errors, data_schema=vol.Schema({
            vol.Required(
                "groups", default=["people", "doors", "safety", "motion"],
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[g for g in GROUPS if g != "other"], multiple=True,
                    translation_key="groups",
                    mode=selector.SelectSelectorMode.LIST)),
            vol.Optional("areas"): selector.AreaSelector(
                selector.AreaSelectorConfig(multiple=True)),
        }))

    async def async_step_suggest(
        self, user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        self._found = suggest(self.hass, self.config_entry.options.get(CONF_ENTITIES, []))
        if not self._found:
            return self.async_abort(reason="nothing_to_suggest")
        return await self.async_step_review()

    async def async_step_review(
        self, user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        options = dict(self.config_entry.options)
        if user_input is not None:
            chosen = options.get(CONF_ENTITIES, [])
            # Only what was offered, less what the owner left out.
            skip = user_input.get("skip", [])
            add = [e for e in self._found if e not in skip]
            return self.async_create_entry(data={**options, CONF_ENTITIES: [*chosen, *add]})
        return self.async_show_form(
            step_id="review", description_placeholders={
                "count": str(len(self._found)), "found": self._names(self._found)},
            data_schema=vol.Schema({vol.Optional("skip"): self._picker(self._found)}))

    async def async_step_see(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        options = dict(self.config_entry.options)
        before = set(of_devices(self.hass, options.get("devices", [])))
        from_devices = [e for e in options.get(CONF_ENTITIES, []) if e in before]
        if user_input is not None:
            chosen = [e for group in GROUPS for e in user_input.get(group, [])]
            # What came with a device stays, and is changed under Add devices.
            chosen += [e for e in from_devices if e not in chosen]
            return self.async_create_entry(data={**options, CONF_ENTITIES: chosen})
        # What a device brought is under Add devices, not listed again here.
        chosen = [e for e in options.get(CONF_ENTITIES, []) if e not in before]
        kinds = {s.entity_id: picked_as(s.entity_id, kind_of(
            s.entity_id, s.attributes.get("device_class"))) for s in self.hass.states.async_all()}
        fields = {}
        for group, wanted in GROUPS.items():
            # A chosen device that is missing right now must not be dropped by saving.
            mine = [e for e in chosen if self._kind(e, kinds) in wanted]
            listed = sorted({e for e, k in kinds.items() if k in wanted} | set(mine))
            # A default would come back after the owner empties the group.
            fields[vol.Optional(group, description={"suggested_value": mine})] = (
                selector.EntitySelector(
                    selector.EntitySelectorConfig(include_entities=listed, multiple=True)))
        return self.async_show_form(step_id="see", data_schema=vol.Schema(fields))

    async def async_step_chat(
        self, user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        options = dict(self.config_entry.options)
        if user_input is not None:
            options.pop(CONF_LOCATE, None)  # an emptied list arrives as none
            return self.async_create_entry(data={**options, **user_input})
        return self.async_show_form(step_id="chat", data_schema=vol.Schema({
            **{vol.Required(key, default=options.get(key, False)): bool
               for key in (CONF_HISTORY, CONF_PROBLEMS, CONF_SECURITY)},
            vol.Optional(CONF_LOCATE, description={"suggested_value": options.get(
                CONF_LOCATE, [])}): selector.EntitySelector(selector.EntitySelectorConfig(
                    domain="person", multiple=True)),
            vol.Required(CONF_MAP, default=options.get(CONF_MAP, False)): bool}))

    async def async_step_rooms(
        self, user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Which sensor says what room a person is in."""
        options = dict(self.config_entry.options)
        people = {}
        for entity_id in options.get(CONF_ENTITIES, []):
            if entity_id.startswith("person."):
                people[name_of(self.hass, entity_id)] = entity_id
        if not people:
            return self.async_abort(reason="no_people")
        saved = options.get(CONF_ROOMS, {})
        if user_input is not None:
            return self.async_create_entry(data={**options, CONF_ROOMS: {
                people[name]: sensor for name, sensor in user_input.items() if sensor}})
        fields = {}
        for name, person in people.items():
            auto = room_sensors(self.hass, self.hass.states.get(person))
            fields[vol.Optional(name, description={
                "suggested_value": saved.get(person) or (auto[0] if auto else None)})] = (
                selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor")))
        return self.async_show_form(step_id="rooms", data_schema=vol.Schema(fields))

    async def async_step_printers(
        self, user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """A switch for each printer, so none is watched without the owner wanting it."""
        options = dict(self.config_entry.options)
        every = printers.find(self.hass)
        found = {p.name: p.id for p in every}
        if not found:
            return self.async_abort(reason="no_printers")
        # A printer with its own camera can have the owner's model check its prints (E2).
        seeing = {f"{p.name}: your model checks the print": p.id for p in every
                  if printers.camera_of(self.hass, p)}
        chosen = options.get(CONF_PRINTERS_CHOSEN, [])
        looking = options.get(CONF_PRINTERS_LOOK, [])
        if user_input is not None:
            # A printer missing right now keeps its choice.
            kept = [p for p in chosen if p not in found.values()]
            kept_look = [p for p in looking if p not in seeing.values()]
            options.pop("printers_off", None)
            on = user_input.pop(CONF_PRINTERS)
            return self.async_create_entry(data={
                **options, CONF_PRINTERS: on,
                CONF_PRINTERS_CHOSEN: kept + [found[n] for n in found if user_input.get(n)],
                CONF_PRINTERS_LOOK: kept_look + [seeing[n] for n in seeing
                                                 if user_input.get(n)]})
        return self.async_show_form(step_id="printers", data_schema=vol.Schema({
            vol.Required(CONF_PRINTERS, default=options.get(CONF_PRINTERS, False)): bool,
            **{vol.Required(name, default=device in chosen): bool
               for name, device in found.items()},
            **{vol.Required(name, default=device in looking): bool
               for name, device in seeing.items()}}))

    async def async_step_learn(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        options = dict(self.config_entry.options)
        learner = getattr(getattr(self.config_entry, "runtime_data", None), "learner", None)
        if learner is None:
            return self.async_abort(reason="not_running")
        if user_input is not None:
            if user_input.get("undo"):
                options = learner.undone(options)
            if user_input["forget"]:
                await learner.forget()
            if "checks" in user_input:
                options["checks"] = [c for c in options.get("checks", [])
                                     if c["entity_id"] in user_input["checks"]]
            if "away_on" in user_input:
                options["away_on"] = list(user_input["away_on"])
            return self.async_create_entry(data={
                **options, CONF_LEARN: user_input[CONF_LEARN],
                CONF_PETS: user_input.get(CONF_PETS, False)})
        fields = {vol.Required(CONF_LEARN, default=options.get(CONF_LEARN, False)): bool,
                  vol.Required(CONF_PETS, default=options.get(CONF_PETS, False)): bool}
        if checks := options.get("checks", []):
            labels = {c["entity_id"]: f"{name_of(self.hass, c['entity_id'])} at "
                      f"{spoken_hour(c['hour'])}" for c in checks}
            fields[vol.Optional("checks", default=list(labels))] = cv.multi_select(labels)
        if away_on := options.get("away_on", []):
            told = {e: name_of(self.hass, e) for e in away_on}
            fields[vol.Optional("away_on", default=list(told))] = cv.multi_select(told)
        if learner.data["undo"]:
            fields[vol.Required("undo", default=False)] = bool
        fields[vol.Required("forget", default=False)] = bool
        return self.async_show_form(
            step_id="learn", data_schema=vol.Schema(fields),
            description_placeholders={"nights": str(len(learner.data["nights"]))})

    async def async_step_watch(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Grouped so each switch sits with what it needs. Saved flat, as before."""
        options = dict(self.config_entry.options)
        if user_input is not None:
            flat = {k: v for part in user_input.values() if isinstance(part, dict)
                    for k, v in part.items()}
            return self.async_create_entry(data={**options, **flat})

        def switch(rule: str, on: bool = False) -> dict:
            return {vol.Required(rule, default=options.get(rule, on)): bool}

        return self.async_show_form(step_id="watch", data_schema=vol.Schema({
            vol.Required("locks"): section(vol.Schema({
                **switch("night"), **switch("offline")}), {"collapsed": False}),
            vol.Required("doors"): section(vol.Schema({
                **switch("left_open"),
                vol.Required("open_minutes", default=options.get(
                    "open_minutes", DEFAULT_OPEN_MINUTES)): vol.All(int, vol.Range(1, 1440)),
                **{k: v for kind in OPEN_TYPES for k, v in switch(kind, True).items()},
                **switch("open_night"), **switch("open_climate")}), {"collapsed": False}),
            vol.Required("away"): section(vol.Schema({
                **switch("away"), **switch("motion_away"), **switch("cooking_on", True)}),
                {"collapsed": False}),
            vol.Required("learned"): section(vol.Schema({
                **switch("unusual")}), {"collapsed": False}),
        }))

    async def async_step_comfort(self, user_input: dict[str, Any] | None = None,
                                 ) -> ConfigFlowResult:
        """Too hot, too cold, near freezing, and humid, with the home's own unit."""
        options = dict(self.config_entry.options)
        registry = er.async_get(self.hass)
        # Devices first; a reading left out alone before shows as its device.
        devices = set(options.get("comfort_skip_devices", []))
        loose = []
        for entity_id in options.get("comfort_skip", []):
            found = registry.async_get(entity_id)
            if found is not None and found.device_id:
                devices.add(found.device_id)
            else:
                loose.append(entity_id)
        if user_input is not None:
            options.pop("comfort_skip", None)
            options.pop("comfort_skip_devices", None)
            return self.async_create_entry(data={**options, **user_input})
        unit = self.hass.config.units.temperature_unit
        now = limits(unit, options)
        degrees = selector.NumberSelector(selector.NumberSelectorConfig(
            min=-40, max=140, step=1, unit_of_measurement=unit,
            mode=selector.NumberSelectorMode.BOX))
        return self.async_show_form(step_id="comfort", data_schema=vol.Schema({
            **{vol.Required(rule, default=options.get(rule, False)): bool
               for rule in ("too_hot", "too_cold", "freezing", "humid")},
            vol.Required("hot_above", default=now["hot_above"]): degrees,
            vol.Required("cold_below", default=now["cold_below"]): degrees,
            vol.Required("freeze_below", default=now["freeze_below"]): degrees,
            vol.Required("humid_above", default=now["humid_above"]): selector.NumberSelector(
                selector.NumberSelectorConfig(min=30, max=100, step=1, unit_of_measurement="%",
                                              mode=selector.NumberSelectorMode.BOX)),
            vol.Optional("comfort_skip_devices", description={
                "suggested_value": sorted(devices)}): selector.DeviceSelector(
                selector.DeviceSelectorConfig(multiple=True, entity=[
                    selector.EntityFilterSelectorConfig(
                        domain="sensor", device_class=["temperature", "humidity"]),
                    selector.EntityFilterSelectorConfig(domain="climate")])),
            vol.Optional("comfort_skip", description={
                "suggested_value": loose}): selector.EntitySelector(
                selector.EntitySelectorConfig(domain=["sensor", "climate"], multiple=True)),
        }))

    async def async_step_cameras(self, user_input: dict[str, Any] | None = None,
                                 ) -> ConfigFlowResult:
        return self.async_show_menu(step_id="cameras",
                                    menu_options=["camera_rules", "camera_pick", "watching"])

    async def async_step_camera_pick(self, user_input: dict[str, Any] | None = None,
                                     ) -> ConfigFlowResult:
        """Choose a camera to set up: its doors, its zones, and its rules."""
        names = list(getattr(self.config_entry, "runtime_data", None) and
                     self.config_entry.runtime_data.camera_names or [])
        names += [n for n in self.config_entry.options.get("camera_setup", {}) if n not in names]
        if not names:
            return self.async_abort(reason="no_cameras")
        if user_input is not None and user_input.get("camera") in names:
            self._camera = user_input["camera"]
            return await self.async_step_camera_one()
        return self.async_show_form(step_id="camera_pick", data_schema=vol.Schema({
            vol.Required("camera"): selector.SelectSelector(selector.SelectSelectorConfig(
                options=[selector.SelectOptionDict(value=n, label=place(n).capitalize())
                         for n in names])),
        }))

    async def async_step_camera_one(self, user_input: dict[str, Any] | None = None,
                                    ) -> ConfigFlowResult:
        """What this camera is set to. It is set on BRAM's page, next to its picture."""
        if user_input is not None:
            return await self.async_step_cameras()
        feed = getattr(self.config_entry, "runtime_data", None)
        watch = getattr(feed, "camera_watch", None)
        now = watch.setup(self._camera) if watch is not None else self.config_entry.options.get(
            "camera_setup", {}).get(self._camera, {})
        return self.async_show_form(step_id="camera_one", data_schema=vol.Schema({}),
                                    description_placeholders={
                                        "camera": place(self._camera),
                                        "now": describe_setup(now)})

    def _zones(self) -> list[str]:
        feed = getattr(self.config_entry, "runtime_data", None)
        return list(feed.camera_zones.get(self._camera, [])) if feed is not None else []

    async def async_step_camera_rules(self, user_input: dict[str, Any] | None = None,
                                      ) -> ConfigFlowResult:
        """Camera messages, for the cameras chosen on BRAM's page: one switch, off until turned
        on. What each camera is for, set on BRAM's page, only narrows it (A10)."""
        options = dict(self.config_entry.options)
        if user_input is not None:
            on = user_input.pop("camera_messages") is True
            return self.async_create_entry(data={**options, **user_input,
                                                 **{rule: on for rule in CAMERA_RULES}})
        return self.async_show_form(step_id="camera_rules", data_schema=vol.Schema({
            vol.Required("camera_messages", default=any(
                options.get(rule, False) for rule in CAMERA_RULES)): bool,
            vol.Required("camera_repeat", default=options.get(
                "camera_repeat", DEFAULT_REPEAT)): selector.NumberSelector(
                selector.NumberSelectorConfig(min=1, max=1440, step=1,
                                              unit_of_measurement="min",
                                              mode=selector.NumberSelectorMode.BOX)),
        }), description_placeholders={
            "frigate": "is" if "frigate" in self.hass.config.components else "is not"})

    def _kind(self, entity_id: str, kinds: dict[str, str | None]) -> str:
        """What a chosen device is, even if it is missing right now."""
        entry = er.async_get(self.hass).async_get(entity_id)
        known = entry and (entry.device_class or entry.original_device_class)
        return kinds.get(entity_id) or kind_of(entity_id, known or None) or "other"

    async def async_step_alerts(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """People and times: who is told, and when. Every page uses these hours."""
        options = dict(self.config_entry.options)
        if user_input is not None:
            # Emptied times and lists are turned off.
            for key in (CONF_QUIET_FROM, CONF_QUIET_TO, CONF_DIGEST, CONF_SAFETY_PHONES,
                        CONF_WEEKEND_FROM, CONF_WEEKEND_TO, "asleep"):
                options.pop(key, None)
            flat = {k: v for part in user_input.values() if isinstance(part, dict)
                    for k, v in part.items()}
            return self.async_create_entry(data={**options, **flat})
        only = options.get(CONF_SAFETY_PHONES, [])
        # A phone that is missing right now stays chosen.
        saved = options.get(CONF_PHONES, [])
        listed = sorted({*phones(self.hass), *saved})
        def time(key: str) -> dict:
            return {vol.Optional(key, description={"suggested_value": options.get(key)}):
                    selector.TimeSelector()}

        return self.async_show_form(step_id="alerts", data_schema=vol.Schema({
            vol.Required("who"): section(vol.Schema({
                vol.Required(CONF_PHONES, default=saved): self._phone_list(listed),
                vol.Optional(CONF_SAFETY_PHONES, description={
                    "suggested_value": only}): self._phone_list(sorted({*listed, *only})),
                vol.Required(CONF_ESCALATE, default=options.get(CONF_ESCALATE, False)): bool,
            }), {"collapsed": False}),
            vol.Required("hours"): section(vol.Schema({
                vol.Required("night_from", default=options.get(
                    "night_from", DEFAULT_NIGHT_FROM)): selector.TimeSelector(),
                vol.Required("night_to", default=options.get(
                    "night_to", DEFAULT_NIGHT_TO)): selector.TimeSelector(),
                **time(CONF_WEEKEND_FROM), **time(CONF_WEEKEND_TO),
                vol.Optional("asleep", description={"suggested_value": options.get(
                    "asleep", [])}): selector.EntitySelector(selector.EntitySelectorConfig(
                        domain=["input_boolean", "binary_sensor", "switch"], multiple=True)),
            }), {"collapsed": False}),
            vol.Required("quiet"): section(vol.Schema({
                **time(CONF_QUIET_FROM), **time(CONF_QUIET_TO),
                vol.Required("quiet_important", default=options.get(
                    "quiet_important", False)): bool,
                **time(CONF_DIGEST),
            }), {"collapsed": False}),
        }))
