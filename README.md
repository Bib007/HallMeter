# HallMeter

<img src="assets/logo.svg" alt="HallMeter logo" width="100">

A practical Windows sound-level indicator for meeting halls. HallMeter uses the selected audio input, approximate two-point calibration and reference markers to help operators maintain consistent levels. It is not a certified sound pressure level meter.

## Download

[Latest Windows release](https://github.com/Bib007/HallMeter/releases/latest)

- **HallMeter-Setup.exe:** per-user installer with optional Windows autostart and desktop shortcut.
- **HallMeter.exe:** portable version. Place it in a writable folder; settings are stored beside it.

The executable is not digitally signed. No Python installation is required for either executable.

## Get started

1. Start HallMeter. It starts hidden in the system tray; double-click the tray icon to show it.
2. Open **Indstillinger** in the menu and choose the audio input. The local web address and randomly generated PINs are shown there.
3. Open the web panel from a phone on a trusted local network. Sign in with the administrator PIN and calibrate using two different steady speech levels and a phone sound meter.
4. Configure reference markers and level limits; release the viewer panel when ready. The panel is private again after each restart.
5. Drag either side of the desktop window or the lower-right resize handle to make it narrower. Marker lines stay visible; text is shortened or hidden as needed.

The user interface is currently in Danish. The web panel includes a rolling 2/5/10-minute graph. No audio recordings are made. Keep port 5000 on a trusted LAN or VPN, not the public internet; HTTP traffic is not encrypted. Calibration is only a guide: the measured feed must follow the actual loudspeaker level.

## Updates

The menu contains a **Kontrollér opdateringer** option which opens the GitHub release page when a newer stable version is available. The installer uses the existing AudioMeter-Sal installation path for compatibility with prior versions and preserves local settings. For portable updates, close the running program and replace only the executable. Never copy calibration or PINs between unrelated installations.

## Development

```sh
python -m pip install -r requirements.txt
python -m unittest discover -v
python Main.py
```

GitHub Actions runs tests and builds the Windows executable and installer. New version numbers in `version.py` are automatically published after a successful main-branch build; existing releases are not overwritten. A Git tag must match the version in `version.py`. Pull requests build artifacts without publishing a release.

Local `settings.json`, session secrets, device settings, calibration, build output and other local data must never be committed.
