Electron App Detector
======================

This is a small Windows-focused tool that helps you detect whether an application
is likely built with Electron. It supports:

- **Path mode**: inspect a given executable file or application directory.
- **Process mode**: type a process name (e.g. `chrome` or `Claude`), see a short
  list of matching processes, and pick one to inspect.

The tool uses simple filesystem heuristics and writes logs to `log.txt`.

## Requirements

- Python 3.9+ (or similar recent version)
- Windows (tool is designed and tested with Windows paths)

Install dependencies:

```bash
pip install -r requirements.txt
```

## Usage

### Path mode

Detect Electron by pointing to a file or folder:

```bash
python main.py --mode path --target "C:\\Path\\To\\App.exe"
```

or

```bash
python main.py --mode path --target "C:\\Path\\To\\AppFolder"
```

You can optionally enable an extra, weak heuristic that scans the executable
file for known Electron-related strings:

```bash
python main.py --mode path --target "C:\\Path\\To\\App.exe" --scan-exe-strings
```

### Process mode

Detect Electron for a running process:

```bash
python main.py --mode process
```

You will be prompted:

```text
Enter part of the process name to search for (e.g., 'chrome' or 'Claude'):
```

After you type part of the name, the tool:

- Lists only processes whose names contain that text.
- Skips child processes with the same name as their parent (to avoid long lists
  of renderer/helper processes such as `chrome.exe`).
- Lets you choose one by number.

To also include child processes, use:

```bash
python main.py --mode process --include-children
```

You can limit how many processes are listed:

```bash
python main.py --mode process --max-processes 50
```

You can also combine this with the optional executable string scan:

```bash
python main.py --mode process --scan-exe-strings
```

## Output

- If Electron is detected:

  - Console: **green** text `Electron application detected.`

- If Electron is not detected:

  - Console: **red** text `Not detected as an Electron application.`

- Additional details:

  - **Indicators** (yellow header): brief messages such as:
    - `Base directory for inspection: ...`
    - `Found app.asar at ...`
    - `Found electron.asar at ...`
    - `package.json dependencies contains dependency 'electron' ...`
  - **Non-fatal errors** (yellow header):
    - Parsing issues with `package.json`
    - File system access errors that did not stop detection

Console color is implemented with basic ANSI escape codes. On most modern
terminals, this works by default. If your terminal does not support colors, you
will still see the plain text messages.

## Detection heuristics

For the selected path (or the executable of the selected process), the tool:

1. Normalizes the path and determines a base directory:
   - If a file is passed, uses the file’s directory.
   - If a folder is passed, uses that folder.
2. Looks for `resources` directories:
   - `base/resources`
   - `parent_of_base/resources`
3. In each existing `resources` directory, it:
   - Checks for `app.asar` (strong indicator).
   - Checks for `electron.asar` (strong indicator).
   - Checks `resources/app/package.json`:
     - Reads it safely.
     - Looks for any dependency or devDependency whose name contains
       `"electron"` (strong indicator).
   - Optionally records any `.asar` files under `resources` (weak indicators).

4. Optionally, if `--scan-exe-strings` is enabled and the target is a file:
   - Reads up to a safe limit of bytes from the executable and searches for
     known Electron-related marker strings such as:
     - `app.asar`
     - `electron.asar`
     - `ELECTRON_RUN_AS_NODE`
   - Any hits are added as **weak indicators** from the executable scan only and
     do not, by themselves, force a positive detection.

If any strong indicator is found, the result is **Electron application
detected**. If not, the result is **Not detected as an Electron application**.

## Logging

All actions and non-fatal errors are logged to `log.txt` in the current working
directory. This includes:

- Start and end of detection.
- Selected mode and target (path or process).
- Warnings about inaccessible files or processes.
- Any unexpected exceptions (with stack traces).

The log file is appended to each time you run the tool.



