# HallMeter – dansk

[English](README.md) · [Kalibreringsguide](docs/calibration.da.md) · [Udviklingsplan](ROADMAP.md#dansk)

<img src="assets/logo.svg" alt="HallMeter-logo" width="100">

HallMeter er en enkel lydniveauindikator til mødesale. Programmet viser, om lydniveauet er for lavt, passende eller for højt, med justerbare referencemarkører til f.eks. talerstol og kommentarer fra salen. Det er ikke en certificeret dB SPL-måler.

## Download

[Seneste Windows-version](https://github.com/Bib007/HallMeter/releases/latest)

- **HallMeter-Setup.exe**: installation pr. Windows-bruger med valgfri autostart og skrivebordsgenvej.
- **HallMeter.exe**: portable udgave; læg den i en mappe med skriverettigheder. Indstillinger gemmes ved siden af programmet.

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
