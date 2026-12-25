"""Optional bundled dashboard card; independent of alarm communication."""
from __future__ import annotations

import logging
from pathlib import Path
from dataclasses import dataclass, field

from homeassistant.components.frontend import add_extra_js_url, remove_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant, callback

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)
# Serve only the packaged static directory, never HA configuration files.
STATIC_URL = f"/{DOMAIN}/lcd"
STATIC_DIR = Path(__file__).parent / "www"
CARD_VERSION = "1.2.0"
SCRIPT_URL = f"{STATIC_URL}/dsc-lcd-card.js?v={CARD_VERSION}"
DATA_KEY = f"{DOMAIN}_lcd_frontend"


@dataclass
class _FrontendState:
    ready: bool = False
    entries: set[str] = field(default_factory=set)


async def async_setup_lcd(hass: HomeAssistant) -> None:
    """Register one static path per Core run, without blocking alarm setup."""
    state = hass.data.setdefault(DATA_KEY, _FrontendState())
    if state.ready:
        return
    try:
        await hass.http.async_register_static_paths(
            [StaticPathConfig(STATIC_URL, str(STATIC_DIR), False)]
        )
    except Exception:
        _LOGGER.warning("DSC LCD card static path could not be registered", exc_info=True)
        return
    state.ready = True


@callback
def async_register_lcd(hass: HomeAssistant, entry_id: str) -> None:
    """Register the module once while at least one configured panel is loaded."""
    state = hass.data.get(DATA_KEY)
    if state is None or not state.ready or entry_id in state.entries:
        return
    try:
        if not state.entries:
            add_extra_js_url(hass, SCRIPT_URL)
    except Exception:
        _LOGGER.warning("DSC LCD card could not be loaded in the frontend", exc_info=True)
        return
    state.entries.add(entry_id)


@callback
def async_unregister_lcd(hass: HomeAssistant, entry_id: str) -> None:
    """Keep the bundled card until the last registered panel is unloaded."""
    state = hass.data.get(DATA_KEY)
    if state is None or entry_id not in state.entries:
        return
    state.entries.discard(entry_id)
    if state.entries:
        return
    try:
        remove_extra_js_url(hass, SCRIPT_URL)
    except Exception:
        _LOGGER.warning("DSC LCD card could not be removed from the frontend", exc_info=True)
