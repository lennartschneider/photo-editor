# Photo Editor

Ein schlanker Foto-Editor zum Sichten, Bearbeiten und Exportieren, der komplett auf dem eigenen Rechner läuft – ohne Installation, ohne Konto, ohne Cloud. **Deine Fotos werden nirgendwohin hochgeladen, und die Originale werden nie überschrieben.**

## Was er kann

- JPG, PNG, GIF, WebP, AVIF und BMP öffnen (animierte GIFs laufen in der Einzelansicht, solange sie unbearbeitet sind; exportiert wird als JPG das erste Bild)
- Rasteransicht mit abschaltbaren Unterordnern, Sortieren und einklappbaren Gruppen (Ordner, Aufnahme-/Änderungsdatum, Tags, Sterne, Flags)
- Flaggen, Sterne, Tags, zum Löschen vormerken; gelöschte Fotos landen im Unterordner `_gelöscht`
- Belichtung, Kontrast, Lichter, Tiefen, Weiß, Schwarz, Gradationskurve, Weißabgleich mit Pipette, Auto-Optimierung, Filter
- Zuschneiden auf Seitenformate, Ausrichten, 90°-Drehung, Zoom bis 400 %
- Einstellungen per Farbrolle oder Kopieren/Einfügen auf andere Fotos übertragen
- Export mehrerer Fotos als JPG in wählbaren Größen (lange Seite), mit Umbenennen

## Starten

Benötigt **Chrome oder Edge** am Computer (Ordnerzugriff über die File System Access API; Firefox und Safari können das nicht).

**Am einfachsten:** **[lennartschneider.github.io/photo-editor](https://lennartschneider.github.io/photo-editor/)** öffnen. Beim ersten Mal wählst du einen **Datenordner** für deine Einstellungen, danach einen Fotoordner.

**Lokal auf dem eigenen Rechner** (z. B. ohne Internet), zusätzlich mit [Python](https://www.python.org/) 3.8 oder neuer:

- **Windows:** `Start.bat` doppelklicken. Der Photo Editor öffnet sich in einem eigenen Fenster ohne Adressleiste (Chrome oder Edge im App-Modus; ohne beide im Standardbrowser).
- **Mac / Linux** (ungetestet): im Projektordner `python3 server.py` ausführen und <http://localhost:8765/index.html> öffnen, oder `python3 app_window.py 8765 http://localhost:8765/index.html` für das App-Fenster.

Das Fenster mit dem Server offen lassen, solange du arbeitest. Ein Doppelklick auf `index.html` reicht nicht.

### Als App installieren (eigenes Fenster und Symbol)

Die Online-Version lässt sich in Chrome oder Edge installieren: auf das Installieren-Symbol in der Adressleiste klicken (oder Menü → „Photo Editor installieren“). Danach startet sie wie ein normales Programm aus dem Startmenü oder der Taskleiste, ohne Adressleiste und mit eigenem Symbol, und die Oberfläche öffnet sich auch ohne Internet. Ein Service Worker hält dafür nur die Programmdateien bereit, deine Fotos und Einstellungen berührt er nicht. Neue Versionen kommen beim nächsten Start mit Internet automatisch an.

Für die lokale Version gibt es auf Wunsch eine Desktop-Verknüpfung mit dem Symbol `icon.ico`: Rechtsklick auf `Start.bat` → „Verknüpfung erstellen“, danach in den Eigenschaften unter „Anderes Symbol“ die Datei `icon.ico` wählen.

## Wo deine Daten liegen

- Alle Bearbeitungen, Flags, Sterne und Tags stehen in **einer** Datei: `photo-editor-library.json`. Lokal liegt sie standardmäßig im Programmordner, online in deinem Datenordner. Den Speicherort siehst und änderst du unten links in der App.
- Lokale und Online-Version können denselben Ordner verwenden. Am besten nicht gleichzeitig in beiden bearbeiten.
- Online merkt sich dein Browser nur, welche Ordner du gewählt hast, dazu einen Vorschau-Cache. Alle Seiten unter derselben `github.io`-Adresse teilen sich diesen Browser-Speicher.
- Eingetragen werden nur bearbeitete oder markierte Fotos. Die Datei enthält Datei- und Ordnernamen, gib sie also nicht unbedacht weiter.
- Daneben liegen im Ordner `backups` die letzten 10 Sicherungsstände (höchstens einer alle 10 Minuten).
- Fotos werden an einem **Fingerprint** der Bilddaten erkannt. Verschieben und Umbenennen ändern daran nichts, bei JPG auch reine Metadaten-Änderungen nicht. Wird ein Foto neu gespeichert oder verkleinert, gilt es als neues Foto.
- Ältere Einstellungsdateien in Fotoordnern übernimmt die App beim Öffnen in die zentrale Datei und löscht sie danach. Eine Kopie bleibt unter `backups/migrated`.

## Sicherheit

Der Server ist nur vom eigenen Rechner aus erreichbar (`127.0.0.1`), liefert ausschließlich die App-Dateien aus und weist Anfragen fremder Webseiten ab. Er ist nicht dafür gedacht, im Netzwerk oder Internet betrieben zu werden.

## Hinweise

- RAW, HEIC und TIFF werden nicht unterstützt, weil der Browser sie nicht lesen kann.
- Durchsichtige Bereiche werden weiß dargestellt und exportiert.
- Beim Export bleiben EXIF-Daten nicht erhalten.
- `design-system.css` und `design-system.js` bestimmen das Aussehen und gehören zur App.
- Die App kann Fotos löschen. Nutzung auf eigene Verantwortung; sichere wichtige Fotos.

## Lizenz

[MIT](LICENSE) – frei nutzbar, veränderbar und weitergebbar.
