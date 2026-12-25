"""Isolated packaging/lifecycle tests, no HA instance or alarm connection."""
from __future__ import annotations

import asyncio
import importlib.util
import json
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "custom_components" / "dsc_neo_itv2"


class FakeHass:
    def __init__(self):
        self.data = {}
        self.paths = []
        self.added = []
        self.removed = []
        self.http = types.SimpleNamespace(async_register_static_paths=self.register_paths)
        self.fail_static = False
        self.fail_add = False
        self.fail_remove = False

    async def register_paths(self, paths):
        if self.fail_static:
            raise OSError("test static failure")
        self.paths.extend(paths)


def add(hass, url):
    if hass.fail_add:
        raise RuntimeError("test add failure")
    hass.added.append(url)


def remove(hass, url):
    if hass.fail_remove:
        raise RuntimeError("test remove failure")
    hass.removed.append(url)


def import_module():
    package = "mock_dsc"
    modules = {
        package: types.ModuleType(package),
        package + ".const": types.SimpleNamespace(DOMAIN="dsc_neo_itv2"),
        "homeassistant": types.ModuleType("homeassistant"),
        "homeassistant.components": types.ModuleType("homeassistant.components"),
        "homeassistant.components.frontend": types.SimpleNamespace(
            add_extra_js_url=add, remove_extra_js_url=remove
        ),
        "homeassistant.components.http": types.SimpleNamespace(
            StaticPathConfig=lambda url, directory, cache: (url, directory, cache)
        ),
        "homeassistant.core": types.SimpleNamespace(
            HomeAssistant=FakeHass, callback=lambda fn: fn
        ),
    }
    spec = importlib.util.spec_from_file_location(package + ".lcd_frontend", PACKAGE / "lcd_frontend.py")
    mod = importlib.util.module_from_spec(spec)
    modules[spec.name] = mod
    with patch.dict(sys.modules, modules):
        spec.loader.exec_module(mod)
    return mod


class BundledLCDTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.mod = import_module()
        self.hass = FakeHass()

    async def test_one_static_path_and_multiple_panels(self):
        m, h = self.mod, self.hass
        await m.async_setup_lcd(h)
        await m.async_setup_lcd(h)
        self.assertEqual(len(h.paths), 1)
        self.assertEqual(h.paths[0], (m.STATIC_URL, str(PACKAGE / "www"), False))
        self.assertTrue((PACKAGE / "www" / "dsc-lcd-card.js").is_file())
        m.async_register_lcd(h, "panel-a")
        m.async_register_lcd(h, "panel-a")
        m.async_register_lcd(h, "panel-b")
        self.assertEqual(h.added, [m.SCRIPT_URL])
        m.async_unregister_lcd(h, "panel-a")
        self.assertEqual(h.removed, [])
        m.async_unregister_lcd(h, "panel-b")
        self.assertEqual(h.removed, [m.SCRIPT_URL])
        m.async_register_lcd(h, "panel-c")
        self.assertEqual(h.added, [m.SCRIPT_URL, m.SCRIPT_URL])

    async def test_static_failure_is_nonfatal(self):
        m, h = self.mod, self.hass
        h.fail_static = True
        with self.assertLogs(m._LOGGER, "WARNING"):
            await m.async_setup_lcd(h)
        m.async_register_lcd(h, "panel-a")
        self.assertEqual(h.added, [])
        h.fail_static = False
        await m.async_setup_lcd(h)
        m.async_register_lcd(h, "panel-a")
        self.assertEqual(h.added, [m.SCRIPT_URL])

    async def test_frontend_failures_are_nonfatal(self):
        m, h = self.mod, self.hass
        await m.async_setup_lcd(h)
        h.fail_add = True
        with self.assertLogs(m._LOGGER, "WARNING"):
            m.async_register_lcd(h, "panel-a")
        h.fail_add = False
        m.async_register_lcd(h, "panel-a")
        self.assertEqual(h.added, [m.SCRIPT_URL])
        h.fail_remove = True
        with self.assertLogs(m._LOGGER, "WARNING"):
            m.async_unregister_lcd(h, "panel-a")

    def test_asset_metadata_and_compatibility_copy(self):
        m = self.mod
        manifest = json.loads((PACKAGE / "manifest.json").read_text())
        self.assertEqual(set(manifest["dependencies"]), {"frontend", "http"})
        content = (PACKAGE / "www" / "dsc-lcd-card.js").read_bytes()
        self.assertEqual(content, (ROOT / "www" / "dsc-lcd-card.js").read_bytes())
        self.assertIn(f"v{m.CARD_VERSION}".encode(), content.splitlines()[0])
        self.assertTrue(m.SCRIPT_URL.endswith(f"?v={m.CARD_VERSION}"))


if __name__ == "__main__":
    unittest.main()
