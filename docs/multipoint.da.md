# Flerpunktkalibrering via CSV (testversion)

[English](multipoint.en.md) · [Manuel kalibrering](calibration.da.md)

HallMeter kan sammenligne rå digitale dBFS-målinger fra PC'en med løbende dB-målinger fra en telefon i salen. Metoden er vejledende og erstatter ikke en certificeret lydtryksmåler.

## Før målingen

- **NoiseLedger**: [iPhone](https://apps.apple.com/dk/app/id6450401003) · [Android](https://play.google.com/store/apps/details?id=cz.lapnito.noiseledger).
- **Decibel X**: [iPhone](https://apps.apple.com/dk/app/decibel-x-db-sound-level-meter/id448155923) · [Android](https://play.google.com/store/apps/details?id=com.skypaw.decibel).
- **SoundMeter X**: [iPhone](https://apps.apple.com/dk/app/soundmeter-x/id1348050232).

CSV-eksport kan kræve betaling. App-specifikke CSV-formater skal stadig testes med faktiske målefiler.
- Vælg helst ét intervalniveau pr. sekund (fx LAeq pr. sekund eller Lp) og samme vægtning/responstid under hele testen. Brug ikke en kumulativ Leq, min/max eller en opsummering pr. session.
- Placér telefonen ved en fast, repræsentativ siddeplads. Placér en PC eller højttaler med konstant regnlyd eller pink noise ved mikrofonen. Undgå unødig høj lyd, rundhyl, clipping og dominerende baggrundsstøj.
- HallMeters lydinput skal følge salens højttalerniveau. Hold salens mastervolumen, routing og EQ faste; variér testlyden og kun kanalreguleringer, der påvirker både måleinput og højttalere. Zoom-feedet følger ikke nødvendigvis salens mastervolumen.

## Mål i 2–10 minutter

1. Log ind på webpanelet med admin-PIN og vælg **Åbn kalibreringsstudiet**. På PC'en åbner **Flerpunktkalibrering** samme lokale webpanel. Log ind med admin-PIN. Begge enheder deler sessionen.
2. Tryk **Start ny måling** i HallMeter, skift til dB-appen og start målingen inden for få sekunder. PC'en logger videre, selvom browseren er i baggrunden.
3. Afspil den konstante lyd. Brug mindst fem forskellige, behagelige niveauer. Hold hvert niveau i 10–15 sekunder.
4. Skift mellem niveauerne i uregelmæssig rækkefølge: f.eks. lav, middelhøj, middel, høj, lavmiddel, høj igen. Dette gør synkroniseringen lettere.
5. Gentag eventuelt med forskellige mikrofoner én ad gangen. Hvis signalvejene ikke har ens gain-forhold, kan en fælles kurve ikke passe alle mikrofoner.
6. Stop begge målinger. Eksportér telefonens CSV til Filer/Downloads, vend tilbage til HallMeters mobilpanel, og vælg **Upload til PC**. Filen overføres direkte over lokalnettet. Vælg **Kun upload fra telefon**, hvis PC'en styrer testen. Du kan uploade, mens PC'en måler, og fortsætte fra PC'en bagefter.

HallMeter logger ét energi-gennemsnit pr. sekund, udelader overstyrede, manglende eller meget svage digitale målinger og stopper automatisk efter højst 10 minutter. Ingen lydoptagelser gemmes.

## Import og synkronisering

Vælg CSV-filen og upload den i mobilpanelet, eller vælg den lokalt på PC'en. Vælg den rigtige tids- og dB-kolonne. Understøttede generiske formater: komma, semikolon eller tabulator, overskriftsrække, forløbne sekunder/millisekunder, Unix-tid, ISO-dato/klokkeslæt eller HH:MM:SS. Separat datokolonne kan vælges. Filen skal indeholde løbende dB-tal og tid, ikke rå lyd.

Eksempel (fiktive målinger; den faktiske fil skal have mindst 12 gyldige telefonrækker og et varieret lydniveau):

```csv
elapsed_seconds,LAeq
0,54.1
1,54.3
2,54.0
```

Tryk **Beregn kalibrering**. HallMeter prøver forskydninger på +/-120 sekunder relativt til første gyldige måling i hver serie, matcher hele sekunder og sammenligner stabile niveauer. Hvis synkroniseringen er tvetydig, kan du slå automatisk synkronisering fra og justere forskydningen manuelt. Positiv forskydning betyder, at samme hændelse optræder senere i telefonens relative tidsserie.

## Kontrollér resultatet

Grafen viser telefonen (blå) og HallMeters beregnede niveau (grøn). Kontroller især skift mellem niveauerne, tidsforskydning, antal stabile målepar og gennemsnitlig afvigelse. Systemet kræver tilstrækkeligt overlap, mindst 10 stabile par og mindst tre digitale niveaubånd. Det afviser bl.a. meget svag korrelation, stor afvigelse og tvetydig automatisk synkronisering.

Når resultatet er tilfredsstillende, tryk **Gem kalibrering**. Den eksisterende kalibrering erstattes først efter din bekræftelse. Den flerpunktberegnede rette linje gemmes i det eksisterende kompatible format, ikke som separate kurver for hver mikrofon. Kontrollér med ny tale og et niveau, der ikke indgik i testen. Justér derefter reference-markørerne.

Den viste afvigelse er målt på kalibreringsdataene selv, ikke en uafhængig nøjagtighedstest. Telefonens egen kalibrering, akustik og signalvej begrænser resultatet. Den manuelle topunktsmetode er stadig tilgængelig fra webpanelet.

## Fjernstyret afspiller (v0.4.0-kandidat)

Find afspiller-PIN i PC'ens indstillinger. Åbn HallMeter på enheden ved mikrofonen, log ind med afspiller-PIN og aktivér afspilleren lokalt. Brug lav fysisk højttalervolumen til at begynde med, og test helst i en tom sal. På PC'ens adminside vælg **Afspiller / teststøj**. Brug manuel niveauindstilling eller Auto (10% trin i 10 sekunder, op til valgt maksimum og ned igen). Standardmaksimum er 30%; vælg højere kun efter at have kontrolleret et sikkert niveau. 100% er det maksimale internt genererede signal, ikke Windows/telefonens systemvolumen eller lydtryk. Hold afspillerens browser synlig. Stop-knappen og en forbindelses-watchdog stopper lyd ved afbrydelse. Du kan bagefter bruge et fast testniveau og variere fælles mixerindgange. Hold salens master fast.

## Fejlsøgning

CSV med et måleinterval på op til 10 sekunder understøttes uden at opfinde målinger. Mindst 20 gyldige PC-sekunder, 12 forskellige telefontidspunkter og 10 stabile målepar kræves; mindst tre niveaubånd og et digitalt spænd på 8 dB samt 6 dB på telefonen. Brug helst 1 sekunds interval, flere tydelige niveauer og tilstrækkeligt overlap. Se antal gyldige PC-sekunder, frasorterede sekunder, telefonpunkter og interval. Lav ikke en kumulativ Leq-eksport. Resultatet afvises stadig ved dårlig sammenhæng. Test med rigtige eksporter er nødvendig.
