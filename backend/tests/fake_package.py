"""Two versions of an invented package, `acme` (distribution name acme-tools)."""

_INIT_OLD = """
import warnings
import acme                      # self-referencing alias
from acme import _testing
from acme.core import (Client, Table, concat, old_name, move_me, drop_param, rename_param,
                       reorder, required, default_changed, soft, stable, gone)
from acme._speed import turbo

__deprecated_names = ["LegacyIndex"]

def __getattr__(name):
    if name in __deprecated_names:
        warnings.warn(f"acme.{name} is deprecated, use acme.Table", FutureWarning)
        from acme.core import Table
        return Table
    raise AttributeError(name)
"""

_INIT_NEW = """
import acme
from acme import _testing
from acme.core import (Client, Table, concat, new_name, drop_param, rename_param,
                       reorder, required, default_changed, soft, stable)
from acme._speed import turbo
"""

OLD = {
    "acme/__init__.py": _INIT_OLD,
    "acme/_testing.py": "import acme as pd\nimport acme\n",
    "acme/_speed.so": "",
    "acme/extra.py": "",
    "acme/core.py": '''
        import warnings

        class Table:
            def __init__(self, rows=None): ...

            def append(self, row) -> "Table":
                warnings.warn("append is deprecated. Use acme.concat instead.", FutureWarning)

            def add(self, row) -> "Table": ...

            def copy(self) -> "Table": ...

        class Client:
            def __init__(self, timeout=1): ...
            def get(self, url) -> Table: ...

        class Log:
            def append(self, line): ...

        def concat(items) -> Table: ...

        def old_name(x):
            warnings.warn("old_name has been renamed to new_name", DeprecationWarning)

        def move_me(x):
            warnings.warn("move_me has moved to acme.extra.move_me", DeprecationWarning)

        def drop_param(x, legacy=False): ...
        def rename_param(size=1): ...
        def reorder(first, second): ...
        def required(a): ...
        def default_changed(x, mode="fast"): ...
        def soft(x): ...
        def stable(x, strict=False): ...
        def gone(): ...
    ''',
}

NEW = {
    "acme/__init__.py": _INIT_NEW,
    "acme/_testing.py": "import acme as pd\nimport acme\n",
    "acme/_speed.so": "",
    "acme/extra.py": "def move_me(x): ...\n",
    "acme/core.py": '''
        import warnings

        class Table:
            def __init__(self, rows=None): ...
            def add(self, row) -> "Table": ...
            def copy(self) -> "Table": ...

        class Client:
            def __init__(self, timeout=1): ...
            def get(self, url) -> Table: ...

        class Log:
            def append(self, line): ...

        def concat(items) -> Table: ...
        def new_name(x): ...
        def drop_param(x): ...
        def rename_param(length=1): ...
        def reorder(second, first): ...
        def required(a, b): ...
        def default_changed(x, mode="slow"): ...

        def soft(x):
            warnings.warn("soft is deprecated", DeprecationWarning)

        def stable(x, strict=False): ...
    ''',
}
