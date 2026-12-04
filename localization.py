"""Danish source strings and English translations. User-defined marker names are never translated."""
import json
import re
from pathlib import Path

EN = {
  "Bruger-PIN viser måleren. Admin-PIN styrer kalibrering. Afspiller-PIN åbner teststøj.": "Viewer PIN shows the meter. Admin PIN controls calibration. Player PIN opens test noise.",
  "Bruger-, admin- eller afspiller-PIN": "Viewer, admin or player PIN",
  "Flerpunktkalibrering": "Multipoint calibration",
  "Optag i op til 10 minutter, upload telefonens CSV og sammenlign niveauerne direkte fra mobilen.": "Record for up to 10 minutes, upload the phone CSV and compare levels directly from your phone.",
  "Åbn kalibreringsstudiet": "Open calibration studio",
  "Kalibreringsguide": "Calibration guide",
  "Vejledende lydniveau · ikke en rigtig dB-måler": "Indicative sound level · not a certified sound meter",
  "Adgang til lydmåleren": "Access the sound meter",
  "Bruger-PIN viser kun måleren. Admin-PIN giver kalibrering og kan frigive visningen.": "Viewer PIN shows the meter only. Admin PIN allows calibration and publishing.",
  "Bruger- eller admin-PIN": "Viewer or admin PIN",
  "Log ind": "Sign in",
  "Husk denne mobil i 30 dage": "Remember this device for 30 days",
  "Måleren klargøres": "Meter being prepared",
  "Visningen er midlertidigt skjult, mens lydansvarlig kalibrerer. Siden åbner automatisk, når måleren frigives.": "The meter is temporarily hidden during calibration. This page opens automatically when published.",
  "Log ud": "Sign out",
  "Webvisning er skjult": "Web view is hidden",
  "Frigiv til andre": "Publish to viewers",
  "Du ser administrator-forhåndsvisningen, også mens andre ikke kan se måleren.": "You are viewing the administrator preview, even while the meter is hidden from viewers.",
  "VENTER...": "WAITING...",
  "Relativ skala 0–100": "Relative scale 0–100",
  "FOR LAVT": "TOO LOW",
  "PASSENDE": "GOOD",
  "FOR HØJT": "TOO HIGH",
  "PAUSE": "PAUSE",
  "INGEN LYD": "NO AUDIO",
  "INGEN LYDMÅLING": "NO AUDIO MEASUREMENT",
  "Lydhistorik": "Sound history",
  "Grafens tidsinterval": "Graph time range",
  "Seneste 2 min.": "Last 2 min.",
  "Seneste 5 min.": "Last 5 min.",
  "Seneste 10 min.": "Last 10 min.",
  "Lydniveau på 0 til 100 over tid": "Sound level from 0 to 100 over time",
  "Blå: målt niveau · grå: pause · stiplet: markører. Afbrudt lydinput giver hul i kurven.": "Blue: measured level · grey: pause · dashed: markers. Audio interruptions leave gaps.",
  "Markører": "Markers",
  "Niveau 0–100": "Level 0–100",
  "F.eks. Podium": "e.g. Lectern",
  "Tilføj markør": "Add marker",
  "Telefonkalibrering · 2 punkter": "Phone calibration · two points",
  "Hold et stabilt lavere niveau i mindst 5 sekunder med tale, regnlyd eller pink noise. Aflæs telefonens dB og fang digitalniveauet. Gentag ved et tydeligt højere niveau. Behold samme placering af telefon, lydkilde og mikrofon.": "Maintain a steady low level for at least 5 seconds using speech, rain sound or pink noise. Read the phone meter and capture the digital level. Repeat at a clearly higher level. Keep the phone, source and microphone in the same positions.",
  "Ikke kalibreret": "Not calibrated",
  "1 · Lavere lydniveau": "1 · Lower sound level",
  "2 · Højere lydniveau": "2 · Higher sound level",
  "Telefonens aflæsning (dB)": "Phone reading (dB)",
  "F.eks. 55": "e.g. 55",
  "F.eks. 75": "e.g. 75",
  "Fang lyd fra de sidste 5 sek.": "Capture last 5 seconds",
  "Intet lydniveau fanget": "No sample captured",
  "Gem 2-punktskalibrering": "Save two-point calibration",
  "Nulstil": "Reset",
  "Grænser og tidligere kalibreringsmetode": "Limits and legacy calibration",
  "Kalibreringsværdi bruges kun, når 2-punktskalibreringen ikke er aktiv.": "The legacy gain is used only when two-point calibration is inactive.",
  "Gammel kalibreringsværdi (reserve)": "Legacy gain (fallback)",
  "Gem": "Save",
  "Slet": "Delete",
  "For lavt under": "Too low below",
  "For højt fra": "Too high from",
  "Gem grænser": "Save limits",
  "Vejledende salniveau · ikke certificeret dB SPL": "Indicative hall level · not certified dB SPL",
  "Log ind igen": "Sign in again",
  "Fejl": "Error",
  "Lydsignal fanget: ": "Audio sample captured: ",
  "Fang begge lydniveauer først.": "Capture both sound levels first.",
  "Angiv telefonens dB-tal for begge niveauer.": "Enter both phone dB readings.",
  "Kalibreringen er gemt. Vent et øjeblik, og kontrollér resultatet.": "Calibration saved. Wait briefly, then check the result.",
  "Tilbage til den gamle relative 0–100-skala.": "Returned to the legacy relative 0–100 scale.",
  "ca. ": "approx. ",
  "Visningen er frigivet": "The meter is published",
  "Visningen er skjult for andre": "The meter is hidden from viewers",
  "Skjul for andre": "Hide from viewers",
  "Aktiv: vejledende mobilkalibrering": "Active: approximate phone calibration",
  "Ikke kalibreret endnu (gammel 0–100-skala)": "Not calibrated yet (legacy 0–100 scale)",
  "ca. dB (telefonkalibreret)": "approx. dB (phone calibrated)",
  "Kontrollér lydinput på PC’en": "Check the audio input on the PC",
  "Indsamler lydhistorik ...": "Collecting sound history ...",
  "Kalibrering gemt": "Calibration saved",
  "Grænser gemt": "Limits saved",
  "Web-PIN kræves": "Web PIN required",
  "Ugyldig forespørgsel": "Invalid request",
  "Kun administrator må ændre indstillinger": "Only an administrator can change settings",
  "For mange forsøg. Prøv igen om nogle minutter.": "Too many attempts. Try again in a few minutes.",
  "Forkert PIN": "Incorrect PIN",
  "Angiv sand/falsk": "Specify true or false",
  "Kalibrering skal være 1–10000": "Gain must be 1–10000",
  "Grænser skal opfylde 1 ≤ lav < høj ≤ 99": "Limits must satisfy 1 ≤ low < high ≤ 99",
  "Ukendt handling": "Unknown action",
  "Markør findes ikke": "Marker not found",
  "Angiv niveau 0–100 og et navn": "Enter a level from 0–100 and a name",
  "Højst 40 markører": "Maximum 40 markers",
  "Højst 40 markører.": "Maximum 40 markers.",
  "Intet aktivt lydinput. Vælg lydkilde på PC'en.": "No active audio input. Select an input on the PC.",
  "Der skal være et stabilt signal i mindst 3 sekunder før aflæsning.": "Maintain a steady signal for at least 3 seconds before capture.",
  "Signalet er for svagt. Tal i mikrofonen og prøv igen.": "Signal too weak. Speak into the microphone and try again.",
  "Der mangler gyldige målepunkter": "Valid calibration points are missing",
  "Ugyldige målepunkter": "Invalid calibration points",
  "Inputniveauet ligger uden for normalt interval": "Digital input level is outside its normal range",
  "Telefonens niveauer skal være mellem 20 og 100 dB": "Phone readings must be between 20 and 100 dB",
  "Der er for lille forskel mellem de to digitale lydniveauer (mindst 5 dB)": "The two digital levels must differ by at least 5 dB",
  "Der skal være mindst 4 dB forskel på telefonmålingerne": "The phone readings must differ by at least 4 dB",
  "Ustabil kalibrering: signalet ændrer sig meget anderledes end telefonen. Tjek automatisk gain/komprimering.": "Unstable calibration: the input changes very differently from the phone. Check automatic gain and compression.",
  "ca. dB · mobilkalibreret": "approx. dB · phone calibrated",
  "Relativt niveau · 0–100": "Relative level · 0–100",
  "ca. dB": "approx. dB",
  "Indstillinger": "Settings",
  "Lydinput:": "Audio input:",
  "Start med Windows (skjult i systembakken)": "Start with Windows (hidden in system tray)",
  "Autostart:": "Autostart:",
  "Reserve-gain (ældre metode):": "Fallback gain (legacy method):",
  "For lavt under:": "Too low below:",
  "For højt fra:": "Too high from:",
  "Kalibrér med TO målepunkter på mobilens administratorvisning. Appen starter skjult, og webmåleren skal frigives manuelt efter opstart.": "Calibrate using TWO points in the mobile administrator panel. The app starts hidden and the web meter must be published manually after startup.",
  "<b>Markører (ca.-mål for forskellige mikrofoner)</b>": "<b>Markers (approximate targets for different microphones)</b>",
  "Niveau": "Level",
  "Navn": "Name",
  "Slet markeret": "Delete selected",
  "Administrator kan kalibrere på mobilen og frigive visning. Bruger-PIN kan kun se måleren.": "Administrators can calibrate and publish from a phone. The viewer PIN only shows the meter.",
  "Frigiv webmåleren til andre nu": "Publish the web meter to viewers now",
  "Kun på betroet lokalnet/VPN. PIN og session sendes ikke krypteret uden HTTPS.": "Trusted LAN/VPN only. PIN and session traffic is not encrypted without HTTPS.",
  "Gem indstillinger": "Save settings",
  "Annuller": "Cancel",
  "Vælg lydinput...": "Select audio input...",
  "Ny markør": "New marker",
  "Ugyldige grænser": "Invalid limits",
  "'For lavt' skal være under 'For højt'.": "The low limit must be below the high limit.",
  "Ugyldig markør": "Invalid marker",
  "For mange markører": "Too many markers",
  "Autostart kunne ikke ændres": "Could not change autostart",
  "Autostart kan kun ændres på Windows": "Autostart can only be changed on Windows",
  "Menu · lås, indstillinger, skjul og afslut": "Menu · lock, settings, hide and quit",
  "Lås": "Lock",
  "Lås op": "Unlock",
  "Altid øverst": "Always on top",
  "Skjul": "Hide",
  "Kontrollér opdateringer": "Check for updates",
  "Afslut helt": "Quit",
  "Starter lydinput...": "Starting audio input...",
  "Træk for at ændre vinduets størrelse": "Drag to resize the window",
  "Vis måleren": "Show meter",
  "Frigiv webvisning": "Publish web view",
  "Skjul webvisning": "Hide web view",
  "Webvisning frigivet": "Web view published",
  "Webvisning skjult for brugere": "Web view hidden from viewers",
  "Intet lydinput valgt": "No audio input selected",
  "Kalibrering afvist: ": "Calibration rejected: ",
  "Kunne ikke kontrollere opdateringer. Se GitHub Releases manuelt.": "Could not check for updates. Visit GitHub Releases manually.",
  "Ingen brugbar inputenhed. Vælg lydinput under Indstil.": "No usable input device. Select audio input in Settings.",
  "Input kunne ikke åbnes": "Could not open input",
  "Startet skjult. Højreklik på ikonet for at kalibrere og frigive visningen.": "Started hidden. Right-click the tray icon to calibrate and publish the meter.",
  "Podium": "Lectern",
  "Svar fra salen": "Audience comments",
  "Sprog / Language": "Language / Sprog",
  "Sprog gemt. Genstart HallMeter for at anvende det.": "Language saved. Restart HallMeter to apply it.",
  "Tjek markøren på række {row}.": "Check the marker on row {row}.",
  "En ny version ({latest}) er tilgængelig. Åbn downloadsiden?": "A new version ({latest}) is available. Open the download page?",
  "Installeret version: {version}. Seneste stabile version: {latest}.": "Installed version: {version}. Latest stable version: {latest}.",
  "Kan ikke hente inputenheder: {error}": "Cannot list input devices: {error}",
  "Lydinput: {name} · {rate} Hz": "Audio input: {name} · {rate} Hz",
  "Fejl under lydmåling: {error}": "Audio measurement error: {error}",
  "FEJL: {error}": "ERROR: {error}",
  "Indstillinger kunne ikke læses: {error}": "Could not read settings: {error}",
  "Kan ikke gemme indstillinger: {error}": "Could not save settings: {error}",
  "Bruger-PIN:": "Viewer PIN:",
  "Webpanel:": "Web panel:",
  "Ugyldigt RMS": "Invalid RMS",
  "samplerate skal være positiv": "Sample rate must be positive",
  "Ugyldige audio-samples": "Invalid audio samples",
  "max_points skal være positiv": "max_points must be positive"
}
def read_language(path):
    try:
        lang = json.loads(Path(path).read_text(encoding="utf-8")).get("language", "da")
        return lang if lang in ("da", "en") else "da"
    except (OSError, ValueError, TypeError, AttributeError):
        return "da"

