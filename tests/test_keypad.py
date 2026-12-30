"""Simulated panel, real integration code, no network traffic."""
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

def setup(reply=0, **changes):
    got = []; c = types.SimpleNamespace(activity=MagicMock(), request_status=lambda: None, is_partition_enabled=lambda n: n in (1, 2))
    c.partitions = {n: co.PartitionState(number=n, is_ready=True, status_received=True) for n in (1, 2)}
    for k, v in changes.items(): setattr(c.partitions[2], k, v)
    trial = kt.KeypadTrial(c)
    async def send(msg):
        got.append(msgs.decode_message(*msgs.encode_message(msg)))
        trial.response(msgs.CommandResponse(command_sequence=msg.command_sequence, response_code=reply))
    conn = types.SimpleNamespace(send_message=send); c._require_connected = lambda: conn
    return got, lambda parts, mode, code="": asyncio.run(trial.execute(parts, mode, code))

class T(unittest.TestCase):
    def test_quick_arms_without_code(self):
        got, run = setup(); run([1], "quick"); m, = got
        self.assertEqual((type(m).__name__, m.partition, m.arm_mode, m.access_code), ("PartitionArm", 1, 5, ""))
    def test_code_only_lets_panel_decide(self):
        got, run = setup(); run([1], "arm", "1234"); self.assertEqual((got[0].arm_mode, got[0].access_code), (int(enums.ArmingMode.UserArm), "1234"))
    def test_code_still_required(self):
        for mode in ("arm", "disarm"):
            got, run = setup(is_armed=(mode == "disarm"))
            for bad in ("", "12", "12345"):
                with self.assertRaises(RuntimeError): run([2], mode, bad)
            self.assertEqual(got, [])
    def test_quick_never_when_armed_or_not_ready(self):
        for change in ({"is_armed": True}, {"is_ready": False}, {"is_in_alarm": True}, {"is_exit_delay": True}, {"is_entry_delay": True}, {"status_received": False}):
            got, run = setup(**change)
            with self.assertRaises(RuntimeError): run([1, 2], "quick")
            self.assertEqual(got, [], change)
    def test_quick_refuses_code(self):
        got, run = setup()
        with self.assertRaises(RuntimeError): run([1], "quick", "1234")
        self.assertEqual(got, [])
    def test_panel_refusal_is_reported(self):
        got, run = setup(reply=1)
        with self.assertRaises(RuntimeError): run([1], "quick")
        self.assertEqual(len(got), 1)
    def test_disarm_and_exit_unchanged(self):
        got, run = setup(is_armed=True); run([2], "disarm", "1234"); run([2], "exit")
        self.assertEqual([type(m).__name__ for m in got], ["PartitionDisarm", "ModuleControlPartitionQuickExit"])
    def test_versions_match(self):
        v = re.search(r'CARD_VERSION = "(.+)"', (d / "lcd_frontend.py").read_text(encoding="utf-8"))[1]
        self.assertIn(f"v{v}.", (d / "www" / "dsc-lcd-card.js").read_text(encoding="utf-8").splitlines()[0])
        json.loads((d / "manifest.json").read_text(encoding="utf-8"))
unittest.main(verbosity=1)
