import importlib
import sys
import types
import pytest


@pytest.mark.parametrize(
    "module_name",
    [
        "agent_bridge.antigravity_adapter",
        "agent_bridge.cli_pool.base",
    ],
)
def test_normalize_pty_env_handles_none_and_non_strings(monkeypatch, module_name):
    # Ensure import works even if winpty is absent in headless CI
    if "winpty" not in sys.modules:
        fake_winpty = types.ModuleType("winpty")
        fake_winpty.PtyProcess = object
        monkeypatch.setitem(sys.modules, "winpty", fake_winpty)
    mod = importlib.import_module(module_name)
    normalize = getattr(mod, "_normalize_pty_env", None)
    if normalize is None:
        pytest.skip(f"_normalize_pty_env not exposed in {module_name}")

    assert normalize(None) is None
    out = normalize({"PATH": "C:\\Windows", "PORT": 8080, "EMPTY": None, "FLAG": True})
    assert out == {"PATH": "C:\\Windows", "PORT": "8080", "FLAG": "True"}
    assert all(isinstance(k, str) and isinstance(v, str) for k, v in out.items())