# HallMeter – dansk

[English](README.md) · [Kalibreringsguide](docs/calibration.da.md) · [CSV-kalibrering (test)](docs/multipoint.da.md) · [Udviklingsplan](ROADMAP.md#dansk)

<img src="assets/logo.svg" alt="HallMeter-logo" width="100">

HallMeter er en enkel lydniveauindikator til mødesale. Programmet viser, om lydniveauet er for lavt, passende eller for højt, med justerbare referencemarkører til f.eks. talerstol og kommentarer fra salen. Det er ikke en certificeret dB SPL-måler.

## Lydmåler til rigssale og Jehovas Vidners møder

HallMeter er et selvstændigt AV-værktøj til Windows, udviklet med Jehovas Vidners menighedsmøder i tankerne. Det hjælper lydteknikere i rigssalen med at holde et ensartet mikrofonniveau under offentlige foredrag, svar fra salen og afspilning af mødemedier. Den smalle lydindikator kan ligge oven på JW Library eller Zoom, mens den lydansvarlige kan følge niveauet fra en siddeplads via mobilen. HallMeter måler et valgt lydinput og forbindes ikke til konti i JW Library, JW.org eller Zoom. Det erstatter ikke mixerbetjening og lytning i salen.

### Relaterede ressourcer til lyd- og videoafdelingen

- [JW.ORG](https://www.jw.org/) — Jehovas Vidners officielle hjemmeside.
- [Jehovas Vidners møder](https://www.jw.org/da/jehovas-vidner/m%C3%B8der/) — officiel information om møder i rigssalen.
- [JW Library til Windows](https://www.jw.org/da/online-hj%C3%A6lp/jw-library/windows/) — officiel hjælp til JW Library.
- [Manuel installation af JW Library](https://www.jw.org/da/online-hj%C3%A6lp/jw-library/windows/manuelt-installere-windows/) — officiel installationsvejledning.
- [OnlyT](https://github.com/AntonyCorbett/OnlyT) — selvstændig mødetimer til rigssale.
- [Andre JW-værktøjer på GitHub](https://github.com/topics/jw) · [Projekter til Jehovas Vidner](https://github.com/topics/jehovahs-witnesses) · [JW Library-relaterede projekter](https://github.com/topics/jw-library).

HallMeter er selvstændigt udviklet. Det er ikke officiel JW-software og har ingen officiel tilknytning til eller godkendelse fra JW.ORG, Jehovas Vidner eller de øvrige nævnte projekter. De nævnte programmer er ikke nødvendige for HallMeter og er ikke direkte integrationer.

## Download

[Seneste Windows-version](https://github.com/Bib007/HallMeter/releases/latest)

- **HallMeter-Setup.exe**: installation pr. Windows-bruger med valgfri autostart og skrivebordsgenvej.
- **HallMeter.exe**: transportabel udgave; læg den i en mappe med skriverettigheder. Indstillinger gemmes ved siden af programmet.

Ingen Python-installation er nødvendig. EXE-filerne er ikke digitalt signeret.

## Kom godt i gang

1. Start programmet. Det starter skjult i systembakken. Dobbeltklik på ikonet for at vise måleren.
2. Vælg **Indstillinger** og det lydinput, der følger salens lydniveau. Her findes også webadressen og PIN-koderne.
3. Åbn webadressen fra mobilen på et betroet lokalnetværk, og log ind med admin-PIN.
4. Følg [topunktskalibreringen](docs/calibration.da.md), indstil grænser og referencemarkører, og frigiv visningen.
5. Træk i vinduets sider eller nederste højre hjørne for at ændre bredden. Markørtekster forkortes eller skjules, men stregerne bevares.

Vælg **Sprog / Language** i menuen eller systembakken og genstart programmet. Webvisningen har sit eget sprogvalg og husker valget i browseren.

## Funktioner

- Vejledende 0–100-skala eller cirka-dB efter kalibrering.
- Eksperimentel flerpunktkalibrering via CSV: op til ti minutter, mobilstyring, direkte CSV-upload, synkroniserede måleserier og sammenligningsgraf.
- Livegraf med 2, 5 eller 10 minutters historik.
- Mobilvisning, administratoradgang og login, der kan huskes i 30 dage.
- Skjult opstart, autostart og mulighed for at frigive måleren efter kalibrering.
- Ingen lydoptagelser. Historik gemmes i hukommelsen, mens programmet kører.

Webvisningen er skjult for almindelige brugere efter hver genstart. Brug kun port 5000 på et betroet lokalnet/VPN, ikke det offentlige internet. HTTP er ikke krypteret. Hvis det målte signal ikke følger salens højttalerniveau, er kalibreringen ikke brugbar som indikator for salen.

## Opdateringer

Vælg **Kontrollér opdateringer** i menuen. Installeren bevarer den eksisterende installationssti og lokale indstillinger. Ved portable opdateringer: afslut programmet og udskift EXE-filen uden at slette settings.json. Del aldrig kalibrering, PIN-koder eller lokale indstillinger offentligt.

## Udvikling

```sh
python -m pip install -r requirements.txt
python -m unittest discover -v
python Main.py
```

GitHub Actions tester og bygger Windows-installeren og den portable EXE. Nye versionsnumre i version.py udgives automatisk efter et bestået main-build. Se [udviklingsplanen](ROADMAP.md#dansk) for planlagt mobilbaseret autokalibrering.

Lokale settings.json-filer, adgangskoder, kalibrering og buildoutput må aldrig lægges i repositoryet.
