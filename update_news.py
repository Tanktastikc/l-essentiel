import json
import os
import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from google import genai
from google.genai import types

JOURS_FR = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS_FR = [
    "", "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre"
]

def format_date_fr(dt: datetime) -> str:
    jour_semaine = JOURS_FR[dt.weekday()]
    jour = "1er" if dt.day == 1 else str(dt.day)
    mois = MOIS_FR[dt.month]
    return f"{jour_semaine} {jour} {mois} {dt.year}"

def main():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("La variable d'environnement GEMINI_API_KEY est manquante.")

    client = genai.Client(api_key=api_key)

    paris_tz = ZoneInfo("Europe/Paris")
    hier = datetime.now(paris_tz) - timedelta(days=1)
    date_id = hier.strftime("%Y-%m-%d")
    date_fr = format_date_fr(hier)

    prompt = f"""
Tu es rédacteur en chef d'une revue de presse quotidienne française sobre, précise et rigoureusement sourcée.
Collecte les actualités vérifiées d'hier ({date_fr}) en France et dans le monde grâce à la recherche Google.

Règles strictes de qualité :
- N'invente AUCUNE information ni AUCUNE URL. Utilise uniquement des liens réels et vérifiables issus de tes recherches.
- Privilégie la fiabilité et la pertinence : 5 faits maximum par rubrique (moins si l'actualité est creuse), et 1 seul fait pour "bonne_nouvelle".
- Chaque fait dans "items" est un tableau de 5 ou 6 chaînes :
  [tag, titre, resume, url_source, nom_media] ou [tag, titre, resume, url_source, nom_media, pourquoi_ca_compte]

Renvoie UNIQUEMENT un objet JSON valide respectant exactement ce schéma :
{{
  "id": "{date_id}",
  "date": "Actualités du {date_fr}",
  "footer": "Actualités du {date_fr}. Chaque carte renvoie à sa source.",
  "figures": [
    {{ "l": "CAC 40", "v": "valeur · variation", "c": "fin" }},
    {{ "l": "Indicateur 2", "v": "valeur", "c": "fin" }},
    {{ "l": "Sport / Événement", "v": "résultat", "c": "foot" }}
  ],
  "micro": {{
    "stat": {{ "value": "Chiffre marquant", "desc": "Explication concise en 1 à 2 phrases." }},
    "quote": {{ "text": "« Citation marquante d'hier »", "author": "Auteur et contexte" }},
    "concept": {{ "term": "Terme technique de l'actu", "def": "Définition pédagogique en 2 phrases." }},
    "match": {{
      "title": "Titre du comparatif",
      "leftLabel": "🇫🇷 Côté A",
      "leftText": "Fait ou chiffre A",
      "rightLabel": "🌍 Côté B",
      "rightText": "Fait ou chiffre B"
    }}
  }},
  "summary": {{
    "agenda": "Résumé 1 ligne des dates à venir",
    "politique": "Résumé 1 ligne",
    "international": "Résumé 1 ligne",
    "finance": "Résumé 1 ligne",
    "pouvoir_achat": "Résumé 1 ligne",
    "tech": "Résumé 1 ligne",
    "social": "Résumé 1 ligne",
    "foot": "Résumé 1 ligne",
    "sciences": "Résumé 1 ligne",
    "culture": "Résumé 1 ligne",
    "bonne_nouvelle": "Résumé 1 ligne"
  }},
  "items": {{
    "agenda": [],
    "politique": [],
    "international": [],
    "finance": [],
    "pouvoir_achat": [],
    "tech": [],
    "social": [],
    "foot": [],
    "sciences": [],
    "culture": [],
    "bonne_nouvelle": []
  }},
  "top": [
    ["id_rubrique", "Info majeure 1 en une phrase"],
    ["id_rubrique", "Info majeure 2 en une phrase"],
    ["id_rubrique", "Info majeure 3 en une phrase"]
  ]
}}
"""

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            tools=[{"google_search": {}}],
            response_mime_type="application/json",
            temperature=0.2,
        ),
    )

    raw_text = response.text.strip()
    raw_text = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_text)
    nouvelle_edition = json.loads(raw_text)

    # Validation minimale de la structure
    assert "items" in nouvelle_edition and "top" in nouvelle_edition, "Structure JSON invalide"

    with open("editions.json", "r", encoding="utf-8") as f:
        data = json.load(f)

    # Remplace l'édition si elle existe déjà pour cette date, sinon l'ajoute
    data["editions"] = [e for e in data.get("editions", []) if e.get("id") != date_id]
    data["editions"].append(nouvelle_edition)

    # Conserve les 60 dernières éditions maximum pour garder un fichier léger
    data["editions"] = data["editions"][-60:]

    with open("editions.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"Édition {date_id} générée et ajoutée avec succès.")

if __name__ == "__main__":
    main()
