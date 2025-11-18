
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import config_validation as cv

from .const import DOMAIN

import asyncio
import time
from dbus_next import Message, MessageType
from dbus_next.aio import MessageBus
import dbus_next.constants

class SmartSensorConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        """UI configuration"""
        # Connect to the system D-Bus
        bus = await MessageBus(bus_type=dbus_next.constants.BusType.SYSTEM).connect()
        if not bus:
            return self.async_abort(reason="dbus_connect_fail")
        msg = Message(
            destination='org.freedesktop.UDisks2',
            path='/org/freedesktop/UDisks2',
            interface='org.freedesktop.DBus.ObjectManager',
            member='GetManagedObjects'
        )
        # Send the message and await the reply
        reply = await bus.call(msg)
        if reply.message_type != MessageType.METHOD_RETURN:
            return self.async_abort(reason="dbus_message_not_received")
        if user_input is not None:
            return self.async_create_entry(title="Disk Monitor", data={}, options=user_input)



