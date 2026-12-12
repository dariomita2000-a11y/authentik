# DER ANRUF AUS 10 JAHREN ZUKUNFT – TEIL 1

Mystery-Thriller-Short · 9:16 · 1080×1920 · 30 fps · **58,9 s** · Deutsch

## Stand

| Baustein | Status |
| --- | --- |
| Stimmen (ElevenLabs, eleven_v4) | ✅ fertig – `audio/voices/` (alle Alternativ-Takes in `audio/voice_takes/`) |
| Soundeffekte (keine Musik) | ✅ fertig – `audio/mix/sfx/` |
| Kompletter Ton-Mix, −14 LUFS | ✅ fertig – `audio/mix/final_mix.wav` (+ Stems Stimmen / SFX) |
| Handy-Displays (S02, S13) | ✅ fertig – exakt gesetzte Grafiken (`tools/phone_ui.py`) |
| Startbilder SF01–SF14 (gpt-image-2) | ✅ fertig – `images/startframes/` |
| 12 KI-Videoclips (Kling 3 Pro, 1080p) | ✅ fertig – `clips/` |
| Lip-Sync S03, S05, S07 (Sync 3) | ✅ fertig – Ton/Lippen-Versatz 0 ms gemessen |
| Finales Video | ✅ `video/teil1_final.mp4` (Master, nicht im Repo, > 100 MB) · `video/teil1_final_web.mp4` |

Verbrauch für Bilder, Clips und Lip-Sync: rund 39.000 ElevenLabs-Credits
(11 Startbilder je ~615, 12 Clips ~22.500, Lip-Sync ~10.200).

### Korrekturen nach der Generierung

- **S01 – Wecker:** Kling ließ die LED-Anzeige während der Kamerafahrt von 02:13 auf 02:15 springen.
  `tools/fix_clock.py` verfolgt die Anzeige Bild für Bild und setzt die korrekte Anzeige 02:13
  aus dem ersten Bild ein (`clips/roh/V01.mp4` → `clips/S01.mp4`).
- **S11 – Schuhe:** Im Clip trägt er ab der Mitte helle Schuhe, er ist aber barfuß. Der Boden
  im Flur wird deshalb in `build_video.py` in den Schatten gelegt (`FLOOR_SHADE`), die Füße sind nicht zu sehen.
- Die unbearbeiteten Kling-Clips für die Lip-Sync-Einstellungen liegen in `clips/roh/` (V03, V05, V07).

## Neu erzeugen / ändern

Alles liegt verdrahtet in einem ElevenLabs-Flow:
**https://elevenlabs.io/app/flows/1Y4CHvsiHAEF88xDlsRI**

1. **Startbilder** SF03–SF12 und SF14 ausführen (gpt-image-2, 9:16, **1 Variante** je ~615 Credits; Standard wären 4 Varianten).
   Sie sind alle mit „REF A – Hauptfigur“ verbunden, damit Gesicht, Haare und Shirt gleich bleiben.
   SF02/SF13 (Handy-Displays, im Flow mit „NICHT AUSFÜHREN“ markiert) werden nicht gebraucht – die Displays baut das Skript selbst.
   SF02 wurde vom ElevenLabs-Filter blockiert, wahrscheinlich wegen der Telefonnummer im Prompt.
2. **Videoclips** V01–V14 ausführen (Kling 3.0 Pro, 1080p, 9:16, ohne KI-Ton; ~1.630 Credits pro 5 s, Clips über 6 s deutlich teurer).
   Jeder Clip hängt schon an seinem Startbild.
3. **Lip-Sync** LS03, LS05, LS07 ausführen (Sync 3). Sie verbinden V03/V05/V07 mit den gewählten ElevenLabs-Takes.
4. Ergebnisse herunterladen und benennen:

   | Datei in `clips/` | aus Knoten |
   | --- | --- |
   | `S01.mp4` | V01 |
   | `S03.mp4` | **LS03** (Lip-Sync) |
   | `S04.mp4` | V04 |
   | `S05.mp4` | **LS05** (Lip-Sync) |
   | `S06.mp4` | V06 |
   | `S07.mp4` | **LS07** (Lip-Sync) |
   | `S08.mp4` … `S12.mp4`, `S14.mp4` | V08 … V12, V14 |

5. Rendern:
   ```bash
   python3 tools/build_video.py               # -> video/teil1_final.mp4
   python3 tools/build_video.py --untertitel  # Variante mit eingebrannten Untertiteln
   ```
   Den Ton ändern: `python3 tools/build_audio.py` (danach neu rendern).
   Benötigt: Python 3 mit numpy + Pillow, ffmpeg (mit rubberband).


> Der KI-Ton der Videomodelle ist abgeschaltet (`generate_audio: false`) und wird beim Schnitt ohnehin
> verworfen. Zu hören sind nur die ElevenLabs-Stimmen und die Soundeffekte, keine Musik.

## Shotliste und Timing

Die Zeiten stehen in `tools/timeline.py`; Ton und Bild lesen beide aus dieser Datei.

