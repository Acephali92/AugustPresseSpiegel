# -*- coding: utf-8 -*-
"""Create sample articles for August PresseSpiegel"""
import requests

BASE_URL = "http://127.0.0.1:8000/api"

# Login
login_response = requests.post(f"{BASE_URL}/auth/login", json={
    "username": "admin",
    "password": "change-this-password"
})
token = login_response.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}

print("Logged in successfully!")

# Check existing articles
existing = requests.get(f"{BASE_URL}/articles/", headers=headers).json()
print(f"Existing articles: {existing['total']}")

article_ids = [item['id'] for item in existing['items']]

# Article 2 (if not exists)
if existing['total'] < 2:
    article2 = {
        "title": "Wenn Zahlen luegen: Statistik-Tricks in der Berichterstattung",
        "kicker": "Faktencheck",
        "deck": "Prozente, Inzidenzen und Verdopplungszeiten - wie Medien mit Zahlen manipulieren",
        "lead_paragraph": "Zahlen wirken objektiv. Doch die Art, wie sie praesentiert werden, entscheidet ueber ihre Wirkung.",
        "body": "## Das Problem der Bezugsgroesse\n\nWenn ein Medium meldet \"Die Infektionen haben sich verdoppelt\", fehlt oft der Kontext:\n- Von welcher Ausgangszahl?\n- In welchem Zeitraum?\n- Im Vergleich wozu?\n\n### Beispiel aus der Praxis\n\nEine Schlagzeile lautete: **\"50% mehr Neuinfektionen!\"**\n\nDie Realitaet: Die Zahl stieg von 20 auf 30 Faelle - in einer Stadt mit 100.000 Einwohnern.\n\n## Visualisierungstricks\n\nGrafiken koennen taeuschen:\n1. **Abgeschnittene Y-Achsen** lassen kleine Aenderungen dramatisch erscheinen\n2. **Unpassende Skalen** verzerren Verhaeltnisse\n3. **Fehlende Nulllinien** verschleiern absolute Werte\n\n## Empfehlungen fuer Leser\n\n- Immer nach absoluten Zahlen fragen\n- Bezugsgroessen recherchieren\n- Grafiken kritisch pruefen",
        "category": "Faktencheck",
        "tags": ["Statistik", "Zahlen", "Manipulation", "Datenanalyse"],
        "is_featured": True,
        "featured_position": 2,
        "meta_description": "Wie Medien mit Statistiken und Zahlen die oeffentliche Wahrnehmung verzerren."
    }
    response = requests.post(f"{BASE_URL}/articles/", json=article2, headers=headers)
    article2_id = response.json()["id"]
    article_ids.append(article2_id)
    print(f"Created Article 2 (ID: {article2_id})")

    # Add module
    module2 = {
        "module_type": "sources",
        "header": "Quellen",
        "title": "Weiterfuehrende Literatur",
        "content": "- Bosbach/Korff: \"Luegen mit Zahlen\" (2018)\n- Gigerenzer: \"Risiko\" (2013)\n- Statistisches Bundesamt: Methodenberichte"
    }
    requests.post(f"{BASE_URL}/articles/{article2_id}/modules", json=module2, headers=headers)
    print("  Added SOURCES module")

# Article 3 (if not exists)
if existing['total'] < 3:
    article3 = {
        "title": "Nachrichtenauswahl als Machtinstrument",
        "kicker": "Medienanalyse",
        "deck": "Gatekeeping 2024: Wer entscheidet, was wir erfahren?",
        "lead_paragraph": "Jeden Tag passieren Millionen berichtenswerter Ereignisse. Die Auswahl dessen, was zur Nachricht wird, ist ein Akt der Macht.",
        "body": "## Die Nachrichtenwert-Theorie\n\nNicht jedes Ereignis wird zur Nachricht. Redaktionen filtern nach Kriterien wie:\n\n- **Aktualitaet**: Je neuer, desto relevanter\n- **Naehe**: Geografische und kulturelle Naehe zum Publikum\n- **Prominenz**: Bekannte Personen erhoehen den Nachrichtenwert\n- **Konflikt**: Streit verkauft sich besser als Konsens\n- **Negativitaet**: Schlechte Nachrichten dominieren\n\n## Das Schweigespirale-Phaenomen\n\nDie Kommunikationswissenschaftlerin Elisabeth Noelle-Neumann beschrieb, wie mediale Themensetzung oeffentliche Meinung formt:\n\n> Menschen schweigen zu Themen, bei denen sie sich in der Minderheit waehnen. Medien bestimmen mit, was als Mehrheitsmeinung gilt.\n\n## Praktische Uebung\n\nVergleichen Sie die Titelseiten dreier Zeitungen am selben Tag:\n- Welche Themen erscheinen ueberall?\n- Welche nur bei einzelnen?\n- Was fehlt komplett?\n\nDiese Uebung schaerft das Bewusstsein fuer redaktionelle Auswahl.",
        "category": "Medienanalyse",
        "tags": ["Gatekeeping", "Nachrichtenauswahl", "Redaktionen", "Medientheorie"],
        "is_featured": True,
        "featured_position": 3,
        "meta_description": "Analyse der Mechanismen medialer Nachrichtenauswahl und ihrer gesellschaftlichen Auswirkungen."
    }
    response = requests.post(f"{BASE_URL}/articles/", json=article3, headers=headers)
    article3_id = response.json()["id"]
    article_ids.append(article3_id)
    print(f"Created Article 3 (ID: {article3_id})")

    # Add module
    module3 = {
        "module_type": "analysis",
        "header": "Einordnung",
        "title": "Historischer Kontext",
        "content": "Die Gatekeeping-Forschung begann in den 1950er Jahren mit David Manning White. Seine Studie \"The Gate Keeper\" untersuchte, wie ein einzelner Redakteur entschied, welche Agenturmeldungen gedruckt wurden."
    }
    requests.post(f"{BASE_URL}/articles/{article3_id}/modules", json=module3, headers=headers)
    print("  Added ANALYSIS module")

print("\n--- Publishing Articles ---")

# Publish all articles
for article_id in article_ids:
    response = requests.post(f"{BASE_URL}/articles/{article_id}/publish", headers=headers)
    if response.status_code == 200:
        print(f"Published article ID {article_id}")
    else:
        print(f"Article {article_id}: {response.json()}")

print("\n--- Generating Static Site ---")

# Generate static site
response = requests.post(f"{BASE_URL}/generator/build", headers=headers)
result = response.json()
print(f"Build result: {result}")

print("\n--- Done! ---")
print("Visit http://127.0.0.1:8000 to see the site")
print("Admin panel: http://127.0.0.1:8000/admin/")
