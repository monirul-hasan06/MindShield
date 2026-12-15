"""Discover launchable Windows applications for the App Lock screen."""

from __future__ import annotations

import os
import re
import winreg
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class InstalledApp:
    """A Windows application discovered from a shortcut or uninstall entry."""

    name: str
    executable_path: str


def list_installed_apps() -> list[InstalledApp]:
    """Return de-duplicated apps visible to the current Windows user."""
    discovered: dict[str, InstalledApp] = {}
    for shortcut in _shortcut_paths():
        target = _shortcut_target(shortcut)
        if target:
            discovered.setdefault(
                target.casefold(), InstalledApp(shortcut.stem, target)
            )
    for name, target in _registry_apps():
        discovered.setdefault(target.casefold(), InstalledApp(name, target))
    return sorted(discovered.values(), key=lambda app: app.name.casefold())


def _shortcut_paths() -> list[Path]:
    roots = {
        Path(os.environ.get("PROGRAMDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs",
        Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs",
        Path(os.environ.get("USERPROFILE", "")) / "Desktop",
        Path(os.environ.get("PUBLIC", "")) / "Desktop",
    }
    paths: list[Path] = []
    for root in roots:
        if root.is_dir():
            paths.extend(root.rglob("*.lnk"))
    return paths


def _shortcut_target(shortcut: Path) -> str | None:
    try:
        from win32com.client import Dispatch
        target = Dispatch("WScript.Shell").CreateShortcut(str(shortcut)).Targetpath
    except (ImportError, OSError, RuntimeError):
        return None
    return _valid_executable(target)


def _registry_apps() -> list[tuple[str, str]]:
    locations = (
        (winreg.HKEY_CURRENT_USER, winreg.KEY_WOW64_32KEY),
        (winreg.HKEY_CURRENT_USER, winreg.KEY_WOW64_64KEY),
        (winreg.HKEY_LOCAL_MACHINE, winreg.KEY_WOW64_32KEY),
        (winreg.HKEY_LOCAL_MACHINE, winreg.KEY_WOW64_64KEY),
    )
    results: list[tuple[str, str]] = []
    for hive, view in locations:
        try:
            with winreg.OpenKey(
                hive,
                r"Software\Microsoft\Windows\CurrentVersion\Uninstall",
                0,
                winreg.KEY_READ | view,
            ) as uninstall:
                for index in range(winreg.QueryInfoKey(uninstall)[0]):
                    try:
                        with winreg.OpenKey(uninstall, winreg.EnumKey(uninstall, index)) as entry:
                            name = _registry_value(entry, "DisplayName")
                            target = _registry_executable(entry)
                            if name and target:
                                results.append((name, target))
                    except OSError:
                        continue
        except OSError:
            continue
    return results


def _registry_executable(entry) -> str | None:
    icon = _registry_value(entry, "DisplayIcon")
    if icon:
        icon = re.sub(r",-?\d+$", "", icon).strip().strip('"')
        target = _valid_executable(os.path.expandvars(icon))
        if target:
            return target
    location = _registry_value(entry, "InstallLocation")
    if location:
        folder = Path(os.path.expandvars(location.strip('"')))
        if folder.is_dir():
            for candidate in sorted(folder.glob("*.exe")):
                target = _valid_executable(str(candidate))
                if target:
                    return target
    return None


def _registry_value(entry, name: str) -> str:
    try:
        value, _ = winreg.QueryValueEx(entry, name)
    except OSError:
        return ""
    return value if isinstance(value, str) else ""


def _valid_executable(candidate: str | None) -> str | None:
    if not candidate:
        return None
    path = Path(os.path.expandvars(candidate.strip().strip('"')))
    if path.suffix.casefold() != ".exe" or not path.is_file():
        return None
    return str(path.resolve())
