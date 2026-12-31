"""Simulated panel, real integration code. Only loopback network traffic."""
import asyncio, importlib, importlib.util, json, pathlib, re, shutil, sys, tempfile, types, unittest
from unittest.mock import MagicMock
HERE = pathlib.Path(__file__).resolve().parent
class Stub(types.ModuleType):
    __path__ = []
    def __getattr__(self, name):
        if name.startswith("__"): raise AttributeError(name)
        value = (lambda f: f) if name == "callback" else MagicMock(name=name)
        setattr(self, name, value); return value
class Finder:
    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] in ("homeassistant", "voluptuous", "Crypto"): return importlib.util.spec_from_loader(name, self)
    def create_module(self, spec): return Stub(spec.name)
    def exec_module(self, m): pass
sys.meta_path.insert(0, Finder())
d = pathlib.Path(tempfile.mkdtemp()) / "nk"
shutil.copytree(HERE.parent / "custom_components" / "dsc_neo_itv2", d)
for f in d.rglob("*.py"): compile(f.read_text(encoding="utf-8"), str(f), "exec")
pkg = types.ModuleType("nk"); pkg.__path__ = [str(d)]; sys.modules["nk"] = pkg
co, kt, msgs, enums = (importlib.import_module("nk." + m) for m in ("coordinator", "keypad_trial", "dsc_itv2.messages", "dsc_itv2.enums"))

OLD = {1: 1, 2: 4, **{n: 3 for n in range(3, 9)}, **{n: 0 for n in range(9, 33)}}
NEW = {n: 0 for n in range(1, 33)} | {9: 4, 10: 3, 11: 3, 12: 3, 13: 1}

def run(answers=True, crash=False):
    """The cached config has zones 1-8, the panel now has 9-13."""
    c = object.__new__(co.DscNeoCoordinator)
    c.hass = MagicMock(); c.entry_id = "e"; c.installer_code = "0000"; c.max_zones = 32; c.max_partitions = 1; c.max_users = 0
    c.zone_definitions = dict(OLD); c.partition_enabled = {p: p == 1 for p in range(1, 9)}
    c.zone_partition_assignment = {1: list(range(1, 9))}; c.zone_labels = {1: "Zone 1"}; c.partition_labels = {1: "House"}
    c.zone_attributes_functional = {}; c.zone_attributes_physical = {}; c.zone_event_reporting = {}
    c.pgm_types = {}; c.pgm_partition_assignment = {}
    c.zones = {n: co.ZoneState(number=n) for n in range(1, 33)}; c.partitions = {}
    c.has_panel_config = True; c._force_reload_config = True
    saved, new, pruned = [], [], []
    async def save(*a): saved.append(dict(c.zone_definitions))
    c._save_cache_now = save; c._send_new_zone_signal = new.append
    c.async_prune_stale_entities = lambda: pruned.extend(n for n, v in c.zone_definitions.items() if v == 0)
    sent = []
    async def send(m):
        sent.append(type(m).__name__)
        if crash and len(sent) > 5: raise OSError("lost")
        a = getattr(m, "section_address", None)
        if not answers or not a: return
        data = {1: lambda: NEW[a[1]], 200: lambda: 1, 201: lambda: {2: 0x1F}.get(a[1], 0)}.get(a[0])
        if data: c._handle_section_read_response(types.SimpleNamespace(section_address=a, section_data=bytes([data()])))
    conn = types.SimpleNamespace(send_message=send, is_open=True, peer_addr=("x", 1))
    async def nosleep(*_): pass
    real = co.asyncio.sleep; co.asyncio.sleep = nosleep
    try: asyncio.run(c._reload_pull(conn))
    finally: co.asyncio.sleep = real
    return c, saved, new, pruned, sent

class T(unittest.TestCase):
    def test_reload_follows_dls(self):
        c, saved, new, pruned, sent = run()
        self.assertEqual([n for n in range(1, 33) if c.is_zone_enabled(n)], [9, 10, 11, 12, 13])
        self.assertEqual(c.zones_for_partition(1), [9, 10, 11, 12, 13])
        self.assertTrue(set(range(1, 9)) <= set(pruned)); self.assertEqual(saved, [NEW])
        self.assertEqual(new, [9, 10, 11, 12, 13])
        self.assertEqual(set(sent), {"ConfigurationEnter", "SectionRead", "CommandRequestMessage", "ConfigurationExit"})
    def test_no_answer_keeps_previous(self):
        c, saved, new, *_ = run(answers=False)
        self.assertEqual((c.zone_definitions, c.zone_labels, saved, new), (OLD, {1: "Zone 1"}, [], []))
        self.assertFalse(c.is_zone_enabled(20))
    def test_lost_connection_keeps_previous(self):
        c, saved, *_ = run(crash=True)
        self.assertEqual((c.zone_definitions, saved), (OLD, [])); self.assertTrue(c.has_panel_config)
class Stop(unittest.TestCase):
    def test_stop_with_connected_panel(self):
        """Real connections on 127.0.0.1: stop completes and the port can be reused."""
        srv = importlib.import_module("nk.dsc_itv2.server")
        class Conn:
            def __init__(self, codec, r, w, peer): self.w, self.r, self._closed = w, r, asyncio.Event()
            async def _run_pump(self): await self.r.read()
            async def close(self): self.w.close(); await self.w.wait_closed()
        srv.SessionCodec = lambda s: None; srv.ITv2Connection = Conn
        async def go():
            async def provider(_): return None
            a = srv.ITv2Server(provider, host="127.0.0.1", port=0); await a.start(); port = a.port
            r, w = await asyncio.open_connection("127.0.0.1", port); await asyncio.sleep(0.2)
            self.assertEqual(len(a._connections), 1)
            await asyncio.wait_for(a.stop(), 3)
            self.assertEqual(await asyncio.wait_for(r.read(), 2), b""); w.close()
            b = srv.ITv2Server(provider, host="127.0.0.1", port=port); await b.start(); await b.stop()
        asyncio.run(go())
unittest.main(verbosity=1)
