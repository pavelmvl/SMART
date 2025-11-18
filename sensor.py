"""Platform for sensor integration."""
from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.typing import ConfigType, DiscoveryInfoType

import asyncio
import time
from dbus_next import Message, MessageType
from dbus_next.aio import MessageBus
import dbus_next.constants

def setup_platform(
    hass: HomeAssistant,
    config: ConfigType,
    add_entities: AddEntitiesCallback,
    discovery_info: DiscoveryInfoType | None = None
) -> None:
    """Set up the sensor platform."""
    add_entities([SmartSensor()])


class ExampleSensor(SensorEntity):
    """Representation of a Sensor."""

    _attr_name = "Example Temperature"
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT

    def update(self) -> None:
        """Fetch new state data for the sensor.

        This is the only method that should fetch new data for Home Assistant.
        """
        self._attr_native_value = 23

class SmartSensor(SensorEntity):
    """S.M.A.R.T info of disk, can got from udisks dbus"""

    _attr_name = "Disk Temperature"
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT

    def update(self) -> None:
        """Frtch new state of temperature"""
        self._attr_native_value = 0
        start = time.time()
        objs = asyncio.run(self.getUdisks2Data())
        devices = self.parseUdisks2(objs)
        self._attr_native_value = round(devices[0].get('SmartTemperature'), 2)
        print(devices)
        print(f'done in {time.time() - start}')

    async def getUdisks2Data(self):
        # Connect to the system D-Bus
        bus = await MessageBus(bus_type=dbus_next.constants.BusType.SYSTEM).connect()
        # Create a message to call GetManagedObjects on the UDisks2 ObjectManager
        msg = Message(
            destination='org.freedesktop.UDisks2',
            path='/org/freedesktop/UDisks2',
            interface='org.freedesktop.DBus.ObjectManager',
            member='GetManagedObjects'
        )
        # Send the message and await the reply
        reply = await bus.call(msg)
        if reply.message_type != MessageType.METHOD_RETURN:
            raise Exception("D-Bus call failed")
        managed_objects = reply.body[0]
        return managed_objects

    def parseUdisks2(self, objs):
        devices = []
        for path, interfaces in objs.items():
            #print(path, interfaces)
            if path.startswith('/org/freedesktop/UDisks2/mdraid/'):
                #print(interfaces)
                mdraidInterface = interfaces.get('org.freedesktop.UDisks2.MDRaid')
                if mdraidInterface is not None:
                    d = {}
                    mdraid = {key: value.value for key, value in mdraidInterface.items()}
                    for key in ['Name', 'Level', 'NumDevices', 'Size', 'SyncAction', 'SyncCompleted', 'SyncRate', 'SyncRemainingTime', 'Degraded', 'ChunkSize', 'Running']:
                        d[key] = mdraid.get(key)
                    for dev in mdraid.get('ActiveDevices'):
                        name = dev[0]
                        name = name.split('/')[-1]
                        state = dev[2][0]
                        d[name] = state
                    devices.append(d)
            #
            # end if mdraid
            #
            if path.startswith('/org/freedesktop/UDisks2/block_devices/'):
                d = {}
                blockInterface = interfaces.get('org.freedesktop.UDisks2.Block')
                if blockInterface is None:
                    #print(f'Skip not block: {path}')
                    continue
                if interfaces.get('org.freedesktop.UDisks2.Loop') is not None:
                    #print(f'Skip loop: {path}')
                    continue
                if interfaces.get('org.freedesktop.UDisks2.Filesystem') is not None:
                    #print(f'Skip fs: {path}')
                    continue
                if interfaces.get('org.freedesktop.UDisks2.Swapspace') is not None:
                    #print(f'Skip swap: {path}')
                    continue
                block = {key: value.value for key, value in blockInterface.items()}
                if (Id := block.get('Id')) == '':
                    #print(f'Skip {path}')
                    continue
                if (mdraidId := block.get('MDRaid')) != '/':
                    #print(f'Skip raid {path}')
                    continue
                d['Device'] = block['Device'].decode('utf-8')
                d['Size'] = block['Size']
                d['ReadOnly'] = block['ReadOnly']
                d['IdUUID'] = block['IdUUID']
                d['IdUsage'] = block['IdUsage']
                d['Id'] = Id
                driveId = block['Drive']
                #d['Drive'] = driveId
                mdraidId = block['MDRaid']
                driveInterface = objs.get(driveId)
                if driveInterface is None:
                    #print(f'Skip not drive: {path}, id: {Id}, {block}')
                    continue
                if driveInterface.get('org.freedesktop.UDisks2.Drive') is None:
                    #print(f'Skip {path}')
                    continue
                drive = {key: value.value for key, value in driveInterface.get('org.freedesktop.UDisks2.Drive').items()}
                d['Model'] = drive.get('Model')
                d['Serial'] = drive.get('Serial')
                d['RotationRate'] = drive.get('RotationRate')
                if driveInterface.get('org.freedesktop.UDisks2.Drive.Ata') is None:
                    #print(f'Skip {path}')
                    continue
                ata = {key: value.value for key, value in driveInterface.get('org.freedesktop.UDisks2.Drive.Ata').items()}
                d['SmartSupported'] = ata.get('SmartSupported')
                d['SmartEnabled'] = ata.get('SmartEnabled')
                d['SmartUpdated'] = ata.get('SmartUpdated')
                d['SmartFailing'] = ata.get('SmartFailing')
                powerOnSec = ata.get('SmartPowerOnSeconds')
                days = powerOnSec // 3600 // 24
                hour = (powerOnSec // 3600) % 24
                mins = (powerOnSec // 60) % 60
                secs = powerOnSec % 60
                d['SmartPowerOnSeconds'] = f"{days}d {hour}h {mins}m {secs}s"
                d['SmartTemperature'] = ata.get('SmartTemperature') - 273.15
                d['SmartNumAttributesFailing'] = ata.get('SmartNumAttributesFailing')
                d['SmartNumAttributesFailedInThePast'] = ata.get('SmartNumAttributesFailedInThePast')
                d['SmartNumBadSectors'] = ata.get('SmartNumBadSectors')
                d['SmartSelftestStatus'] = ata.get('SmartSelftestStatus')
                devices.append(d)
                #print("path:", path, d)
        #   else:
        #       print(f'skip not block: {path}')
        return devices
