"""Media player platform for Eclipse Music."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.media_player import (
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
    MediaType,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_ADDON_URL, DEFAULT_NAME, DOMAIN

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Eclipse Music media player entity."""
    addon_url = entry.data[CONF_ADDON_URL]
    async_add_entities([EclipseMusicMediaPlayer(hass, entry.entry_id, addon_url)])


class EclipseMusicMediaPlayer(MediaPlayerEntity):
    """Representation of an Eclipse Music player."""

    _attr_has_entity_name = True
    _attr_name = DEFAULT_NAME
    _attr_supported_features = (
        MediaPlayerEntityFeature.PLAY
        | MediaPlayerEntityFeature.PAUSE
        | MediaPlayerEntityFeature.STOP
        | MediaPlayerEntityFeature.PLAY_MEDIA
        | MediaPlayerEntityFeature.SEARCH_MEDIA
    )

    def __init__(self, hass: HomeAssistant, entry_id: str, addon_url: str) -> None:
        """Initialize the Eclipse Music player."""
        self.hass = hass
        self._attr_unique_id = f"{DOMAIN}_{entry_id}"
        self._addon_url = addon_url.rstrip("/")
        self._attr_state = MediaPlayerState.IDLE
        self._attr_media_title: str | None = None
        self._attr_media_artist: str | None = None
        self._attr_media_content_id: str | None = None
        self._attr_media_image_url: str | None = None

    async def async_play_media(
        self, media_type: MediaType | str, media_id: str, **kwargs: Any
    ) -> None:
        """Play a media item or stream URL from the Eclipse addon."""
        session = async_get_clientsession(self.hass)
        stream_url = media_id

        # If media_id is an addon track ID rather than a direct URL, resolve it
        if not media_id.startswith(("http://", "https://")):
            resolve_endpoint = f"{self._addon_url}/stream/{media_id}"
            try:
                async with session.get(resolve_endpoint) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        stream_url = data.get("url", resolve_endpoint)
                        self._attr_media_title = data.get("title", media_id)
                        self._attr_media_artist = data.get("artist")
                        self._attr_media_image_url = data.get("cover")
            except Exception as err:  # noqa: BLE001
                _LOGGER.error("Error resolving Eclipse Music track %s: %s", media_id, err)
                return

        self._attr_media_content_id = stream_url
        self._attr_state = MediaPlayerState.PLAYING
        self.async_write_ha_state()

    async def async_media_pause(self) -> None:
        """Pause playback."""
        self._attr_state = MediaPlayerState.PAUSED
        self.async_write_ha_state()

    async def async_media_play(self) -> None:
        """Resume playback."""
        if self._attr_media_content_id:
            self._attr_state = MediaPlayerState.PLAYING
            self.async_write_ha_state()

    async def async_media_stop(self) -> None:
        """Stop playback."""
        self._attr_state = MediaPlayerState.IDLE
        self.async_write_ha_state()

    async def async_search_media(
        self, query: Any
    ) -> Any:
        """Query the Eclipse addon search endpoint."""
        session = async_get_clientsession(self.hass)
        search_url = f"{self._addon_url}/search"
        params = {"q": query.search_query}
        try:
            async with session.get(search_url, params=params) as resp:
                if resp.status == 200:
                    return await resp.json()
        except Exception as err:  # noqa: BLE001
            _LOGGER.error("Error searching Eclipse Music addon: %s", err)
        return []
