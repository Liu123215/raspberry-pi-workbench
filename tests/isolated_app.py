"""Keep application imports and home-directory state isolated per test class."""

from contextlib import contextmanager
from pathlib import Path
import sys
from unittest.mock import patch


_APP_MODULES = (
    'backend', 'update_service', 'workbench_extra', 'extras_v2', 'fan_control'
)


@contextmanager
def isolated_app(home):
    # These modules cache paths and settings at import time. Importing another
    # test suite first must not make a fixture reuse the real user's paths.
    previous = {name: sys.modules.pop(name) for name in _APP_MODULES
                if name in sys.modules}
    try:
        with patch.object(Path, 'home', return_value=home):
            yield
    finally:
        for name in _APP_MODULES:
            sys.modules.pop(name, None)
        sys.modules.update(previous)