| Shot | Zeit | Bild | Ton |
| --- | --- | --- | --- |
| S01 | 0,0–6,0 | Schlafzimmer total, Regen, Uhr **02:13**, Push-in aufs vibrierende Handy | Erzähler: „Es war 2:13 Uhr nachts … als sein Handy klingelte.“ |
| S02 | 6,0–8,5 | Display: Eingehender Anruf **+49 151 0213 2036** (seine eigene Nummer) | Klingeln + Vibration, nah |
| S03 | 8,5–13,0 | Er schreckt hoch, starrt aufs Handy, nimmt ab · **Lip-Sync** | „Warum … rufe ich mich selbst an?“ · Abnehmen |
| S04 | 13,0–17,0 | Profil, Handy am Ohr, Regenschatten | Störgeräusch · Zukunft: „Hör mir zu. Ich habe nicht viel Zeit.“ |
| S05 | 17,0–19,8 | Nah, verunsichert · **Lip-Sync** | „Wer … ist da?“ |
| S06 | 19,8–25,4 | Frontal, langsamer Push-in | Zukunft: „Ich bin du. Zehn Jahre … aus deiner Zukunft.“ |
| S07 | 25,4–29,8 | Nervöses Lachen, Kopfschütteln · **Lip-Sync** | „Das ist nicht lustig. Wer bist du wirklich?“ |
| S08 | 29,8–33,4 | Leerer dunkler Flur, Dolly zur Wohnungstür | **Krachen** in der Leitung · Zukunft (verzweifelt) beginnt |
| S09 | 33,4–37,4 | Extrem nah, Panik | „Morgen um 18 Uhr … Egal, was du hörst … mach NICHT auf!“ |
| S10 | 37,4–41,4 | Stille. Er dreht langsam den Kopf zum Flur | Herzschlag setzt ein · **3× leises Klopfen** |
| S11 | 41,4–45,0 | Von hinten: er tritt in den Flur | Dielen knarren · „Wer ist da?“ (ruft in den Flur) |
| S12 | 45,0–51,8 | Im Flur, Handy am Ohr, Atmen | Zukunft (flüsternd, hektisch atmend): „Warte … das kann nicht sein. Du solltest doch erst MORGEN dort stehen.“ |
| S13 | 51,8–54,3 | Verbindung bricht ab → **ANRUF VERPASST – 03.12.2036** | Abbruch-Glitch + Besetztton, kurzes Vibrieren |
| S14 | 54,3–57,1 | Regungslos, Dunkelheit kriecht herein | Flüstern direkt hinter ihm: **„Du hast aufgemacht.“** |
| S15 | 57,1–58,9 | **Schwarzbild**, völlige Stille, dann „FORTSETZUNG FOLGT …“ | Stille |

## Stimmen (ausschließlich ElevenLabs)

- **Junger Mann:** „Ole“ (`p7FTKB9DAMyyHRrRupXc`): normale, junge, natürliche Stimme.
- **Zukünftiges Ich:** „Vincent Crowe – Dark & Haunting“ (`18X2yBovneA0q06wd8E9`). Im Mix
  ca. 1 Halbton tiefer, mit Telefonband, leichter Verzerrung und digitalen Aussetzern.
- **Erzähler:** dieselbe Stimme wie das zukünftige Ich, aber klar und warm, ohne Telefonfilter.
  Damit bleibt es bei zwei Männerstimmen, und der Erzähler wird zur unterschwelligen Spur für Teil 2.
- **Flüstern am Ende:** beide Stimmen übereinander, leicht links und rechts versetzt und sehr nah.
  So bleibt offen, *wer* hinter ihm steht.

## Kontinuität für Teil 2

- **Hauptfigur:** ca. 24 J., schlank, blass, kurze zerzauste dunkelbraune Haare mit Stirnfransen,
  Dreitagebart, dunkelbraune Augen. Trägt ein verwaschenes anthrazitgraues Rundhals-T-Shirt und
  eine dunkelgraue Jogginghose, ist barfuß. Referenz: `images/ref/REF_A_hauptfigur.png`.
- **Smartphone:** schwarz, mattschwarze Hülle. Eigene (fiktive) Nummer **+49 151 0213 2036**
  (zentral änderbar in `tools/phone_ui.py`).
- **Wohnung:** kleines, modernes Schlafzimmer mit grauer Leinenbettwäsche und großem Fenster
  (Starkregen, Stadtlichter). Rechts ein dunkler Holz-Nachttisch mit Wecker (rote LED), links
  die offene Tür zum schmalen Flur.
  Im Flur: Eichendielen, graue Wände, Garderobe mit dunkler Jacke, Schuhregal. Am Ende die weiße
  Wohnungstür mit Spion; darunter ein **warmer Lichtstreifen** aus dem Treppenhaus.
- **Licht/Look:** kaltes blaues Mondlicht, Display-Glow, Teal/Blau-Grading, Filmkorn, leicht traumartig.
- **Zeitachse:** Donnerstag, 03.12.2026, Anruf um 02:13, Ende ca. 02:14. Die Warnung gilt für
  „morgen 18 Uhr“, also **Freitag, 04.12.2026, 18:00**. Der verpasste Anruf trägt das Datum
  **03.12.2036**, auf den Tag genau zehn Jahre später.
- **Letzter Zustand:** Er steht regungslos im dunklen Flur, das Handy in der rechten Hand auf
  Brusthöhe; das Display zeigt „ANRUF VERPASST – 03.12.2036“. Es wurde dreimal an die
  Wohnungstür geklopft. Die Tür ist **zu**, er hat *nicht* geöffnet. Trotzdem flüstert direkt
  hinter ihm jemand: „Du hast aufgemacht.“ Was das bedeutet, ist bewusst ungeklärt und bleibt Teil 2 überlassen.

## Dateien

```
audio/voices/        gewählte ElevenLabs-Takes (01–10)
audio/voice_takes/   alle Takes (je 2 pro Zeile), benannt nach Generation-ID
audio/mix/           final_mix.wav, stem_stimmen.wav, stem_sfx.wav, sfx/*.wav
images/ref/          Referenzbilder der Hauptfigur (A = gewählt)
images/startframes/  Startbilder der Einstellungen
clips/               fertige KI-Clips S01–S14 (roh/: unbearbeitete Originale)
tools/               timeline.py · build_audio.py · build_video.py · phone_ui.py · fix_clock.py
video/               gerenderte Videos
untertitel.srt       Untertitel (Deutsch)
```
