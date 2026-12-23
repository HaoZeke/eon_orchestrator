import os
import shutil

import pytest
from helpers import RECORDING_CLIENT, ROOT


@pytest.fixture
def project(tmp_path):
    """A working directory with the shipped configuration and the examples."""
    shutil.copytree(ROOT / "config", tmp_path / "config")
    shutil.copytree(ROOT / "examples", tmp_path / "examples")
    return tmp_path


@pytest.fixture
def recording_client(project):
    """Environment that runs RECORDING_CLIENT instead of eonclient."""
    client = project / "bin" / "eonclient"
    client.parent.mkdir()
    client.write_text(RECORDING_CLIENT)
    client.chmod(0o755)
    record = project / "record"
    record.mkdir()
    return {
        "PATH": f"{client.parent}{os.pathsep}{os.environ['PATH']}",
        "EON_RECORD": str(record),
    }
