import os
import tempfile
from pathlib import Path

import pytest

os.environ.pop("TOWNLIGHT_PROFILE_ROOT", None)
os.environ.pop("TOWNLIGHT_COMMS_DRAFT_DB_URL", None)
os.environ.pop("TOWNLIGHT_COMMS_STAFF_API_KEY", None)
os.environ["TOWNLIGHT_COMMS_AGENT_ACCESS_PATH"] = str(
    Path(tempfile.gettempdir())
    / "townlight-agent-access"
    / f"townlight-comms-test-{os.getpid()}.json"
)
os.environ.setdefault("TOWNLIGHT_COMMS_TESTING", "1")

import townlight_comms.main as main_module


@pytest.fixture(autouse=True)
def _reset_public_rate_limiter():
    limiter = getattr(main_module.app.state, "public_rate_limiter", None)
    if limiter is not None:
        limiter.reset()
    yield
