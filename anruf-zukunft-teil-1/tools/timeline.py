"""Gemeinsamer Zeitplan für Teil 1 – alle Zeiten in Sekunden.

Audio-Mix (build_audio.py) und Video-Schnitt (build_video.py) lesen beide
aus dieser Datei, damit Bild und Ton immer synchron bleiben.
"""

TOTAL = 58.9          # Gesamtlänge (max. 59 s)
CUT_TO_BLACK = 57.1   # harter Schnitt auf Schwarz, danach völlige Stille
TITLE_IN = 57.9       # "FORTSETZUNG FOLGT …" erscheint

# Einstellungen: (id, start, ende, kurzbeschreibung)
SHOTS = [
    ("S01", 0.0, 6.0, "Schlafzimmer total, Push-in aufs vibrierende Handy, Uhr 02:13"),
    ("S02", 6.0, 8.5, "Display: eingehender Anruf von der eigenen Nummer"),
    ("S03", 8.5, 13.0, "Er schreckt hoch: 'Warum rufe ich mich selbst an?' – nimmt ab (Lip-Sync)"),
    ("S04", 13.0, 17.0, "Profil, Handy am Ohr, Rauschen – 'Hör mir zu …'"),
    ("S05", 17.0, 19.8, "Nah: 'Wer … ist da?' (Lip-Sync)"),
    ("S06", 19.8, 25.4, "Frontal, Push-in: 'Ich bin du. Zehn Jahre aus deiner Zukunft.'"),
    ("S07", 25.4, 29.8, "Nervöses Lachen: 'Das ist nicht lustig …' (Lip-Sync)"),
    ("S08", 29.8, 33.4, "Leerer Flur, Dolly zur Wohnungstür – Krachen im Telefon"),
    ("S09", 33.4, 37.4, "Extrem nah, Panik: '… mach NICHT auf!'"),
    ("S10", 37.4, 41.4, "Stille. Klopfen. Er dreht langsam den Kopf zum Flur"),
    ("S11", 41.4, 45.0, "Von hinten: er tritt in den Flur – 'Wer ist da?'"),
    ("S12", 45.0, 51.8, "Im Flur, hektisches Atmen am Telefon: 'Warte … das kann nicht sein …'"),
    ("S13", 51.8, 54.3, "Verbindung bricht ab – Display: ANRUF VERPASST – 03.12.2036"),
    ("S14", 54.3, 57.1, "Regungslos. Flüstern direkt hinter ihm: 'Du hast aufgemacht.'"),
    ("S15", 57.1, 58.9, "Schwarzbild, Stille, 'FORTSETZUNG FOLGT …'"),
]

# Stimmen: (datei in audio/voices, start, rolle)
# rolle: erzaehler | jung | zukunft | fluestern
VOICES = [
    ("01_erzaehler.mp3", 0.8, "erzaehler"),
    ("02_jung_warum.mp3", 8.5, "jung"),          # = Start S03 (Lip-Sync)
    ("03_zukunft_hoer_mir_zu.mp3", 14.0, "zukunft"),
    ("04_jung_wer_ist_da_1.mp3", 17.0, "jung"),   # = Start S05 (Lip-Sync)
    ("05_zukunft_ich_bin_du.mp3", 19.9, "zukunft"),
    ("06_jung_nicht_lustig.mp3", 25.4, "jung"),   # = Start S07 (Lip-Sync)
    ("07_zukunft_warnung.mp3", 30.8, "zukunft"),
    ("08_jung_wer_ist_da_2.mp3", 43.0, "jung_ruf"),
    ("09_zukunft_warte.mp3", 45.4, "zukunft_panik"),
    ("10a_fluestern_tief.mp3", 55.2, "fluestern"),
    ("10b_fluestern_jung.mp3", 55.25, "fluestern"),
]

# Untertitel (optional, für Zuschauer ohne Ton): (start, ende, text)
SUBS = [
    (0.8, 5.1, "Es war 2:13 Uhr nachts … als sein Handy klingelte."),
    (8.6, 11.3, "Warum … rufe ich mich selbst an?"),
    (14.0, 16.9, "Hör mir zu. Ich habe nicht viel Zeit."),
    (17.1, 19.0, "Wer … ist da?"),
    (20.0, 25.4, "Ich bin du. Zehn Jahre … aus deiner Zukunft."),
    (25.5, 29.6, "Das ist nicht lustig. Wer bist du wirklich?"),
    (30.8, 34.0, "Morgen um 18 Uhr wird jemand an deiner Tür klingeln."),
    (34.0, 37.2, "Egal, was du hörst … mach NICHT auf!"),
    (43.0, 44.6, "Wer ist da?"),
    (45.4, 48.0, "Warte … das kann nicht sein."),
    (48.0, 51.8, "Du solltest doch erst MORGEN dort stehen."),
    (55.2, 57.05, "Du hast aufgemacht."),
]

# Soundeffekte (Zeitpunkte)
SFX = {
    "ring": (0.3, 12.4),          # Klingeln + Vibration bis zum Abnehmen
    "rustle": 8.35,               # Bettdecke beim Hochschrecken
    "pickup": 12.4,               # Abnehmen
    "line": (12.5, 51.85),        # Leitungsrauschen während des Anrufs
    "static_burst": 13.0,         # Störgeräusch-Burst nach dem Abnehmen
    "crash": 30.0,                # lautes Krachen im Hintergrund des Telefonats
    "knock": 38.3,                # leises, deutliches Klopfen an der Wohnungstür
    "heartbeat": (37.8, 57.1),    # Herzschlag, wird schneller
    "steps": [41.7, 42.35, 43.0], # barfuß, Dielen knarren
    "drop": 51.85,                # Verbindung bricht ab
    "notify": 52.5,               # kurzes Vibrieren: Benachrichtigung "Anruf verpasst"
}
