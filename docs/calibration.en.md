# Two-point calibration with a phone

[Dansk](calibration.da.md) · [Back](../README.md)

The goal is for HallMeter to follow changes in perceived hall sound level. Calibration is approximate and does not replace a certified sound pressure level meter.

## Before you start

Use HallMeter on the hall PC, a phone with a sound meter app (preferably average/LAeq or slow response), and a second computer or audio player playing steady rain sound or pink noise. Pink noise is broadband test noise. Keep levels comfortable, preferably test in an empty hall, and avoid feedback, clipping and unnecessarily loud sound.

Place the source speaker near the microphone under test, keeping distance and direction fixed. Position the phone at a representative listening seat, at typical ear height, and keep it there. It should measure the sound heard by the audience rather than sit next to the test source. Make sure direct test-source sound and background noise do not dominate.

Select a HallMeter input that follows the hall loudspeaker level. If a Zoom feed is independent of the hall master volume, HallMeter may not detect master-volume changes. Keep the master, EQ and routing fixed; adjust the test source volume or a shared channel control that changes both the meter input and loudspeaker signal. Avoid automatic gain and compression in the measured feed where possible.

## 1. Lower level

1. Open the HallMeter web panel on another device or switch between the sound meter app and browser. Sign in with the administrator PIN.
2. Play the steady sound near the microphone at a lower but clearly audible level above the background noise.
3. Wait at least 5 seconds for both readings to settle.
4. Enter the phone reading under **1 · Lower sound level**, for example 55 dB.
5. Select **Capture last 5 seconds** while the same sound continues. The digital reading is captured in dBFS.

## 2. Higher level

1. Increase the same test source or shared channel control without moving the equipment or changing the hall master.
2. Wait at least 5 seconds. Enter the higher phone reading under **2 · Higher sound level**, for example 70 dB if appropriate and comfortable.
3. Select **Capture last 5 seconds** while the level remains steady.
4. Select **Save two-point calibration**.

The example values are not targets or recommended limits. HallMeter requires a difference of at least 5 dB in the digital signal and at least 4 dB between phone readings. A clear separation helps calibration.

## 3. Check a third level

Reduce the level to a point between the two calibration readings. Check whether HallMeter approximately follows the phone. Also test normal speech. If the readings differ substantially, check routing, background noise, automatic gain and clipping. Repeat calibration as needed.

## 4. Set microphone reference markers

Test lectern, handheld and other relevant microphones one at a time. Listen to ordinary speech from several seats and choose a suitable reference for each microphone type. Save markers and adjust the low/good/high limits. Markers are guides, not separate calibration curves. A single calibration may not cover microphones with significantly different gain relationships.

Publish the web view when satisfied. Recheck calibration after changes to the mixer, microphones, amplifier, routing or master volume.

See also [NIOSH on smartphone sound meters](https://www.cdc.gov/niosh/noise/about/app.html).
