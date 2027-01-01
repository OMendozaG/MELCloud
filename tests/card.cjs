// Run with Node and playwright-core, using a local Chromium browser.
const { chromium } = require("playwright-core");
const assert = require("node:assert/strict");
const path = require("node:path");
(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.CHROME_BIN,
    headless: true,
  });
  try {
    for (const language of ["en", "es"]) {
      await testCard(browser, language);
    }
  } finally {
    await browser.close();
  }
})().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});

async function testCard(browser, language) {
  const spanish = language === "es";
  const pending = spanish ? "Pendiente" : "Pending";
  const horizontalVanes = spanish ? "Lamas horizontales" : "Horizontal vanes";
  const page = await browser.newPage({
    locale: language,
    viewport: { width: 390, height: 570 },
  });
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.setContent(
    `<html lang="${language}"><style>body{font:15px Arial;background:#eef2f6;padding:8px}ha-card{background:white;border-radius:20px;box-shadow:0 2px 6px #0001}</style><melcloud-card></melcloud-card></html>`,
  );
  await page.addScriptTag({
    path: path.resolve("custom_components/melcloud/melcloud-card.js"),
  });
  assert.equal(
    await page.evaluate(() => window.customCards[0].description),
    spanish
      ? "MELCloud · Control y confirmación de cambios"
      : "MELCloud · Control settings and confirm changes",
  );
  await page.evaluate((language) => {
    window.card = document.querySelector("melcloud-card");
    card.setConfig({ entity: "climate.test" });
    window.calls = [];
    window.attrs = {
      friendly_name: language === "es" ? "Salón" : "Living room",
      melcloud_power: true,
      temperature: 22,
      target_temp_step: 0.5,
      current_temperature: 23.1,
      min_temp: 16,
      max_temp: 31,
      hvac_modes: ["off", "heat", "cool", "dry", "fan_only", "heat_cool"],
      fan_modes: ["auto", "1", "2"],
      fan_mode: "auto",
      swing_modes: ["auto", "swing", "1_up"],
      swing_mode: "swing",
      swing_horizontal_modes: ["auto", "swing", "1_left"],
      swing_horizontal_mode: "auto",
      last_manual_control: "2026-07-14T10:05:00Z",
      last_external_manual_control: "2026-07-13T16:30:00Z",
    };
    window.send = (update = {}, state = "cool") => {
      Object.assign(attrs, update);
      card.hass = {
        language,
        config: { time_zone: "Europe/Madrid" },
        states: { "climate.test": { state, attributes: { ...attrs } } },
        callService: (...args) => {
          calls.push(args);
          return new Promise((ok, fail) => {
            window.resolve = ok;
            window.reject = fail;
          });
        },
      };
    };
    send();
  }, language);
  const text = (sel) => page.locator(sel).textContent();
  const tone = () =>
    page
      .locator("ha-card")
      .evaluate((el) => el.style.getPropertyValue("--tone"));
  const screen = async (name) => {
    if (process.env.SCREENSHOTS && language === "en")
      await page
        .locator("ha-card")
        .screenshot({ path: "dist/" + name + ".png" });
  };
  assert.equal(await text(".state"), spanish ? "Frío" : "Cool");
  assert.deepEqual(await page.locator("footer span").allTextContents(), [
    spanish ? "Último control manual" : "Last manual control",
    spanish ? "Último control manual externo" : "Last external manual control",
  ]);
  assert.deepEqual(
    await page.locator("footer time").evaluateAll((times) => times.map((t) => t.title)),
    ["2026-07-14T10:05:00Z", "2026-07-13T16:30:00Z"],
  );
  const blue = await tone();
  await screen("confirmed");
  await page.getByLabel(spanish ? "Subir" : "Increase").click();
  assert.equal(await text(".target"), "22.5°C");
  assert.equal(await text(".state"), pending);
  assert.notEqual(await tone(), blue);
  await page.evaluate(() => {
    send({ command_pending: true, temperature: 22.5 });
    resolve();
  });
  assert.equal(await text(".state"), pending);
  await screen("pending");
  await page.evaluate(() => send({ command_pending: false }));
  assert.equal(await tone(), blue);
  await screen("active");
  await page.getByLabel(horizontalVanes).selectOption("1_left");
  assert.equal(await text(".state"), pending);
  await page.evaluate(() => reject(new Error("offline")));
  assert.equal(await text(".state"), spanish ? "Sin confirmar" : "Unconfirmed");
  assert.equal(
    await page.getByLabel(horizontalVanes).inputValue(),
    "auto",
  );
  await page.getByLabel(spanish ? "Encendido / apagado" : "Power").click();
  const calls = await page.evaluate(() => calls);
  assert.deepEqual(
    calls.map((x) => x[1]),
    ["set_temperature", "set_swing_horizontal_mode", "turn_off"],
  );
  assert.equal(calls[0][2].temperature, 22.5);
  assert.equal(calls[1][2].swing_horizontal_mode, "1_left");
  await page.evaluate(() => {
    send({ melcloud_power: false }, "off");
    resolve();
  });
  assert.equal(await text(".state"), spanish ? "Apagado" : "Off");
  await page.setViewportSize({ width: 320, height: 560 });
  await page.evaluate(() => send({ last_external_manual_control: null }));
  assert.equal(
    await page.locator("footer time").last().textContent(),
    spanish ? "Sin cambios detectados" : "No changes detected",
  );
  assert.equal(
    await page
      .locator("ha-card")
      .evaluate((el) => el.scrollWidth > el.clientWidth),
    false,
  );
  assert.deepEqual(errors, []);
  await page.close();
  console.log(
    `Card controls, amber preview, cloud confirmation, rollback and mobile width passed (${language})`,
  );
}
