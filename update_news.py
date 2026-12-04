import json
import os
from datetime import datetime, timedelta, timezone
import feedparser
import requests

FLUX_RSS = {
    "Monde": [
        "https://www.francetvinfo.fr/monde.rss",
        "https://www.lemonde.fr/international/rss_full.xml",
    ],
    "France": [
        "https://www.francetvinfo.fr/france.rss",
        "https://www.lemonde.fr/politique/rss_full.xml",
    ],
    "Economie": [
        "https://www.francetvinfo.fr/economie.rss",
        "https://www.lemonde.fr/economie/rss_full.xml",
    ],
    "Tech": [
        "https://www.numerama.com/feed/",
        "https://www.francetvinfo.fr/internet.rss",
    ],
    "Intelligence Artificielle": [
        "https://www.actuia.com/feed/",
        "https://www.numerama.com/tech/intelligence-artificielle/feed/",
    ],
    "Sciences & Espace": [
        "https://www.futura-sciences.com/rss/actualites.xml",
        "https://www.sciencesetavenir.fr/rss.xml",
    ],
    "Jeux Vidéo & Pop Culture": [
        "https://www.jeuxvideo.com/rss/rss.xml",
        "https://fr.ign.com/feed.xml",
    ],
    "Musique & Sorties": [
        "https://www.franceinfo.fr/culture/musique.rss",
        "https://www.booska-p.com/feed/",
        "https://www.lemonde.fr/musiques/rss_full.xml",
    ],
    "Sport": [
        "https://www.francetvinfo.fr/sports.rss",
        "https://dwh.lequipe.fr/api/edito/rss?path=/Tous-sports",
    ],
    "Culture": [
        "https://www.francetvinfo.fr/culture.rss",
        "https://www.lemonde.fr/culture/rss_full.xml",
    ],
}

def collecter_articles():
    brut = {}
    for rubrique, urls in FLUX_RSS.items():
        articles = []
        for url in urls:
            flux = feedparser.parse(url)
            for entree in flux.entries[:6]:
                articles.append({
                    "titre": entree.get("title", "").strip(),
                    "resume": entree.get("summary", "")[:280].strip(),
                    "lien": entree.get("link", "").strip(),
                    "source": flux.feed.get("title", "Actualités")[:35],
                })
        brut[rubrique] = articles[:10]
    return brut

def construire_secours(brut, date_str, label_date):
    sections = []
    for nom, arts in brut.items():
        items = []
        for a in arts[:5]:
            items.append({
                "title": a["titre"],
                "summary": a["resume"] or a["titre"],
                "source": a["source"],
                "url": a["lien"],
                "tag": nom,
            })
        sections.append({"name": nom, "items": items})
    return {
        "date": date_str,
        "label": label_date,
        "top": [s["items"][0]["title"] for s in sections[:3] if s["items"]],
        "sections": sections,
        "figures": [],
        "micro": [],
    }

def synthetiser_ia(brut, date_str, label_date):
    token = os.environ.get("GITHUB_TOKEN", "")
    if not token:
        return construire_secours(brut, date_str, label_date)

    consigne = (
        f"Tu es journaliste. Synthetise ces actualites du {label_date} en JSON strict "
        "avec les cles : date, label, top (3 titres), sections (liste de {name, items:[{title,summary,source,url,tag}]}), "
        "figures (3 {value,label}), micro (2 {label,text}). Garde uniquement les URL fournies."
    )
    rep = requests.post(
        "https://models.inference.ai.azure.com/chat/completions",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json={
            "model": "gpt-4o-mini",
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": consigne},
                {"role": "user", "content": json.dumps(brut, ensure_ascii=False)},
            ],
        },
        timeout=45,
    )
    rep.raise_for_status()
    data = json.loads(rep.json()["choices"][0]["message"]["content"])
    data["date"] = date_str
    data["label"] = label_date
    return data

def main():
    hier = datetime.now(timezone.utc) - timedelta(days=1)
    date_str = hier.strftime("%Y-%m-%d")
    label_date = hier.strftime("%d/%m/%Y")

    brut = collecter_articles()
    try:
        edition = synthetiser_ia(brut, date_str, label_date)
    except Exception as e:
        print("Bascule mode secours :", e)
        edition = construire_secours(brut, date_str, label_date)

    try:
        with open("editions.json", "r", encoding="utf-8") as f:
            contenu = json.load(f)
    except FileNotFoundError:
        contenu = {"editions": []}

    editions = [ed for ed in contenu.get("editions", []) if ed.get("date") != date_str]
    editions.insert(0, edition)
    contenu["editions"] = editions[:365]

    with open("editions.json", "w", encoding="utf-8") as f:
        json.dump(contenu, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
