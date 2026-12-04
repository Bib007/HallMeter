# HallMeter

[Dansk](README.da.md) · [Calibration guide](docs/calibration.en.md) · [CSV calibration (test)](docs/multipoint.en.md) · [Roadmap](ROADMAP.md#english)

<img src="assets/logo.svg" alt="HallMeter logo" width="100">

HallMeter is a practical Windows sound-level indicator for meeting halls. It shows whether sound is too low, good or too high, with adjustable reference markers for sources such as lectern microphones and audience comments. It is not a certified sound pressure level meter.

## Sound monitoring for Kingdom Halls and JW meetings

HallMeter is an independent Windows audio/visual (AV) tool designed with Jehovah's Witnesses' congregation meetings in mind. It helps Kingdom Hall sound operators monitor microphone levels during public talks, audience comments and meeting media playback. A narrow, always-on-top meter can sit beside JW Library or Zoom, while the mobile web panel lets an AV coordinator check levels from a listening seat. HallMeter measures a selected audio input; it does not connect to JW Library, JW.org or Zoom accounts, and it does not replace the sound mixer or listening checks in the hall.

### Related resources for Kingdom Hall AV teams

- [JW.ORG](https://www.jw.org/) — official website of Jehovah's Witnesses.
- [Congregation meetings](https://www.jw.org/en/jehovahs-witnesses/meetings/) — official information about meetings at Kingdom Halls.
- [JW Library for Windows](https://www.jw.org/en/online-help/jw-library/windows/) — official help for the JW Library app.
- [Install JW Library on Windows](https://www.jw.org/en/online-help/jw-library/windows/manually-install-windows/) — official manual installation guide.
- [OnlyT](https://github.com/AntonyCorbett/OnlyT) — independent meeting timer for Kingdom Halls.
- [Find other JW tools on GitHub](https://github.com/topics/jw) · [Jehovah's Witnesses projects](https://github.com/topics/jehovahs-witnesses) · [JW Library-related projects](https://github.com/topics/jw-library).

HallMeter is independently developed. It is not official JW software and is not affiliated with or endorsed by JW.ORG, Jehovah's Witnesses or the other linked projects. The linked applications are not required dependencies or claimed integrations.

## Download

[Latest Windows release](https://github.com/Bib007/HallMeter/releases/latest)

- **HallMeter-Setup.exe:** per-user installer with optional Windows autostart and desktop shortcut.
- **HallMeter.exe:** portable version. Place it in a writable folder; settings are stored beside it.

No Python installation is required. Executables are not digitally signed.

## Get started

1. Start HallMeter. It starts hidden in the system tray; double-click the tray icon to show it.
2. Open **Settings** and select an audio input that follows the hall's loudspeaker level. The local web address and randomly generated PINs are shown there.
3. Open the web panel on a phone on a trusted local network. Sign in with the administrator PIN.
4. Follow the [two-point calibration guide](docs/calibration.en.md), set limits and reference markers, and publish the viewer panel.
5. Drag either side of the desktop window or its lower-right resize handle. Marker lines stay visible; text is shortened or hidden as needed.

Select **Language / Sprog** from the desktop or tray menu and restart HallMeter. The web panel has its own language selector and remembers the selection in the browser.

## Features

- Relative 0–100 level or approximate dB after calibration.
- Experimental multipoint CSV calibration: up to ten minutes, mobile admin recording, direct CSV upload, synchronized series and comparison graph.
- Rolling 2, 5 or 10-minute graph.
- Mobile viewer and administrator access with optional 30-day remembered login.
- Hidden startup, Windows autostart and manual publishing after calibration.
- No audio recordings. History is held in memory while the application runs.

The viewer panel is hidden after each restart. Keep port 5000 on a trusted LAN or VPN, not the public internet; HTTP traffic is not encrypted. Calibration is only a guide: the measured audio feed must follow actual loudspeaker level.

## Updates

Select **Check for updates** to open GitHub Releases when a newer stable version is available. The installer preserves the existing installation path and local settings. For portable updates, close the application and replace the executable without deleting settings.json. Never share local calibration, PINs or settings publicly.

## Development

```sh
python -m pip install -r requirements.txt
python -m unittest discover -v
python Main.py
```

GitHub Actions tests and builds the Windows executable and installer. New version numbers in version.py are published after a successful main-branch build; existing releases are not overwritten. See the [roadmap](ROADMAP.md#english) for planned phone-assisted automatic calibration.

Never commit local settings.json, session secrets, device settings, calibration or build output.
