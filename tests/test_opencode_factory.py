from agent_bridge.cli_pool import factory as factory_mod
from agent_bridge.cli_pool.opencode_runner import OpenCodeRunner


def test_factory_module_exports_opencode():
    assert hasattr(factory_mod, "CliFactory")
    assert OpenCodeRunner is not None