def translate(text, language="da"):
    if language != "en":
        return text
    if text in EN:
        return EN[text]
    # Errors originating from hardware may contain arbitrary trailing details.
    for prefix in ("Kalibrering afvist: ",):
        if text.startswith(prefix):
            return EN[prefix] + translate(text[len(prefix):], language)
    return text

def web_page(template, language):
    # The template contains only application-authored text, never user marker names.
    template = template.replace('<h1><img', '<nav style="text-align:right"><a href="/?lang=da" style="color:#9eddeb">Dansk</a> · <a href="/?lang=en" style="color:#9eddeb">English</a></nav><h1><img', 1)
    template = template.replace('const $=id=>', 'const $=id=>', 1)
    if language != "en":
        return template
    template = template.replace('docs/calibration.da.md', 'docs/calibration.en.md').replace('<html lang="da">', '<html lang="en">').replace("'da-DK'", "'en-GB'")
    # Match complete HTML text / attribute values and JS string literals.
    # Longer phrases (including fragments) take precedence.
    for original, translated in sorted(EN.items(), key=lambda pair: -len(pair[0])):
        for left, right in ((">", "<"), ('"', '"'), ("'", "'")):
            template = template.replace(left + original + right, left + translated + right)
    template = template.replace('> Husk denne mobil i 30 dage<', '> Remember this device for 30 days<')
    template = template.replace("'ca. '", "'approx. '")
    template = template.replace("'Lydsignal fanget: '", "'Audio sample captured: '")
    # Translate API messages and status separately, without changing user-entered names.
    template = template.replace('const $=id=>', 'const EN_ERRORS='+json.dumps(EN, ensure_ascii=True)+';const translated=s=>EN_ERRORS[s]||s;const $=id=>', 1)
    template = template.replace("j.error||'Error'", "translated(j.error)||'Error'")
    template = template.replace("s.connected?s.status:", "s.connected?translated(s.status):")
    template = template.replace("(s.error||", "(translated(s.error)||")
    return template
