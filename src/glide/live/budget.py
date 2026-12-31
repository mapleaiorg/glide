"""What Live has cost today, and the daily limit that ends it.

One small file in Glide's data folder, `live-spend.json`: the local date and
the dollars spent on it. Nothing else is written and nothing leaves the
computer.
"""

from __future__ import annotations

import json
import math
import os
import tempfile
from collections.abc import Callable
from datetime import date
from pathlib import Path

FILE = "live-spend.json"
WARN_AT = 0.8


class LiveBudget:
    def __init__(self, folder: str | Path, cap_usd: float, today: Callable[[], date] = date.today):
        self.path = Path(folder) / FILE
        self.cap = cap_usd if math.isfinite(cap_usd) and cap_usd >= 0 else 0.0
        self.today = today
        self.warned = False

    def _read(self) -> float:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            usd = float(data["usd"]) if data["date"] == self.today().isoformat() else 0.0
        except FileNotFoundError:
            return 0.0
        except (OSError, ValueError, KeyError, TypeError):
            # A file nobody can read must not hand out a fresh allowance.
            return self.cap
        return usd if math.isfinite(usd) and usd >= 0 else self.cap

    @property
    def spent(self) -> float:
        return self._read()

    def add(self, usd: float) -> float:
        """Count `usd` more for today and return today's total."""
        total = self._read() + max(0.0, usd)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, name = tempfile.mkstemp(dir=self.path.parent, prefix=FILE + ".")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump({"date": self.today().isoformat(), "usd": round(total, 6)}, fh)
            os.replace(name, self.path)
        except BaseException:
            Path(name).unlink(missing_ok=True)
            raise
        return total

    @property
    def used_up(self) -> bool:
        return self.cap > 0 and self._read() >= self.cap

    def why(self) -> str:
        return (
            f"Live has used today's limit of ${self.cap:.2f}. It is back tomorrow. "
            "You can raise the limit in Settings, or keep talking with speech on this computer, which is free."
        )

    def warning(self) -> str | None:
        """Said once, when most of today's allowance is gone."""
        spent = self._read()
        if self.warned or self.cap <= 0 or not WARN_AT * self.cap <= spent < self.cap:
            return None
        self.warned = True
        return f"Live has used ${spent:.2f} of today's ${self.cap:.2f}."
