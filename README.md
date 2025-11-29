Electron App Detector
======================

This is a small Windows-focused tool that helps you detect whether an application
is likely built with Electron. It supports two modes:

- Path mode: inspect a given executable file or application directory.
- Process mode: list running processes and let you choose one to inspect.

Both modes use simple filesystem heuristics and write logs to `log.txt`.

Usage
-----

1. Create and activate a Python environment (optional but recommended).
2. Install the dependency:

```bash
pip install -r requirements.txt
```

### Path mode

```bash
python main.py --mode path --target "C:\\Path\\To\\App.exe"
```

or

```bash
python main.py --mode path --target "C:\\Path\\To\\AppFolder"
```

### Process mode

```bash
python main.py --mode process
```

You will see a numbered list of processes and will be prompted to choose one.

Heuristics
----------

For the selected path (or the executable of the selected process), the tool:

- Locates a nearby `resources` folder.
- Looks for:
  - `app.asar`
  - `electron.asar`
  - `resources/app/package.json` containing a dependency with `electron` in its name.
- Optionally records any `.asar` files found under `resources` as weak indicators.

If any strong indicators are found, the tool reports that the application is an
Electron app.

Logging
-------

All actions and non-fatal errors are logged to `log.txt` in the current working
directory. This includes:

- Start and end of detection.
- Mode and target (path or process).
- Warnings about inaccessible files or processes.


