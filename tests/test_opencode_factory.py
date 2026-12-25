from agent_bridge.cli_pool.factory import create_cli_runner
from agent_bridge.cli_pool.opencode_runner import OpenCodeRunner


def test_factory_supports_opencode_and_alias():
    r1 = create_cli_runner("opencode")
    r2 = create_cli_runner("open-code")
    assert isinstance(r1, OpenCodeRunner)
    assert isinstance(r2, OpenCodeRunner)