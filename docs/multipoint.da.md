# Flerpunktkalibrering via CSV (testversion)

[English](multipoint.en.md) · [Manuel kalibrering](calibration.da.md)

HallMeter kan sammenligne rå digitale dBFS-målinger fra PC'en med løbende dB-målinger fra en telefon i salen. Metoden er vejledende og erstatter ikke en certificeret lydtryksmåler.

## Før målingen

- Brug en telefonapp med eksport af en tidsserie, f.eks. [NoiseLedger](https://lapnito.cz/apps/noiseledger/) eller [SoundMeter X](https://www.faberacoustical.com/apps/soundmeter/). De tilbyder CSV-eksport, men de konkrete eksportformater skal stadig testes med rigtige filer.
- Vælg helst ét intervalniveau pr. sekund (fx LAeq pr. sekund eller Lp) og samme vægtning/responstid under hele testen. Brug ikke en kumulativ Leq, min/max eller en opsummering pr. session.
- Placér telefonen ved en fast, repræsentativ siddeplads. Placér en PC eller højttaler med konstant regnlyd eller pink noise ved mikrofonen. Undgå unødig høj lyd, rundhyl, clipping og dominerende baggrundsstøj.
- HallMeters lydinput skal følge salens højttalerniveau. Hold salens mastervolumen, routing og EQ faste; variér testlyden og kun kanalreguleringer, der påvirker både måleinput og højttalere. Zoom-feedet følger ikke nødvendigvis salens mastervolumen.

## Mål i 2–5 minutter

1. Åbn **Flerpunktkalibrering** i HallMeters hovedmenu eller systembakke.
2. Start målingen på telefonen og tryk **Start måling** i HallMeter inden for kort tid.
3. Afspil den konstante lyd. Brug mindst fem forskellige, behagelige niveauer. Hold hvert niveau i 10–15 sekunder.
4. Skift mellem niveauerne i uregelmæssig rækkefølge: f.eks. lav, middelhøj, middel, høj, lavmiddel, høj igen. Dette gør synkroniseringen lettere.
5. Gentag eventuelt med forskellige mikrofoner én ad gangen. Hvis signalvejene ikke har ens gain-forhold, kan en fælles kurve ikke passe alle mikrofoner.
6. Stop begge målinger. Eksportér telefonens CSV, og overfør den til PC'en. Du kan også gemme PC-loggen som CSV til fejlsøgning.

HallMeter logger ét energi-gennemsnit pr. sekund, udelader overstyrede, manglende eller meget svage digitale målinger og stopper automatisk efter højst 15 minutter. Ingen lydoptagelser gemmes.

## Import og synkronisering

Tryk **Vælg CSV-fil**. Vælg den rigtige tids- og dB-kolonne. Understøttede generiske formater: komma, semikolon eller tabulator, overskriftsrække, forløbne sekunder/millisekunder, Unix-tid, ISO-dato/klokkeslæt eller HH:MM:SS. Separat datokolonne kan vælges. Filen skal indeholde løbende dB-tal og tid, ikke rå lyd.

Eksempel (fiktive målinger; den faktiske fil skal have mindst 30 rækker og et varieret lydniveau):

```csv
elapsed_seconds,LAeq
0,54.1
1,54.3
2,54.0
```

Tryk **Beregn kalibrering**. HallMeter prøver forskydninger på +/-120 sekunder relativt til første gyldige måling i hver serie, matcher hele sekunder og sammenligner stabile niveauer. Hvis synkroniseringen er tvetydig, kan du slå automatisk synkronisering fra og justere forskydningen manuelt. Positiv forskydning betyder, at samme hændelse optræder senere i telefonens relative tidsserie.

## Kontrollér resultatet

Grafen viser telefonen (blå) og HallMeters beregnede niveau (grøn). Kontroller især skift mellem niveauerne, tidsforskydning, antal stabile målepar og gennemsnitlig afvigelse. Systemet kræver tilstrækkeligt overlap, mindst 25 stabile par og mindst fire digitale niveaubånd. Det afviser bl.a. meget svag korrelation, stor afvigelse og tvetydig automatisk synkronisering.

Når resultatet er tilfredsstillende, tryk **Gem kalibrering**. Den eksisterende kalibrering erstattes først efter din bekræftelse. Den flerpunktberegnede rette linje gemmes i det eksisterende kompatible format, ikke som separate kurver for hver mikrofon. Kontrollér med ny tale og et niveau, der ikke indgik i testen. Justér derefter reference-markørerne.

Den viste afvigelse er målt på kalibreringsdataene selv, ikke en uafhængig nøjagtighedstest. Telefonens egen kalibrering, akustik og signalvej begrænser resultatet. Den manuelle topunktsmetode er stadig tilgængelig fra webpanelet.
