#!/usr/bin/env python3
"""KI-Sichtbarkeits-Check: prüft, ob eine Website für Google und KI-Suchen
(ChatGPT, Perplexity, Claude, Gemini) lesbar ist.

Aufruf:  python3 ki_check.py https://www.example.de
Ohne Abhängigkeiten, nur Python 3.8+.

Geprüft wird nur, was öffentlich abrufbar ist. Der Check sagt nichts darüber,
ob eine KI eine Firma empfiehlt, sondern ob sie die Website lesen kann.
"""
import html as htmlmod
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

UA = "ki-sichtbarkeits-check/1.0 (+https://github.com/S0uthframe/ki-sichtbarkeits-check)"
KI_BOTS = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "PerplexityBot", "Google-Extended", "Bingbot"]
LOKAL_TYPEN = {"LocalBusiness", "ProfessionalService", "Organization", "Store", "Restaurant",
               "HomeAndConstructionBusiness", "MedicalBusiness", "LegalService", "AutomotiveBusiness"}

OK, WARN, FEHLER = "ok", "hinweis", "fehler"


def holen(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "de,en;q=0.8"})
    start = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read(3_000_000).decode(r.headers.get_content_charset() or "utf-8", "replace")
            return r.status, r.geturl(), body, time.time() - start
    except urllib.error.HTTPError as e:
        return e.code, url, "", time.time() - start
    except Exception:
        return None, url, "", time.time() - start


def robots_regeln(text):
    """Liefert {user-agent(lower): [(allow|disallow, pfad), ...]}."""
    gruppen, aktuelle, neu = {}, [], True
    for zeile in text.splitlines():
        zeile = zeile.split("#", 1)[0].strip()
        if ":" not in zeile:
            continue
        k, v = [x.strip() for x in zeile.split(":", 1)]
        k = k.lower()
        if k == "user-agent":
            if not neu:
                aktuelle = []
            aktuelle.append(v.lower())
            gruppen.setdefault(v.lower(), [])
            neu = True
        elif k in ("allow", "disallow") and aktuelle:
            neu = False
            for ua in aktuelle:
                gruppen[ua].append((k, v))
    return gruppen


def bot_gesperrt(gruppen, bot):
    regeln = gruppen.get(bot.lower(), gruppen.get("*", []))
    return any(k == "disallow" and v == "/" for k, v in regeln) and not any(
        k == "allow" and v == "/" for k, v in regeln)


def json_ld_typen(html):
    typen = set()
    for block in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', html, re.S | re.I):
        try:
            daten = json.loads(block)
        except ValueError:
            typen.add("(ungültiges JSON-LD)")
            continue
        stapel = [daten]
        while stapel:
            d = stapel.pop()
            if isinstance(d, list):
                stapel.extend(d)
            elif isinstance(d, dict):
                t = d.get("@type")
                for x in (t if isinstance(t, list) else [t]):
                    if isinstance(x, str):
                        typen.add(x)
                stapel.extend(v for v in d.values() if isinstance(v, (dict, list)))
    return typen


def text_ohne_tags(html):
    html = re.sub(r"<(script|style|noscript)[\s\S]*?</\1>", " ", html, flags=re.I)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).strip()


