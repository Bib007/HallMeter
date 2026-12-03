# Topunktskalibrering med mobiltelefon

[English](calibration.en.md) · [Tilbage](../README.da.md)

Målet er, at HallMeter følger ændringer i det oplevede lydniveau i salen. Kalibreringen er vejledende og erstatter ikke en certificeret lydtryksmåler.

## Før du begynder

Brug HallMeter på salens PC, en telefon med en dB-målerapp (gerne gennemsnit/LAeq eller langsom visning), og en anden PC eller lydafspiller med konstant regnlyd eller pink noise. Pink noise er bredbåndet teststøj. Vælg et behageligt niveau, test helst i en tom sal og undgå rundhyl, clipping og unødigt høj lyd.

Placér lydkildens højttaler ved den mikrofon, du vil teste, med fast afstand og retning. Placér telefonen ved en repræsentativ siddeplads i salen, i normal ørehøjde, og lad den blive dér. Den skal måle den lyd, tilhørerne hører, ikke stå lige ved testkilden. Sørg for, at direkte lyd fra testkilden og baggrundsstøj ikke dominerer.

Vælg den samme lydvej i HallMeter som anvendes til at vurdere salens lyd. Hvis signalet til Zoom er uafhængigt af salens mastervolumen, vil ændringer af mastervolumen ikke nødvendigvis ses i HallMeter. Hold salens master, EQ og signalvej faste; ændr testkildens lydstyrke eller en fælles kanalregulering, der påvirker både måleinput og højttalerne. Undgå automatisk gain og komprimering i målefeedet, hvor muligt.

## 1. Lavere niveau

1. Åbn HallMeters webpanel på en anden enhed, eller skift mellem dB-appen og webpanelet. Log ind med admin-PIN.
2. Afspil den konstante lyd ved mikrofonen ved et lavere, men tydeligt hørbart niveau over baggrundsstøjen.
3. Vent mindst 5 sekunder, indtil både telefon og HallMeter er stabile.
4. Indtast telefonens aflæsning under **1 · Lavere lydniveau**. Eksempelvis 55 dB.
5. Tryk **Fang lyd fra de sidste 5 sek.**, mens den samme lyd stadig afspilles. Den digitale aflæsning gemmes i dBFS.

## 2. Højere niveau

1. Skru op for samme testkilde eller den fælles kanalregulering, uden at ændre placeringerne eller salens master.
2. Vent mindst 5 sekunder. Indtast telefonens højere aflæsning under **2 · Højere lydniveau**, f.eks. 70 dB, hvis det er passende og behageligt.
3. Tryk **Fang lyd fra de sidste 5 sek.** igen, mens lydniveauet er stabilt.
4. Tryk **Gem 2-punktskalibrering**.

Eksempelværdierne er ikke mål eller anbefalede lydgrænser. Programmet kræver mindst 5 dB forskel i det digitale signal og mindst 4 dB mellem telefonaflæsningerne. Et tydeligt spænd mellem målepunkterne gør det lettere at få en god kalibrering.

## 3. Kontrollér ved et tredje niveau

Skru ned til et niveau mellem de to punkter og kontrollér, om HallMeter følger telefonen nogenlunde. Afprøv også normal tale. Hvis måleren reagerer meget anderledes, så kontrollér signalvejen, baggrundsstøjen, automatisk gain og clipping. Gentag kalibreringen efter behov.

## 4. Indstil markører til forskellige mikrofoner

Afprøv talerstol, håndholdte mikrofoner og andre relevante mikrofoner én ad gangen. Lyt til normal tale ved flere siddepladser og vælg et passende referenceniveau for hver mikrofontype. Gem markører og justér grænserne, så gul/grøn/rød er meningsfulde. Markørerne er vejledende, ikke separate kalibreringskurver. Hvis forskellige mikrofoners signalveje har meget forskellige gain-forhold, kan én fælles kalibrering ikke nødvendigvis dække dem alle.

Frigiv webvisningen, når du er tilfreds. Ved ændringer i mixer, mikrofoner, forstærker, routing eller mastervolumen skal kalibreringen kontrolleres igen.

Se også [NIOSH om telefonbaserede lydmålere](https://www.cdc.gov/niosh/noise/about/app.html).
