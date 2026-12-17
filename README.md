# KI-Sichtbarkeits-Check

Ein kleines Kommandozeilen-Werkzeug, das prüft, ob eine Website für Google und für KI-Suchen wie ChatGPT, Perplexity, Claude und Gemini lesbar ist.

Es beantwortet nicht, ob eine KI eine Firma empfiehlt. Das kann niemand garantieren. Es zeigt, ob die Website überhaupt gelesen werden kann und ob die wichtigsten Angaben maschinenlesbar sind.

## Was geprüft wird

| Punkt | Warum |
|---|---|
| HTTPS und Weiterleitung | Unsichere Seiten werden seltener angezeigt |
| Antwortzeit | Langsame Seiten werden von Crawlern abgebrochen |
| Viewport | Ohne ist die Seite nicht fürs Handy gebaut |
| Seitentitel, Beschreibung, H1 | Grundlage für Suchergebnisse und Zusammenfassungen |
| Text ohne JavaScript | KI-Crawler führen meist kein JavaScript aus |
| robots.txt | Sind GPTBot, OAI-SearchBot, ClaudeBot, PerplexityBot, Google-Extended gesperrt? |
| llms.txt | Kurzbeschreibung der Firma für KI-Systeme |
| schema.org (JSON-LD) | Firmendaten, FAQ und verknüpfte Profile (sameAs) |
| Telefon | Klickbare Nummer für Anfragen vom Handy |

## Nutzung

```bash
python3 ki_check.py https://www.example.de
```

Nur Python 3.8 oder neuer, keine weiteren Pakete. Der Exit-Code ist 1, wenn mindestens ein Fehler gefunden wurde, dadurch lässt sich der Check auch in CI einbauen.

Beispielausgabe:

```
 ✓ HTTPS                    Seite läuft über HTTPS.
 ✓ Lesbar ohne JavaScript   1473 Wörter im HTML.
 ✗ KI-Crawler               Gesperrt in robots.txt: GPTBot, ClaudeBot
 ! llms.txt                 Fehlt. Eine kurze Textdatei, die KI-Systemen sagt, was die Firma macht.
```

## Grenzen

Der Check liest nur die Startseite und öffentlich abrufbare Dateien. Er ersetzt kein vollständiges SEO-Audit und sagt nichts über Rankings.

## Über

Entwickelt von [Southframe](https://www.southframe.de/), Webdesign und SEO aus Regensburg. Eine ausführlichere, persönliche Auswertung gibt es kostenlos im [Website-Check](https://www.southframe.de/website-check/).

Lizenz: MIT
