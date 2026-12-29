"""Serve the bundled Lovelace card without requiring a second installation."""

import logging
from hashlib import sha256
from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.components.lovelace.const import LOVELACE_DATA, MODE_STORAGE
from homeassistant.components.lovelace.resources import ResourceStorageCollection
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import CoreState, HomeAssistant

PATH = "/melcloud/melcloud-card.js"
_LOGGER = logging.getLogger(__name__)


async def async_register_card(hass: HomeAssistant) -> None:
    """Register once during component setup, independent of the account count."""
    path = Path(__file__).with_name("melcloud-card.js")
    digest = await hass.async_add_executor_job(
        lambda: sha256(path.read_bytes()).hexdigest()[:12]
    )
    url = f"{PATH}?v={digest}"
    await hass.http.async_register_static_paths(
        [StaticPathConfig(PATH, str(path), cache_headers=False)]
    )

    async def register(_event=None):
        data = hass.data.get(LOVELACE_DATA)
        if (
            data
            and data.resource_mode == MODE_STORAGE
            and isinstance(data.resources, ResourceStorageCollection)
        ):
            try:
                resources = data.resources
                await resources.async_get_info()
                for item in resources.async_items():
                    if item["url"].split("?")[0] == PATH:
                        if item["url"] != url:
                            await resources.async_update_item(item["id"], {"url": url})
                        return
                await resources.async_create_item({"res_type": "module", "url": url})
                return
            except Exception:
                _LOGGER.warning(
                    "Unable to register MELCloud dashboard resource", exc_info=True
                )
        add_extra_js_url(hass, url)

    if hass.state is CoreState.running:
        await register()
    else:
        hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, register)
