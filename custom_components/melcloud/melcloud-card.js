// MELCloud Live • Lovelace card for the OMendozaG/home-asistant-MELCloud integration.
(() => {
  if (customElements.get("melcloud-card")) return;
  const esc = (v) =>
    String(v ?? "").replace(
      /[&<>"']/g,
      (ch) =>
        ({
          "&": "&amp;",
          "<": "&lt;",
          ">": "&gt;",
          '"': "&quot;",
          "'": "&#39;",
        })[ch],
    );
  const paths = {
    power: "M12 2v10 M6.6 5a9 9 0 1 0 10.8 0",
    fire: "M13 2c1 6-7 6-4 12-2-1-3-3-3-5-7 10 5 17 11 11 4-4 2-12-4-18Z M12 21c-3-1-3-4 0-7 0 2 4 4 1 7",
    snowflake:
      "M12 2v20M9 4l3 3 3-3M9 20l3-3 3 3M3.3 7l17.4 10M3.5 10.5l4-1-1-4M20.5 13.5l-4 1 1 4M3.3 17 20.7 7M3.5 13.5l4 1-1 4M20.5 10.5l-4-1 1-4",
    "water-percent":
      "M12 2S4.5 10 4.5 14a7.5 7.5 0 1 0 15 0C19.5 10 12 2 12 2ZM9 17l6-6M9 11h.2M15 17h.2",
    fan: "M14 12a2 2 0 1 1-4 0 2 2 0 1 1 4 0M11 10C7-1 20 1 17 6l-4 4M14 12c12 1 5 12 2 7l-3-5M11 14C4 24-1 11 5 12h5",
    autorenew:
      "M4 10a8 8 0 0 1 13-4l2 2M19 3v5h-5M20 14a8 8 0 0 1-13 4l-2-2M5 21v-5h5",
    "arrow-up-down": "M12 3v18M7 8l5-5 5 5M7 16l5 5 5-5",
    "arrow-left-right": "M3 12h18M8 7l-5 5 5 5M16 7l5 5-5 5",
    "chevron-down": "M6 9l6 6 6-6",
    "water-boiler":
      "M12 2S5 10 5 14a7 7 0 1 0 14 0C19 10 12 2 12 2ZM9 15q0 2 2 2",
    tune: "M4 7h3m4 0h9M4 17h9m4 0h3M7 7a2 2 0 1 1 4 0 2 2 0 1 1-4 0M13 17a2 2 0 1 1 4 0 2 2 0 1 1-4 0",
  };
  const icon = (key) =>
    `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${paths[key] || paths.tune}"/></svg>`;
  const domains = ["climate", "select", "number", "water_heater"];
  const modes = {
    heat: "fire",
    cool: "snowflake",
    dry: "water-percent",
    fan_only: "fan",
    heat_cool: "autorenew",
    auto: "autorenew",
  };
  const labels = {
    es: {
      description: "MELCloud · Control y confirmación de cambios",
      pending: "Pendiente",
      error: "Sin confirmar",
      off: "Apagado",
      on: "Encendido",
      power: "Encendido / apagado",
      heat: "Calor",
      cool: "Frío",
      dry: "Seco",
      fan_only: "Ventilar",
      heat_cool: "Auto",
      auto: "Auto",
      swing: "Oscilar",
      fan: "Ventilador",
      vert: "Lamas verticales",
      horiz: "Lamas horizontales",
      room: "Ambiente",
      target: "Consigna",
      flow: "Impulsión",
      curve: "Curva",
      force_hot_water: "Forzar ACS",
      mode: "Modo",
      last_manual_control: "Último control manual",
      last_external_manual_control: "Último control manual externo",
      "1_left": "1 · Izquierda",
      "5_right": "5 · Derecha",
      "1_up": "1 · Arriba",
      "5_down": "5 · Abajo",
      split: "Dividir",
      unavailable: "No disponible",
      more: "Más información",
      never: "Sin cambios detectados",
      lower: "Bajar",
      raise: "Subir",
    },
    en: {
      description: "MELCloud · Control settings and confirm changes",
      pending: "Pending",
      error: "Unconfirmed",
      off: "Off",
      on: "On",
      power: "Power",
      heat: "Heat",
      cool: "Cool",
      dry: "Dry",
      fan_only: "Fan",
      heat_cool: "Auto",
      auto: "Auto",
      swing: "Swing",
      fan: "Fan",
      vert: "Vertical vanes",
      horiz: "Horizontal vanes",
      room: "Room",
      target: "Target",
      flow: "Flow",
      curve: "Curve",
      force_hot_water: "Force hot water",
      mode: "Mode",
      last_manual_control: "Last manual control",
      last_external_manual_control: "Last external manual control",
      "1_left": "1 · Left",
      "5_right": "5 · Right",
      "1_up": "1 · Up",
      "5_down": "5 · Down",
      split: "Split",
      unavailable: "Unavailable",
      more: "More info",
      never: "No changes detected",
      lower: "Decrease",
      raise: "Increase",
    },
  };
  const labelsFor = (language) =>
    language?.startsWith("es") ? labels.es : labels.en;
  const styles = `
    :host{display:block;color:var(--primary-text-color,#202f3d);font:inherit;--soft:var(--secondary-text-color,#637283)}
    *{box-sizing:border-box}ha-card{display:block;background:var(--ha-card-background,var(--card-background-color,#fff));border-radius:var(--ha-card-border-radius,18px);padding:18px;container-type:inline-size}
    button,select{cursor:pointer;color:inherit;font:inherit;border:0;background:none}
    button:focus-visible,select:focus-visible{outline:2px solid var(--tone);outline-offset:3px}
    button{display:inline-flex;align-items:center;justify-content:center;min-height:40px;padding:0 10px}
    button:active{transform:scale(.97)}button:disabled{opacity:.42;cursor:default}
    svg{height:20px;width:20px;display:inline-flex;align-items:center;justify-content:center}
    .row,header,footer,.dial,.ramp,.modes,.setting{display:flex;align-items:center;justify-content:space-between;gap:10px}
    .title{padding:0;text-align:left;font-size:19px;font-weight:600;min-width:0;display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
    .state{display:inline-flex;gap:5px;align-items:center;color:var(--tone);font-weight:600;font-size:13px;white-space:nowrap}
    .state:before{content:"";width:7px;height:7px;background:currentColor;border-radius:50%}
    .pending .state:before{animation:pulse 1.2s ease-in-out infinite alternate}
    @keyframes pulse{to{opacity:.35}}@media(prefers-reduced-motion:reduce){*{animation:none!important}}
    .power,.step{flex:none;border-radius:50%;width:44px;height:44px;color:var(--tone);background:color-mix(in srgb,var(--tone) 12%,transparent)}
    .power.active,.modes .selected{background:var(--tone);color:white}
    .dial{padding:20px 8px;gap:4px;text-align:center}.dial .step{font-size:26px}
    .target{font-size:clamp(34px,15cqw,52px);font-weight:500;letter-spacing:-.04em;line-height:1.24;color:var(--tone);font-variant-numeric:tabular-nums}
    .target small{font-size:.52em;vertical-align:top;line-height:1.7;letter-spacing:0}
    .caption,footer{font-size:12px;color:var(--soft)}.caption{line-height:1.6}
    .modes{gap:4px;padding:4px;border-radius:16px;background:color-mix(in srgb,var(--soft) 9%,transparent);margin:0 0 12px}
    .modes button{min-width:0;flex:1;padding:7px 0;gap:4px;flex-direction:column;border-radius:12px;font-size:12px}
    .setting{position:relative;min-height:46px;font-size:14px}.setting>span{display:flex;align-items:center;gap:8px}
    .setting>span:first-child svg{color:var(--soft)}
    .value{color:var(--tone);font-weight:600}
    select{position:absolute;inset:0;opacity:0;width:100%;height:100%}.setting:focus-within{outline:2px solid var(--tone)}
    footer{border-top:1px solid var(--divider-color,#dce3e9);padding-top:13px;margin-top:8px;flex-direction:column;align-items:stretch;gap:6px}
    footer .row{flex-wrap:wrap;gap:3px 8px}footer time{margin-left:auto;font-variant-numeric:tabular-nums}
    time{font-weight:500}.unavailable{padding:20px 0;color:var(--soft)}
    @container(max-width:250px){svg{height:17px;width:17px}.setting{font-size:12px}.modes{flex-wrap:wrap}.modes button{min-width:42px}.power,.step{width:37px;height:37px}.dial{padding-inline:0}.title{font-size:15px}}
  `;

  class MelCloudCard extends HTMLElement {
    static getConfigElement() {
      return document.createElement("melcloud-card-editor");
    }
    static getStubConfig(hass) {
      return {
        entity:
          Object.keys(hass.states).find(
            (k) =>
              k.startsWith("climate.") &&
              "melcloud_power" in hass.states[k].attributes,
          ) || "",
      };
    }
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
      this.requests = new Map();
      this.shadowRoot.addEventListener("click", (e) => {
        const b = e.target.closest("button");
        if (!b || b.disabled) return;
        if (b.dataset.key === "more") {
          this.dispatchEvent(
            new CustomEvent("hass-more-info", {
              detail: { entityId: this.config.entity },
              bubbles: true,
              composed: true,
            }),
          );
          return;
        }
        this.change(b.dataset.key, b.dataset.value);
      });
      this.shadowRoot.addEventListener("change", (e) =>
        this.change(e.target.dataset.key, e.target.value),
      );
    }
    setConfig(config) {
      if (!domains.includes(config.entity?.split(".")[0]))
        throw new Error(
          "MELCloud · Select a climate, water_heater, select or number entity",
        );
      this.config = config;
      this.requests.clear();
      this.failed = false;
      this.render();
    }
    set hass(hass) {
      const prev = this.entity,
        language = this.ha?.language;
      this.ha = hass;
      this.entity = hass.states[this.config?.entity];
      if (
        prev !== this.entity ||
        language !== hass.language ||
        !this.shadowRoot.firstChild
      )
        this.render();
    }
    getCardSize() {
      return 7;
    }
    async change(key, value) {
      const { entity: id } = this.config,
        domain = id.split(".")[0];
      const methods = {
        temperature: "set_temperature",
        value: "set_value",
        option: "select_option",
        operation_mode: "set_operation_mode",
        hvac_mode: "set_hvac_mode",
        fan_mode: "set_fan_mode",
        swing_mode: "set_swing_mode",
        swing_horizontal_mode: "set_swing_horizontal_mode",
      };
      const power = key === "power";
      if (!power && !methods[key]) return;
      if (["temperature", "value"].includes(key)) value = Number(value);
      const request = { key, value };
      this.requests.set(key, request);
      this.failed = false;
      this.render();
      try {
        await this.ha.callService(domain, power ? value : methods[key], {
          entity_id: id,
          ...(power ? {} : { [key]: value }),
        });
      } catch {
        if (this.requests.get(key) === request) this.failed = true;
      } finally {
        if (this.requests.get(key) === request) this.requests.delete(key);
        this.render();
      }
    }
    render() {
      if (!this.config || !this.ha) return;
      const id = this.config.entity,
        ent = (this.entity = this.ha.states[id]),
        d = id.split(".")[0],
        a = ent?.attributes || {};
      const translations = labelsFor(this.ha.language);
      const t = (key) => translations[key] ?? key;
      const read = (k, fallback) => this.requests.get(k)?.value ?? fallback;
      const unavailable =
        !ent || ["unavailable", "unknown"].includes(ent.state);
      const tempKey = d === "number" ? "value" : "temperature";
      const temperature = Number(
        read(tempKey, d === "number" ? ent?.state : a.temperature),
      );
      const pending = this.requests.size > 0 || a.command_pending;
      const failed = !pending && (this.failed || a.command_error);
      const mode = read("hvac_mode", ent?.state);
      const on = read("power", null)
        ? read("power") === "turn_on"
        : this.requests.has("hvac_mode")
          ? mode !== "off"
          : (a.melcloud_power ?? mode !== "off");
      const tone = failed
        ? "#c33940"
        : pending
          ? "#ae6000"
          : !on
            ? "#708393"
            : mode === "heat"
              ? "#c6552b"
              : mode === "cool"
                ? "#1572be"
                : "#087d72";
      const state = unavailable
        ? "unavailable"
        : pending
          ? "pending"
          : failed
            ? "error"
            : !on
              ? "off"
              : d === "climate"
                ? mode
                : "on";
      const button = (key, value, label, content, cls = "", disabled = false) =>
        `<button class="${cls}" data-key="${key}" data-value="${esc(value)}" aria-label="${esc(label)}" ${disabled ? "disabled" : ""}>${content}</button>`;
      const setting = (key, title, symbol, options, current) =>
        !options?.length
          ? ""
          : `<label class="setting"><span>${icon(symbol)}${esc(t(title))}</span><span class="value">${esc(t(read(key, current)))}${icon("chevron-down")}</span><select data-key="${key}" aria-label="${esc(t(title))}">${options.map((v) => `<option value="${esc(v)}" ${read(key, current) === v ? "selected" : ""}>${esc(t(v))}</option>`).join("")}</select></label>`;
      const min = a.min_temp ?? a.min ?? 10,
        max = a.max_temp ?? a.max ?? 35,
        step = a.target_temp_step || a.step || 1;
      const unit = esc(
        a.unit_of_measurement ||
          this.ha.config?.unit_system?.temperature ||
          "°C",
      );
      const tempButton = (dir) =>
        button(
          tempKey,
          Number(
            Math.min(max, Math.max(min, temperature + dir * step)).toFixed(2),
          ),
          t(dir < 0 ? "lower" : "raise"),
          dir < 0 ? "−" : "+",
          "step",
          dir < 0 ? temperature <= min : temperature >= max,
        );
      const dateFormat = new Intl.DateTimeFormat(this.ha.language, {
        month: "short",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit",
        timeZone: this.ha.config?.time_zone,
      });
      const timestamp = (key) => {
        const when = a[key] && new Date(a[key]);
        const date = when && !isNaN(when) ? dateFormat.format(when) : t("never");
        return `<div class="row"><span>${t(key)}</span><time title="${esc(a[key])}">${esc(date)}</time></div>`;
      };
      const controls = `
        ${Number.isFinite(temperature) && (d === "number" || a.temperature != null) ? `<div class="dial">${tempButton(-1)}<div><div class="caption">${t("target")}</div><div class="target">${temperature}<small>${unit}</small></div>${a.current_temperature != null ? `<div class="caption">${t("room")} · ${esc(a.current_temperature)}${unit}</div>` : ""}</div>${tempButton(1)}</div>` : ""}
        ${
          a.hvac_modes?.length
            ? `<div class="modes">${a.hvac_modes
                .filter((v) => v !== "off")
                .map((v) =>
                  button(
                    "hvac_mode",
                    v,
                    t(v),
                    icon(modes[v] || "thermostat") + esc(t(v)),
                    on && mode === v ? "selected" : "",
                  ),
                )
                .join("")}</div>`
            : ""
        }
        ${setting("fan_mode", "fan", "fan", a.fan_modes, a.fan_mode)}
        ${setting("swing_mode", "vert", "arrow-up-down", a.swing_modes, a.swing_mode)}
        ${setting("swing_horizontal_mode", "horiz", "arrow-left-right", a.swing_horizontal_modes, a.swing_horizontal_mode)}
        ${setting("operation_mode", "mode", "water-boiler", a.operation_list, ent?.state)}
        ${setting("option", "mode", "tune", a.options, ent?.state)}
      `;
      const focus = this.shadowRoot.activeElement?.dataset;
      this.shadowRoot.innerHTML = `<style>${styles}</style><ha-card style="--tone:${tone}" class="${pending ? "pending" : ""}">
        <header>${button("more", "", t("more"), esc(this.config.name || a.friendly_name || id), "title")}
        <div class="row"><span class="state" role="status">${esc(t(state))}</span>
        ${["climate", "water_heater"].includes(d) ? button("power", on ? "turn_off" : "turn_on", t("power"), icon("power"), "power" + (on ? " active" : ""), unavailable) : ""}</div></header>
        ${unavailable ? "" : controls}
        <footer>${timestamp("last_manual_control")}${timestamp("last_external_manual_control")}</footer>
      </ha-card>`;
      if (focus)
        Array.from(this.shadowRoot.querySelectorAll("[data-key]"))
          .find(
            (el) =>
              el.dataset.key === focus.key &&
              (el.dataset.value === focus.value ||
                el.classList.contains("power")),
          )
          ?.focus({ preventScroll: true });
    }
  }

  class MelCloudEditor extends HTMLElement {
    setConfig(config) {
      this.config = config;
      this.update();
    }
    set hass(hass) {
      this.ha = hass;
      this.update();
    }
    update() {
      if (!this.ha || !this.config) return;
      if (!this.picker) {
        this.picker = document.createElement("ha-selector");
        this.picker.selector = {
          entity: { domain: domains, integration: "melcloud" },
        };
        this.picker.label = "MELCloud";
        this.picker.addEventListener("value-changed", (e) => {
          e.stopPropagation();
          this.dispatchEvent(
            new CustomEvent("config-changed", {
              detail: { config: { ...this.config, entity: e.detail.value } },
              bubbles: true,
              composed: true,
            }),
          );
        });
        this.append(this.picker);
      }
      this.picker.hass = this.ha;
      this.picker.value = this.config.entity;
    }
  }
  customElements.define("melcloud-card-editor", MelCloudEditor);
  customElements.define("melcloud-card", MelCloudCard);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "melcloud-card",
    name: "MELCloud Live",
    get description() {
      return labelsFor(document.documentElement.lang).description;
    },
    preview: true,
  });
})();
