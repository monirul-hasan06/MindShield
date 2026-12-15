"""Discover launchable Windows applications for the app-blocking screen."""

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
            _add(discovered, shortcut.stem, target)
    for name, candidate in _registry_apps():
        _add(discovered, name, candidate)
    return sorted(discovered.values(), key=lambda app: app.name.casefold())


def _shortcut_paths() -> list[Path]:
    roots = {
        Path(os.environ.get("PROGRAMDATA", ""))
        / "Microsoft" / "Windows" / "Start Menu" / "Programs",
        Path(os.environ.get("APPDATA", ""))
        / "Microsoft" / "Windows" / "Start Menu" / "Programs",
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
                            candidate = _registry_executable(entry)
                            if name and candidate:
                                results.append((name, candidate))
                    except OSError:
                        continue
        except OSError:
            continue
    return results


def _registry_executable(entry: winreg.HKEYType) -> str | None:
    for value_name in ("DisplayIcon", "InstallLocation"):
        value = _registry_value(entry, value_name)
        if not value:
            continue
        if value_name == "InstallLocation":
            folder = Path(os.path.expandvars(value.strip('"')))
            if folder.is_dir():
                candidates = sorted(folder.glob("*.exe"))
                if candidates:
                    return _valid_executable(str(candidates[0]))
        else:
            value = re.sub(r",-?\d+$", "", value).strip().strip('"')
            candidate = _valid_executable(os.path.expandvars(value))
            if candidate:
                return candidate
    return None


def _registry_value(entry: winreg.HKEYType, name: str) -> str:
    try:
        value, _ = winreg.QueryValueEx(entry, name)
    except OSError:
        return ""
    return value if isinstance(value, str) else ""


def _valid_executable(candidate: str | None) -> str | None:
    if not candidate:
        return None
    path = Path(os.path.expandvars(candidate.strip().strip('"')))
    return str(path.resolve()) if path.suffix.casefold() == ".exe" and path.is_file() else None


def _add(discovered: dict[str, InstalledApp], name: str, executable_path: str) -> None:
    key = executable_path.casefold()
    if key not in discovered:
        discovered[key] = InstalledApp(name=name.strip() or Path(executable_path).stem, executable_path=executable_path)
