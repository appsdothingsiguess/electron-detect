from dataclasses import dataclass
from typing import List, Optional

import psutil

from logging_utils import get_logger


logger = get_logger(__name__)


@dataclass
class ProcessInfo:
    index: int
    pid: int
    name: str
    exe: str


def list_processes(
    max_processes: int = 100,
    name_filter: Optional[str] = None,
    include_children: bool = False,
) -> List[ProcessInfo]:
    """
    List running processes with executable paths.

    Returns a list of ProcessInfo objects limited to max_processes entries.
    Processes without an accessible executable path are skipped.
    """
    results: List[ProcessInfo] = []
    name_filter_lower = name_filter.lower() if name_filter else None
    index = 1

    for proc in psutil.process_iter(attrs=["pid", "name", "exe"]):
        if len(results) >= max_processes:
            break
        try:
            info = proc.info
            pid = int(info.get("pid", -1))
            name = str(info.get("name") or "")
            exe = info.get("exe") or ""

            if name_filter_lower and name_filter_lower not in name.lower():
                continue

            # Skip processes without a usable executable path.
            if not exe:
                continue

            # By default, avoid listing child processes that have the same name
            # as their parent (e.g., many chrome.exe renderer processes).
            if not include_children:
                try:
                    parent = proc.parent()
                    if parent is not None and parent.name().lower() == name.lower():
                        continue
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                    # If we cannot inspect the parent, fall back to including the process.
                    pass
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess) as exc:
            logger.warning("Skipping process due to access issue: %s", exc)
            continue
        except Exception as exc:  # defensive
            logger.warning("Unexpected error while reading process info: %s", exc)
            continue

        results.append(ProcessInfo(index=index, pid=pid, name=name, exe=exe))
        index += 1

    logger.info(
        "Listed %d processes with executable paths (filter=%r, include_children=%s).",
        len(results),
        name_filter,
        include_children,
    )
    return results


def choose_process_interactively(processes: List[ProcessInfo]) -> Optional[str]:
    """
    Present a simple numbered list of processes and let the user choose one.

    :param processes: List of ProcessInfo to choose from.
    :return: Executable path of the chosen process, or None if selection is aborted/invalid.
    """
    if not processes:
        print("No processes available to select.")
        return None

    print("Select a process to inspect:")
    for p in processes:
        # Truncate long paths for readability in the console.
        exe_display = p.exe
        max_len = 80
        if len(exe_display) > max_len:
            exe_display = "..." + exe_display[-(max_len - 3) :]
        print(f"{p.index}. PID {p.pid} - {p.name} - {exe_display}")

    try:
        selection_raw = input("Enter the number of the process to inspect (or press Enter to cancel): ").strip()
    except (EOFError, KeyboardInterrupt):
        logger.info("Process selection cancelled by user input interruption.")
        return None

    if not selection_raw:
        logger.info("Process selection cancelled by empty input.")
        return None

    if not selection_raw.isdigit():
        logger.warning("Invalid selection (not a number): %s", selection_raw)
        print("Invalid selection: please enter a number.", end="\n")
        return None

    selection = int(selection_raw)
    if selection < 1 or selection > len(processes):
        logger.warning("Selection out of range: %d", selection)
        print("Invalid selection: number out of range.", end="\n")
        return None

    chosen = processes[selection - 1]
    logger.info("User selected process PID %d (%s) with executable %s", chosen.pid, chosen.name, chosen.exe)
    return chosen.exe


