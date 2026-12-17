"""Offline pairing tests. No cloud calls and no saved credentials."""

import threading
import unittest
from unittest.mock import Mock, patch

import boost
from xiaomi_qr import XiaomiCloudConnector


class PairingTests(unittest.TestCase):
    def test_supported_only(self):
        connector = XiaomiCloudConnector()
        self.addCleanup(connector._session.close)
        connector.get_homes = Mock(return_value={"result": {"homelist": [{"id": 1}]}})
        model = {"model": "zhimi.airpurifier.m1", "mac": "example", "token": "dummy"}
        connector.get_devices = Mock(
            return_value={
                "result": {"device_info": [model, model, dict(model, model="other", mac="other")]}
            }
        )
        self.assertEqual(len(list(connector.purifiers(threading.Event()))), 1)

    def test_cancel_before_login(self):
        stop = threading.Event()
        stop.set()
        c = XiaomiCloudConnector()
        self.addCleanup(c._session.close)
        c._timeout = 30
        self.assertFalse(c.authorize(stop))

    def test_wrong_identity_preserves_binding(self):
        settings = Mock()
        with (
            patch.object(boost.miio_lan, "MiioDevice") as device,
            patch.object(boost.vault, "store") as save,
        ):
            device.return_value.info.return_value = {
                "model": "zhimi.airpurifier.m1",
                "mac": "different",
            }
            with self.assertRaises(ValueError):
                boost.bind(settings, "10.0.0.2", "0" * 32, "expected")
            save.assert_not_called()
            settings.setValue.assert_not_called()

    def test_validated_device_only(self):
        settings = Mock()
        with (
            patch.object(boost, "address", None),
            patch.object(boost.miio_lan, "MiioDevice") as device,
            patch.object(boost.vault, "store") as save,
        ):
            device.return_value.info.return_value = {
                "model": "zhimi.airpurifier.m1",
                "mac": "selected",
            }
            device.return_value.status.return_value = {"mode": "auto", "power": "on"}
            boost.bind(settings, "10.0.0.2", "0" * 32, "selected")
            save.assert_called_once()
            settings.setValue.assert_called_once_with("address", "10.0.0.2")
