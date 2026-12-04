# CSV multipoint calibration (test version)

[Dansk](multipoint.da.md) · [Manual calibration](calibration.en.md)

HallMeter compares raw PC dBFS readings with a phone's time series of acoustic dB readings. This is an approximate guide, not a certified sound pressure level meter.

## Prepare

- **NoiseLedger**: [iPhone](https://apps.apple.com/dk/app/id6450401003) · [Android](https://play.google.com/store/apps/details?id=cz.lapnito.noiseledger).
- **Decibel X**: [iPhone](https://apps.apple.com/dk/app/decibel-x-db-sound-level-meter/id448155923) · [Android](https://play.google.com/store/apps/details?id=com.skypaw.decibel).
- **SoundMeter X**: [iPhone](https://apps.apple.com/dk/app/soundmeter-x/id1348050232).

CSV export may require payment. Actual app-specific formats still need sample-file validation.
- Prefer one interval-level reading per second (one-second LAeq or Lp), with consistent weighting and response. Do not select cumulative Leq, min/max or a session summary.
- Place the phone at a representative listening seat and leave it there. Position a PC/speaker playing steady rain sound or pink noise near the microphone. Keep levels comfortable and avoid feedback, clipping and dominating background noise.
- The HallMeter audio input must follow the hall loudspeakers. Keep the master volume, routing and EQ fixed; vary the source volume and shared input controls that affect both the meter input and loudspeaker signal. A Zoom feed may not follow the hall master.

## Record for 2–10 minutes

1. Sign in to the web panel with the admin PIN and select **Open calibration studio**, or open **Multipoint calibration** from the PC menu to use the same local web panel. Sign in with the admin PIN; both devices share one session.
2. Select **Start new recording** in HallMeter, then switch to the phone app and start within a few seconds. PC recording continues in the background.
3. Play the steady sound at five or more distinct comfortable levels, holding each for 10–15 seconds.
4. Vary them in an irregular sequence: low, medium-high, medium, high, medium-low, high again. This helps alignment.
5. Optionally repeat with different microphones, one at a time. A common fit may not cover very different gain relationships.
6. Stop both measurements. Export the CSV to Files/Downloads, return to the HallMeter mobile panel and select **Upload to PC**. The file is transferred directly over your LAN. Select **Phone upload only** if the PC controls the test. Upload during recording and continue on the PC afterwards.

HallMeter records one energy average per second, excludes clipped, missing and very weak digital readings, and stops automatically after 10 minutes. No audio recordings are saved.

## Import and align

Upload the CSV in the mobile panel or choose it on the PC, then select the time and dB columns. Supported generic formats: comma, semicolon or tab-separated with a header row; elapsed seconds/milliseconds, Unix time, ISO date/time or HH:MM:SS. A separate date column can be selected. The file must contain timestamped sound levels, not raw audio.

Example (illustrative data only; the actual file needs at least 12 valid phone rows and varied sound levels):

```csv
elapsed_seconds,LAeq
0,54.1
1,54.3
2,54.0
```

Select **Calculate calibration**. HallMeter tests offsets within +/-120 seconds relative to the first valid reading in each series, matches whole seconds and fits stable readings. If alignment is ambiguous, disable automatic alignment and adjust the offset manually. A positive offset means the same event occurs later in the phone's relative timeline.

## Review and apply

The graph shows the phone (blue) and fitted HallMeter (green). Check transitions, the offset, stable pairs and mean absolute error. The algorithm requires sufficient overlap, at least 10 stable pairs and three input level bands; it rejects weak correlation, large residuals and ambiguous automatic alignment.

When satisfied, select **Apply calibration** and confirm. The fitted straight line replaces the old calibration only after confirmation and is saved in the existing compatible format, not a separate fit for each microphone. Verify with fresh speech and a level not included in the test. Then adjust the reference markers as needed.

The displayed error is measured on the calibration data itself, not an independent accuracy test. Phone calibration, room acoustics and routing limit accuracy. Manual two-point calibration remains available in the web panel.

## Remote player (v0.4.0 candidate)

Find the player PIN in PC settings. Open HallMeter on a device near the microphone, sign in with the player PIN and enable audio locally. Begin with low physical speaker volume and preferably an empty hall. On the PC admin page open **Player / test noise**. Set a manual level or choose Auto (10% steps for ten seconds, up to the chosen maximum and down again). Default maximum is 30%; raise it only after verifying safe levels. 100% is the maximum internally generated signal, not system volume or SPL. Keep the player page visible. A stop button and connection watchdog silence the sound on disconnect. Afterwards use a fixed source level and vary shared mixer inputs. Keep the hall master fixed.

## Troubleshooting

CSV intervals up to ten seconds are supported without fabricating samples. At least 20 valid PC seconds, 12 distinct phone timestamps, ten stable pairs and three input bands are needed, with an 8 dB digital span and 6 dB phone span. Prefer one-second intervals, several distinct levels and sufficient overlap. Check the valid/rejected PC seconds, phone points and cadence. Do not export cumulative Leq. Poor fits remain blocked. Real app exports still require validation.
