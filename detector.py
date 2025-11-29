import json
import os
from dataclasses import dataclass, field
from typing import List

from logging_utils import get_logger


logger = get_logger(__name__)


@dataclass
class DetectionResult:
    is_electron: bool
    indicators: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)


def _safe_isdir(path: str, errors: List[str]) -> bool:
    try:
        return os.path.isdir(path)
    except OSError as exc:
        msg = f"Failed to check directory '{path}': {exc}"
        errors.append(msg)
        logger.warning(msg)
        return False


def _inspect_package_json(package_json_path: str, indicators: List[str], errors: List[str]) -> bool:
    """
    Inspect a package.json file for evidence of Electron usage.

    Returns True if strong evidence of Electron is found.
    """
    try:
        with open(package_json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        msg = f"Could not read or parse package.json at '{package_json_path}': {exc}"
        errors.append(msg)
        logger.warning(msg)
        return False

    indicators.append(f"Found package.json at {package_json_path}")

    electron_found = False
    for key in ("dependencies", "devDependencies"):
        deps = data.get(key)
        if isinstance(deps, dict):
            for dep_name in deps.keys():
                if "electron" in dep_name.lower():
                    electron_found = True
                    indicators.append(
                        f"package.json {key} contains dependency '{dep_name}' (suggests Electron)."
                    )
    return electron_found


def _scan_executable_for_strings(
    exe_path: str,
    indicators: List[str],
    errors: List[str],
) -> None:
    """
    Perform a limited string scan on the executable file for known Electron markers.

    This is a weak heuristic and does NOT, by itself, decide that an app is Electron.
    Findings are added to indicators only.
    """
    max_bytes = 50 * 1024 * 1024  # read at most 50 MB for safety
    markers = [
        b"app.asar",
        b"electron.asar",
        b"ELECTRON_RUN_AS_NODE",
        b"__ELECTRON__",
    ]

    try:
        size = os.path.getsize(exe_path)
    except OSError as exc:
        msg = f"Could not get size of executable '{exe_path}': {exc}"
        errors.append(msg)
        logger.warning(msg)
        return

    try:
        with open(exe_path, "rb") as f:
            data = f.read(max_bytes)
    except OSError as exc:
        msg = f"Could not read executable '{exe_path}' for string scan: {exc}"
        errors.append(msg)
        logger.warning(msg)
        return

    if size > max_bytes:
        indicators.append(
            f"Executable string scan limited to first {max_bytes} bytes "
            f"of {size} bytes (weak heuristic)."
        )

    for marker in markers:
        if marker in data:
            try:
                marker_str = marker.decode("ascii", errors="ignore")
            except Exception:
                marker_str = repr(marker)
            indicators.append(
                f"Executable contains marker string '{marker_str}' "
                "(weak Electron indicator from EXE scan)."
            )


def detect_electron(target_path: str, scan_exe_strings: bool = False) -> DetectionResult:
    """
    Detect whether the application at the given path is likely an Electron app.

    :param target_path: Path to an executable file or application directory.
    :return: DetectionResult with is_electron, indicators, and non-fatal errors.
    :raises ValueError: If the path does not exist or is not a file/directory.
    """
    indicators: List[str] = []
    errors: List[str] = []

    normalized = os.path.abspath(target_path)
    logger.info("Starting Electron detection for path: %s", normalized)

    if not os.path.exists(normalized):
        msg = f"Target path does not exist: {normalized}"
        logger.error(msg)
        raise ValueError(msg)

    if os.path.isdir(normalized):
        base_dir = normalized
    elif os.path.isfile(normalized):
        base_dir = os.path.dirname(normalized)
    else:
        msg = f"Target path is neither a file nor a directory: {normalized}"
        logger.error(msg)
        raise ValueError(msg)

    indicators.append(f"Base directory for inspection: {base_dir}")

    # Optional weak heuristic: scan the executable itself for known strings.
    if scan_exe_strings and os.path.isfile(normalized):
        _scan_executable_for_strings(normalized, indicators, errors)

    resources_candidates = [
        os.path.join(base_dir, "resources"),
        os.path.join(os.path.dirname(base_dir), "resources"),
    ]

    strong_evidence = False

    for resources_dir in resources_candidates:
        if not _safe_isdir(resources_dir, errors):
            continue

        indicators.append(f"Found resources directory: {resources_dir}")

        app_asar = os.path.join(resources_dir, "app.asar")
        if os.path.isfile(app_asar):
            strong_evidence = True
            indicators.append(f"Found app.asar at {app_asar}")

        electron_asar = os.path.join(resources_dir, "electron.asar")
        if os.path.isfile(electron_asar):
            strong_evidence = True
            indicators.append(f"Found electron.asar at {electron_asar}")

        app_dir = os.path.join(resources_dir, "app")
        if _safe_isdir(app_dir, errors):
            package_json_path = os.path.join(app_dir, "package.json")
            if os.path.isfile(package_json_path):
                if _inspect_package_json(package_json_path, indicators, errors):
                    strong_evidence = True

        # Weak evidence: any .asar files under resources (limited depth).
        try:
            for root, _dirs, files in os.walk(resources_dir):
                rel = os.path.relpath(root, resources_dir)
                # Limit recursion depth for simplicity and safety.
                if rel != os.curdir and rel.count(os.sep) > 3:
                    continue
                for name in files:
                    if name.lower().endswith(".asar"):
                        asar_path = os.path.join(root, name)
                        indicators.append(f"Found ASAR file: {asar_path}")
        except OSError as exc:
            msg = f"Error while scanning resources directory '{resources_dir}': {exc}"
            errors.append(msg)
            logger.warning(msg)

    is_electron = strong_evidence

    logger.info(
        "Electron detection completed for %s: is_electron=%s, indicators_count=%d, errors_count=%d",
        normalized,
        is_electron,
        len(indicators),
        len(errors),
    )

    return DetectionResult(is_electron=is_electron, indicators=indicators, errors=errors)


