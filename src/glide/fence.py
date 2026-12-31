"""The fence: apps Glide never captures, reads or acts on.

The list is the user's (Settings > Safety, or `fenced_apps` in the config) and
starts with the usual password managers. An entry is an app's name or its
bundle id. The Mac app leaves fenced apps out of the picture and the element
list. This side refuses to open one or to send input while one is in front, on
every path, because every path asks the safety gate.

Glide and Glider themselves can never be taken off the list: an agent that can
work its own settings can switch its own approvals off.
"""

from __future__ import annotations

import re
import sys
from collections.abc import Iterable

MAX_APPS = 64
MAX_NAME = 128

DEFAULT_FENCED = [
    "1Password",
    "com.1password.1password",
    "com.agilebits.onepassword7",
    "Bitwarden",
    "com.bitwarden.desktop",
    "Dashlane",
    "Enpass",
    "KeePassXC",
    "org.keepassxc.keepassxc",
    "Keeper Password Manager",
    "Keychain Access",
    "com.apple.keychainaccess",
    "LastPass",
    "NordPass",
    "Passwords",
    "com.apple.Passwords",
    "Proton Pass",
    "RoboForm",
    "Strongbox",
]
OWN = ("Glide", "Glider", "org.mapleai.glide", "ai.maple.glider")
_VERSION = re.compile(r"(?: v?\d+(?:\.\d+)*)+$")


def key(app: str) -> str:
    """An app's name the way the fence compares it: "/Applications/1Password 7.app"
    and "1password" are the same app."""
    name = " ".join("".join(c for c in app if c.isprintable()).split()).casefold().rstrip("/")
    name = name.rpartition("/")[2].removesuffix(".app").strip()
    return _VERSION.sub("", name) or name


def clean(apps: Iterable[str]) -> list[str]:
    """A list from a client or a config file, or ValueError."""
    out: list[str] = []
    for app in apps:
        if not isinstance(app, str) or not app.strip() or len(app) > MAX_NAME or not app.isprintable():
            raise ValueError("invalid fenced app")
        if app.strip() not in out:
            out.append(app.strip())
    if len(out) > MAX_APPS:
        raise ValueError(f"at most {MAX_APPS} fenced apps")
    return out


class Fence:
    def __init__(self, apps: Iterable[str] = DEFAULT_FENCED):
        self.apps = clean(apps)
        self._keys = {key(a) for a in self.apps}
        self._own = {key(a) for a in OWN}

    def blocks(self, *apps: str | None) -> str | None:
        """Why input for any of these names or bundle ids is refused, else None."""
        for app in apps:
            if not app or not self._names_an_app(app):
                continue
            k = key(app)
            if k in self._own:
                return "Glide does not operate itself"
            if k in self._keys:
                return f"{app} is behind your fence"
        return None

    @staticmethod
    def _names_an_app(text: str) -> bool:
        """`open` also takes web addresses and folders: "https://example.com/glide"
        and "~/code/glide" are neither Glide nor an app."""
        return ("/" not in text or text.rstrip("/").lower().endswith(".app")) and not text.lower().startswith("mailto:")

    def hidden(self, exclude: Iterable[str] = ()) -> list[str]:
        """Bundle ids the brain's own capture leaves out: `exclude` and the
        fence. Only macOS can leave an app out of a capture."""
        return [*exclude, *(self.bundle_ids() if sys.platform == "darwin" else [])]

    def bundle_ids(self) -> list[str]:
        """The entries capture can leave out by id."""
        return [a for a in self.apps if re.fullmatch(r"[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+", a)]
