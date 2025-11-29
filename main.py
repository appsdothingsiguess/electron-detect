import argparse
import os
import sys
from typing import Optional

from logging_utils import get_logger
from detector import detect_electron, DetectionResult
from process_utils import list_processes, choose_process_interactively


def _print_result(result: DetectionResult) -> None:
    """
    Print a concise summary of the detection result to stdout.
    """
    GREEN = "\033[92m"
    RED = "\033[91m"
    YELLOW = "\033[93m"
    RESET = "\033[0m"

    if result.is_electron:
        print(f"{GREEN}Electron application detected.{RESET}")
    else:
        print(f"{RED}Not detected as an Electron application.{RESET}")

    if result.indicators:
        print(f"{YELLOW}Indicators:{RESET}")
        for indicator in result.indicators:
            print(f"  - {indicator}")

    if result.errors:
        print(f"{YELLOW}Non-fatal errors during detection:{RESET}")
        for error in result.errors:
            print(f"  - {error}")


def _handle_path_mode(target: str, scan_exe_strings: bool) -> int:
    logger = get_logger()
    logger.info("Mode: path, target=%s", target)

    if not target:
        logger.error("Path mode selected but no target path provided.")
        print("Error: --target PATH is required in path mode.", file=sys.stderr)
        return 2

    normalized = os.path.abspath(target)
    if not os.path.exists(normalized):
        logger.error("Target path does not exist: %s", normalized)
        print(f"Error: Target path does not exist: {normalized}", file=sys.stderr)
        return 2

    try:
        result = detect_electron(normalized, scan_exe_strings=scan_exe_strings)
    except Exception as exc:  # defensive: catch any unexpected error
        logger.exception("Unexpected error during detection for path %s", normalized)
        print(f"Fatal error during detection: {exc}", file=sys.stderr)
        return 1

    logger.info("Detection completed for path %s, is_electron=%s", normalized, result.is_electron)
    _print_result(result)
    return 0


def _handle_process_mode(
    max_processes: int = 100,
    include_children: bool = False,
    scan_exe_strings: bool = False,
) -> int:
    logger = get_logger()
    logger.info("Mode: process")

    try:
        try:
            name_filter = input(
                "Enter part of the process name to search for (e.g., 'chrome' or 'Claude'): "
            ).strip()
        except (EOFError, KeyboardInterrupt):
            logger.info("Process name input interrupted by user.")
            print("Process selection cancelled.", file=sys.stderr)
            return 1

        if not name_filter:
            logger.warning("Empty process name filter provided.")
            print("Error: process name must not be empty.", file=sys.stderr)
            return 2

        processes = list_processes(
            max_processes=max_processes,
            name_filter=name_filter,
            include_children=include_children,
        )
    except Exception as exc:
        logger.exception("Failed to list processes.")
        print(f"Fatal error while listing processes: {exc}", file=sys.stderr)
        return 1

    if not processes:
        logger.warning("No processes available for selection after applying filter.")
        print("No running processes found matching that name.", file=sys.stderr)
        return 1

    exe_path: Optional[str] = choose_process_interactively(processes)
    if not exe_path:
        logger.info("No process selected or selection aborted by user.")
        print("No process selected; aborting.", file=sys.stderr)
        return 1

    logger.info("Selected process executable: %s", exe_path)

    try:
        result = detect_electron(exe_path, scan_exe_strings=scan_exe_strings)
    except Exception as exc:  # defensive: catch any unexpected error
        logger.exception("Unexpected error during detection for process executable %s", exe_path)
        print(f"Fatal error during detection: {exc}", file=sys.stderr)
        return 1

    logger.info("Detection completed for process executable %s, is_electron=%s", exe_path, result.is_electron)
    _print_result(result)
    return 0


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Detect whether an application is an Electron app (path or process mode)."
    )
    parser.add_argument(
        "--mode",
        choices=["path", "process"],
        required=True,
        help="Detection mode: 'path' to inspect a path, 'process' to select a running process.",
    )
    parser.add_argument(
        "--target",
        help="Path to an executable file or application directory (required in path mode).",
    )
    parser.add_argument(
        "--max-processes",
        type=int,
        default=100,
        help="Maximum number of processes to list in process mode.",
    )
    parser.add_argument(
        "--include-children",
        action="store_true",
        help="Include child processes (by default, child processes with the same name as their parent are hidden).",
    )
    parser.add_argument(
        "--scan-exe-strings",
        action="store_true",
        help="Additionally perform a limited string scan on the executable file for known Electron markers "
        "(weak heuristic, only affects indicators).",
    )
    return parser.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> int:
    logger = get_logger()
    try:
        args = parse_args(argv)

        if args.mode == "path":
            return _handle_path_mode(args.target or "", scan_exe_strings=args.scan_exe_strings)
        if args.mode == "process":
            return _handle_process_mode(
                max_processes=args.max_processes,
                include_children=args.include_children,
                scan_exe_strings=args.scan_exe_strings,
            )

        # This should not happen because argparse restricts choices.
        logger.error("Unknown mode received: %s", args.mode)
        print(f"Error: Unknown mode '{args.mode}'.", file=sys.stderr)
        return 2
    except SystemExit:
        # argparse may raise this; let it propagate normally
        raise
    except Exception as exc:  # top-level defensive catch
        logger.exception("Unhandled exception in main.")
        print(f"Unhandled error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())


