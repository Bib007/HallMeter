# Roadmap / Udviklingsplan

[English](#english) · [Dansk](#dansk)

## English

### Available

- Manual two-point calibration using a phone sound meter.
- Desktop and mobile indicators, reference markers, history graph, hidden startup and Windows autostart.
- Danish and English interface and documentation.

### In testing: CSV multipoint calibration

Record up to ten minutes of raw PC levels and upload a phone CSV directly from the mobile admin panel. Automatic alignment, robust regression, quality checks and comparison preview are implemented in the v0.3.0 test branch. Actual phone export formats and meeting-hall measurements still need validation. [Guide](docs/multipoint.en.md).

### In testing: shared calibration and remote player (v0.4.0)

Shared PC/mobile calibration session, conflict protection, phone upload-only mode, sparse CSV alignment and a remotely controlled generated noise player with manual and automatic levels.

### Planned: phone-assisted automatic calibration

**Status: planned / technical feasibility to be investigated; not implemented.**

The goal is to use the phone microphone directly from the HallMeter web interface, without switching between a separate sound meter app and the browser. The operator will play steady audio at a low and high level while HallMeter compares synchronized phone and PC readings. The system should calculate a matching scale and allow a third-level verification before accepting the result.

- Explicit permission and a clear microphone-use indicator; local processing of audio, transmitting only level values, not recordings.
- Detect unstable signals and warn about automatic gain, compression and clipping.
- A relative phone-microphone scale, with an optional reference/offset from a known sound level if absolute approximate dB is desired.
- Investigate supported devices and browser audio-processing controls. A phone's raw digital microphone level is not absolute dB SPL.
- Investigate HTTPS or another supported secure local connection: ordinary LAN HTTP does not generally allow browser microphone access. Retain the manual calibration fallback.
- Validate on iOS, Android and real meeting-hall sound systems.

No certified SPL accuracy or delivery date is promised.

## Dansk

### Tilgængeligt

- Manuel topunktskalibrering med telefonens dB-måler.
- PC- og mobilindikator, markører, historikgraf, skjult opstart og Windows-autostart.
- Dansk og engelsk brugerflade og dokumentation.

### Under afprøvning: flerpunktkalibrering via CSV

Optag op til ti minutter med rå PC-niveauer og upload telefonens CSV direkte fra mobilens adminpanel. Automatisk synkronisering, robust regression, kvalitetskontrol og sammenligningsgraf er implementeret i v0.3.0-testgrenen. Rigtige telefoneksporter og målinger i salen skal stadig afprøves. [Guide](docs/multipoint.da.md).

### Under afprøvning: fælles kalibrering og afspiller (v0.4.0)

Fælles PC/mobilsession, konfliktbeskyttelse, kun-upload fra mobilen, tilpasning til sjældnere CSV-målinger og fjernstyret genereret teststøj med manuelle og automatiske niveauer.

### Planlagt: automatisk kalibrering med mobilens mikrofon

**Status: planlagt / tekniske muligheder undersøges; ikke implementeret.**

Målet er, at mobilens mikrofon kan bruges direkte i HallMeters webvisning, uden at man skal skifte mellem en separat dB-app og browseren. Brugeren afspiller konstant lyd ved et lavt og højt niveau, mens HallMeter sammenholder synkroniserede målinger fra telefonen og PC'en. Systemet skal beregne en tilpasset skala og tilbyde kontrol ved et tredje niveau, før kalibreringen godkendes.

- Udtrykkelig mikrofontilladelse og tydelig visning af mikrofonbrug; lokal lydbehandling og kun overførsel af niveauværdier, ikke optagelser.
- Registrér ustabile signaler, og advar om automatisk gain, komprimering og clipping.
- Relativ skala fra telefonens mikrofon med mulighed for at tilføje en kendt reference/offset, hvis der ønskes vejledende absolut dB.
- Undersøg understøttede telefoner og browserens lydbehandling. Rå digitale mikrofonniveauer er ikke absolutte dB SPL-værdier.
- Undersøg HTTPS eller anden understøttet sikker lokal forbindelse: almindelig HTTP på lokalnet tillader normalt ikke mikrofonadgang i browseren. Behold manuel kalibrering som reserve.
- Test på iOS, Android og rigtige lydanlæg.

Der loves ikke certificeret lydtryksnøjagtighed eller en bestemt udgivelsesdato.

## Technical references / Tekniske referencer

- [MDN – getUserMedia and secure contexts](https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia)
- [CDC/NIOSH – smartphone sound level meter](https://www.cdc.gov/niosh/noise/about/app.html)
