"""Config flow for Eclipse Music integration."""

from __future__ import annotations

import logging
from typing import Any

import aiohttp
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import CONF_ADDON_URL, DEFAULT_NAME, DOMAIN

_LOGGER = logging.getLogger(__name__)

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_ADDON_URL): str,
    }
)


async def _test_connection(hass, url: str) -> bool:
    """Validate that the Eclipse addon URL is reachable."""
    session = async_get_clientsession(hass)
    clean_url = url.rstrip("/")
    try:
        async with session.get(clean_url, timeout=aiohttp.ClientTimeout(total=10)) as resp:
            return resp.status < 500
    except Exception as err:  # noqa: BLE001
        _LOGGER.debug("Failed to connect to Eclipse addon at %s: %s", clean_url, err)
        return False


class EclipseMusicConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Eclipse Music."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            url = user_input[CONF_ADDON_URL].rstrip("/")
            if await _test_connection(self.hass, url):
                await self.async_set_unique_id(url)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=DEFAULT_NAME,
                    data={CONF_ADDON_URL: url},
                )
            errors["base"] = "cannot_connect"

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_DATA_SCHEMA,
            errors=errors,
        )