def pruefen(start):
    if not start.startswith("http"):
        start = "https://" + start
    p = urllib.parse.urlparse(start)
    basis = f"{p.scheme}://{p.netloc}"
    ergebnisse = []

    def melde(stufe, punkt, text):
        ergebnisse.append((stufe, punkt, text))

    status, end_url, html, dauer = holen(start)
    if status != 200:
        melde(FEHLER, "Erreichbarkeit", f"Startseite antwortet mit {status or 'keiner Antwort'}.")
        return ergebnisse
    melde(OK if end_url.startswith("https://") else FEHLER, "HTTPS",
          "Seite läuft über HTTPS." if end_url.startswith("https://") else "Seite läuft ohne HTTPS.")
    melde(OK if dauer < 1.5 else WARN, "Antwortzeit", f"{dauer:.1f} s bis die Startseite geladen ist.")

    http_status, http_end, _, _ = holen("http://" + p.netloc)
    if http_status and not http_end.startswith("https://"):
        melde(WARN, "Weiterleitung", "http:// leitet nicht auf https:// weiter.")

    melde(OK if re.search(r'<meta[^>]+name=["\']viewport', html, re.I) else FEHLER, "Handy",
          "Viewport-Angabe vorhanden." if re.search(r'<meta[^>]+name=["\']viewport', html, re.I)
          else "Keine Viewport-Angabe: Die Seite ist wahrscheinlich nicht fürs Handy gebaut.")

    titel = re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I)
    titel = htmlmod.unescape(re.sub(r"\s+", " ", titel.group(1)).strip()) if titel else ""
    melde(OK if 20 <= len(titel) <= 65 else WARN, "Seitentitel",
          f"„{titel[:80]}“ ({len(titel)} Zeichen)." if titel else "Kein Seitentitel.")
    desc = re.search(r'<meta[^>]+name=["\']description["\'][^>]*content=["\']([^"\']*)', html, re.I)
    desc = desc.group(1).strip() if desc else ""
    melde(OK if 70 <= len(desc) <= 170 else WARN, "Beschreibung",
          f"{len(desc)} Zeichen." if desc else "Keine Meta-Beschreibung.")
    h1 = re.findall(r"<h1[\s>]", html, re.I)
    melde(OK if len(h1) == 1 else WARN, "Hauptüberschrift", f"{len(h1)} H1-Überschrift(en).")

    woerter = len(text_ohne_tags(html).split())
    melde(OK if woerter >= 150 else FEHLER, "Lesbar ohne JavaScript",
          f"{woerter} Wörter im HTML." + ("" if woerter >= 150 else
          " KI-Crawler führen meist kein JavaScript aus und sehen eine fast leere Seite."))

    r_status, _, robots, _ = holen(basis + "/robots.txt")
    if r_status == 200:
        gruppen = robots_regeln(robots)
        gesperrt = [b for b in KI_BOTS if bot_gesperrt(gruppen, b)]
        melde(FEHLER if gesperrt else OK, "KI-Crawler",
              ("Gesperrt in robots.txt: " + ", ".join(gesperrt)) if gesperrt
              else "robots.txt lässt die bekannten KI-Crawler zu.")
        melde(OK if re.search(r"(?im)^sitemap:", robots) else WARN, "Sitemap",
              "In robots.txt verlinkt." if re.search(r"(?im)^sitemap:", robots) else "Nicht in robots.txt verlinkt.")
    else:
        melde(WARN, "KI-Crawler", "Keine robots.txt gefunden (erlaubt alles, aber ohne Sitemap-Hinweis).")

    l_status, _, llms, _ = holen(basis + "/llms.txt")
    melde(OK if l_status == 200 and llms.strip() else WARN, "llms.txt",
          "Vorhanden." if l_status == 200 and llms.strip() else
          "Fehlt. Eine kurze Textdatei, die KI-Systemen sagt, was die Firma macht.")

    typen = json_ld_typen(html)
    lokal = typen & LOKAL_TYPEN
    melde(OK if lokal else FEHLER, "Strukturierte Daten",
          ("Firmendaten als " + ", ".join(sorted(lokal)) + ".") if lokal else
          "Keine Firmendaten (schema.org) gefunden: Adresse, Telefon und Leistungen muss die KI raten.")
    if "FAQPage" in typen:
        melde(OK, "FAQ", "FAQ als strukturierte Daten vorhanden.")
    if re.search(r'"sameAs"', html):
        melde(OK, "Profile verknüpft", "sameAs verknüpft die Website mit externen Profilen.")
    elif lokal:
        melde(WARN, "Profile verknüpft", "Kein sameAs: Profile wie Google, LinkedIn oder Verzeichnisse verlinken.")

    tel = re.search(r'href=["\']tel:', html, re.I)
    melde(OK if tel else WARN, "Telefon", "Klickbare Telefonnummer vorhanden." if tel else
          "Keine klickbare Telefonnummer auf der Startseite.")
    return ergebnisse


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(1)
    zeichen = {OK: "✓", WARN: "!", FEHLER: "✗"}
    ergebnisse = pruefen(sys.argv[1])
    for stufe, punkt, text in ergebnisse:
        print(f" {zeichen[stufe]} {punkt:<24} {text}")
    fehler = sum(1 for s, _, _ in ergebnisse if s == FEHLER)
    hinweise = sum(1 for s, _, _ in ergebnisse if s == WARN)
    print(f"\n{fehler} Fehler, {hinweise} Hinweise.")
    sys.exit(1 if fehler else 0)


if __name__ == "__main__":
    main()
