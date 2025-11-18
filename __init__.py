"""The example sensor integration."""

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

DOMAIN = "SMART"

async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry):
    """Install configuration"""
    hass.async_create_task(
            hass.config_entries.async_forward_entry_setup(entry, "sensor")
    )
    entry.async_on_unload(entry.add_update_listener(update_listener))
    return True

async def update_listener(hass: HomeAssistant, entry: ConfigEntry):
    """Update configuration"""
    await hass.config_entries.async_reload(entry.entry_id)

