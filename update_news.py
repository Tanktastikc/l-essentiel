import datetime
import json
import os
import re
import xml.sax.saxutils as sax
import feedparser
import requests

FLUX_RSS = {
  "Intelligence Artificielle": [
        "https://www.actuia.com/feed/",
        "https://www.numerama.com/tech/intelligence-artificielle/feed/",
        "https://www.lebigdata.fr/feed",
    ],
    "Tech": [
        "https://www.numerama.com/feed/",
        "https://www.francetvinfo.fr/internet.rss",
        "https://www.frandroid.com/feed",
        "https://www.01net.com/rss/info/flux-rss/flux-toutes-les-actualites/",
    ],
    "Sciences & Espace": [
        "https://www.futura-sciences.com/rss/actualites.xml",
        "https://www.sciencesetavenir.fr/rss.xml",
        "https://www.cite-espace.com/feed/",
    ],
    "Jeux Vidéo & Pop Culture": [
        "https://www.jeuxvideo.com/rss/rss.xml",
        "https://fr.ign.com/feed.xml",
        "https://www.gamekult.com/feed.xml",
    ],
    "Musique & Sorties": [
        "https://www.franceinfo.fr/culture/musique.rss",
        "https://www.booska-p.com/feed/",
        "https://www.lemonde.fr/musiques/rss_full.xml",
        "https://www.radiofrance.fr/fip/rss",
    ],
    "Culture": [
        "https://www.francetvinfo.fr/culture.rss",
        "https://www.lemonde.fr/culture/rss_full.xml",
        "https://www.telerama.fr/rss/une.xml",
        "https://www.radiofrance.fr/franceculture/rss",
    ],
    "Sport": [
        "https://dwh.lequipe.fr/api/edito/rss?path=/Football",
        "https://www.francetvinfo.fr/sports.rss",
        "https://dwh.lequipe.fr/api/edito/rss?path=/Basket",
        "https://www.basketusa.com/feed/",
        "https://dwh.lequipe.fr/api/edito/rss?path=/Rugby",
        "https://www.rugbyrama.fr/rss.xml"
        "https://www.footmercato.net/flux-rss",
    ],
    "Économie": [
        "https://www.francetvinfo.fr/economie.rss",
        "https://www.lemonde.fr/economie/rss_full.xml",
        "https://www.latribune.fr/feed.xml",
        "https://www.lesechos.fr/rss/rss_une.xml",
    ],
    "France": [
        "https://www.francetvinfo.fr/france.rss",
        "https://www.lemonde.fr/politique/rss_full.xml",
        "https://www.lefigaro.fr/rss/figaro_actualites.xml",
        "https://www.20minutes.fr/feeds/rss-france.xml",
    ],
    "Monde": [
        "https://www.francetvinfo.fr/monde.rss",
        "https://www.lemonde.fr/international/rss_full.xml",
        "https://www.rfi.fr/fr/monde/rss",
        "https://www.france24.com/fr/rss",
    ], 
}

SECTIONS_META = [
    {"id": "monde", "label": "Monde", "icon": "🌍", "cls": "intl"},
    {"id": "france", "label": "France", "icon": "🇫🇷", "cls": "pol"},
    {"id": "economie", "label": "Économie", "icon": "💶", "cls": "fin"},
    {"id": "tech", "label": "Tech", "icon": "💻", "cls": "tech"},
    {"id": "ia", "label": "Intelligence Artificielle", "icon": "🤖", "cls": "tech"},
    {"id": "sciences", "label": "Sciences & Espace", "icon": "🚀", "cls": "sci"},
    {"id": "jv", "label": "Jeux Vidéo & Pop Culture", "icon": "🎮", "cls": "cult"},
    {"id": "musique", "label": "Musique & Sorties", "icon": "🎵", "cls": "cult"},
    {"id": "sport", "label": "Sport", "icon": "⚽", "cls": "foot"},
    {"id": "culture", "label": "Culture", "icon": "🎭", "cls": "soc"},
    {"id": "retro", "label": "Rétro", "icon": "🕰️", "cls": "soc"},
]

LABEL_TO_ID = {s["label"]: s["id"] for s in SECTIONS_META}


def nettoyer_html(texte):
    propre = re.sub(r"<[^>]+>", " ", texte or "")
    return re.sub(r"\s+", " ", propre).strip()


def collecter_articles():
    bruts = {}
    for rubrique, urls in FLUX_RSS.items():
        articles = []
        vus = set()
        for url in urls:
            try:
                flux = feedparser.parse(url)
                source = nettoyer_html(flux.feed.get("title", "")) or url.split("/")[2]
                for entry in flux.entries[:12]:
                    titre = nettoyer_html(entry.get("title", ""))
                    if not titre or titre.lower() in vus:
                        continue
                    vus.add(titre.lower())
                    resume = nettoyer_html(entry.get("summary", entry.get("description", "")))[:260]
                    articles.append({
                        "titre": titre,
                        "resume": resume,
                        "lien": entry.get("link", ""),
                        "source": source[:32],
                    })
            except Exception:
                continue
        bruts[rubrique] = articles[:20]
    return bruts

def chercher_retro_wikipedia():
    maintenant = datetime.datetime.now(datetime.timezone.utc)
    mois = maintenant.strftime("%m")
    jour = maintenant.strftime("%d")
    url_api = f"https://fr.wikipedia.org/api/rest_v1/feed/onthisday/events/{mois}/{jour}"
    headers = {"User-Agent": "LeCondenseJournal/1.0"}
    mots_france = ("france", "français", "française", "paris", "roi de france", "république", "napoleon", "napoléon", "gaulle", "versailles", "lyon", "marseille")

    try:
        r = requests.get(url_api, headers=headers, timeout=10)
        if r.status_code == 200:
            events = r.json().get("events", [])
            # 1. Chercher en priorité un événement lié à la France avant 1970
            avant_1970 = [e for e in events if e.get("year", 9999) < 1970]
            france_events = [
                e for e in avant_1970
                if any(m in e.get("text", "").lower() for m in mots_france)
            ]
            choix = france_events[0] if france_events else (avant_1970[0] if avant_1970 else None)

            if choix:
                annee = choix.get("year")
                texte = choix.get("text", "")
                pages = choix.get("pages", [])
                titre_page = pages[0].get("normalizedtitle", f"Événement de {annee}") if pages else f"Événement de {annee}"
                lien = pages[0].get("content_urls", {}).get("desktop", {}).get("page", "https://fr.wikipedia.org/wiki/Histoire_de_France") if pages else "https://fr.wikipedia.org/wiki/Histoire_de_France"
                extrait = pages[0].get("extract", texte) if pages else texte
                return [
                    ["Rétro", f"{annee} — {titre_page}", extrait, lien, "Wikipédia", texte]
                ]
    except Exception:
        pass

    return [
        ["Rétro", "1889 — Inauguration de la tour Eiffel", "La tour Eiffel est inaugurée à Paris à l'occasion de l'Exposition universelle de 1889, marquant le centenaire de la Révolution française.", "https://fr.wikipedia.org/wiki/Tour_Eiffel", "Wikipédia", "Symbole majeur de l'ingénierie et de l'histoire de France."]
    ]

def chercher_retro_wikipedia():
    maintenant = datetime.datetime.now(datetime.timezone.utc)
    mois = maintenant.strftime("%m")
    jour = maintenant.strftime("%d")
    url_api = f"https://fr.wikipedia.org/api/rest_v1/feed/onthisday/events/{mois}/{jour}"
    headers = {"User-Agent": "LEssentielJournal/1.0"}
    mots_france = ("france", "français", "française", "paris", "roi de france", "république", "napoleon", "napoléon", "gaulle", "versailles", "lyon", "marseille")

    try:
        r = requests.get(url_api, headers=headers, timeout=10)
        if r.status_code == 200:
            events = r.json().get("events", [])
            avant_1970 = [e for e in events if e.get("year", 9999) < 1970]
            france_events = [
                e for e in avant_1970
                if any(m in e.get("text", "").lower() for m in mots_france)
            ]
            choix = france_events[0] if france_events else (avant_1970[0] if avant_1970 else None)

            if choix:
                annee = choix.get("year")
                texte = choix.get("text", "")
                pages = choix.get("pages", [])
                titre_page = pages[0].get("normalizedtitle", f"Événement de {annee}") if pages else f"Événement de {annee}"
                lien = pages[0].get("content_urls", {}).get("desktop", {}).get("page", "https://fr.wikipedia.org/wiki/Histoire_de_France") if pages else "https://fr.wikipedia.org/wiki/Histoire_de_France"
                extrait = pages[0].get("extract", texte) if pages else texte
                return [
                    ["Rétro", f"{annee} — {titre_page}", extrait, lien, "Wikipédia", texte]
                ]
    except Exception:
        pass

    return [
        ["Rétro", "1889 — Inauguration de la tour Eiffel", "La tour Eiffel est inaugurée à Paris à l'occasion de l'Exposition universelle de 1889, marquant le centenaire de la Révolution française.", "https://fr.wikipedia.org/wiki/Tour_Eiffel", "Wikipédia", "Symbole majeur de l'ingénierie et de l'histoire de France."]
    ]


def construire_secours(bruts):
    items, summary, top = {}, {}, []
    deja_vus = set()

    for rub, arts in bruts.items():
        sid = LABEL_TO_ID.get(rub, rub.lower())
        selection = []
        for rub, arts in bruts.items():
        sid = LABEL_TO_ID.get(rub, rub.lower())
        selection = []

        if rub == "Sport":
            # 1. D'abord max 3 articles de Foot (priorité n°1)
            foot_sources = ("l'équipe", "foot mercato")
            for a in arts:
                cle_lien = a["lien"].strip().lower()
                cle_titre = re.sub(r"\W+", "", a["titre"].lower())[:50]
                if cle_lien in deja_vus or cle_titre in deja_vus:
                    continue
                is_foot = any(s in a["source"].lower() for s in foot_sources) and not any(
                    k in a["titre"].lower() for k in ("basket", "nba", "rugby", "top 14", "xv de france")
                )
                if is_foot and len(selection) < 3:
                    deja_vus.add(cle_lien)
                    deja_vus.add(cle_titre)
                    selection.append([rub, a["titre"], a["resume"] or a["titre"], a["lien"], a["source"], ""])

        # 2. Complète jusqu'à 6 articles pour chaque rubrique (Basket, Rugby, etc. pour le Sport)
        for a in arts:
            if len(selection) >= 6:
                break
            cle_lien = a["lien"].strip().lower()
            cle_titre = re.sub(r"\W+", "", a["titre"].lower())[:50]
            if cle_lien in deja_vus or cle_titre in deja_vus:
                continue
            if rub == "Sport":
                is_foot_extra = "foot" in a["source"].lower() or "foot" in a["lien"].lower()
                if is_foot_extra:
                    continue
            deja_vus.add(cle_lien)
            deja_vus.add(cle_titre)
            selection.append([rub, a["titre"], a["resume"] or a["titre"], a["lien"], a["source"], ""])

        # 3. Filet de sécurité pour garantir toujours 6 articles uniques par rubrique
        if len(selection) < 6:
            for a in arts:
                if len(selection) >= 6:
                    break
                if not any(x[3] == a["lien"] for x in selection):
                    selection.append([rub, a["titre"], a["resume"] or a["titre"], a["lien"], a["source"], ""])
        items[sid] = selection
        summary[sid] = f"{len(items[sid])} actualités sélectionnées."
        if selection and len(top) < 3:
            top.append([sid, selection[0][1]])

    items["retro"] = chercher_retro_wikipedia()
    summary["retro"] = "Éphéméride historique."

    return {

        "top": top,
        "summary": summary,
        "items": items,
        "figures": [
            {"l": "Rubriques", "v": str(len(items)), "c": "intl"},
            {"l": "Articles", "v": str(sum(len(v) for v in items.values())), "c": "fin"},
            {"l": "Mode", "v": "Flux RSS", "c": "tech"},
        ],
    }


def generer_avec_ia(bruts, date_str):
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        return construire_secours(bruts)

    condense = {
        rub: [{"t": a["titre"], "r": a["resume"][:140], "u": a["lien"], "s": a["source"]} for a in arts[:6]]
        for rub, arts in bruts.items()
    }
    prompt = (
        f"Tu es rédacteur en chef du journal quotidien 'Le Condensé' ({date_str}). "
        "À partir des brèves RSS fournies, produis UNIQUEMENT un JSON valide avec les clés :\n"
        "- 'top': liste de 3 éléments [id_section, phrase_accroche]\n"
        "- 'figures': liste de 3 objets {'l': label_court, 'v': valeur_choc, 'c': 'fin'|'intl'|'tech'}\n"
        "- 'summary': dict {id_section: resume_en_1_ligne}\n"
        "Génère EXACTEMENT 6 éléments par rubrique d'actualité (dont maximum 3 sur le football en priorité pour 'sport', complétés par 3 sur le basket, le rugby ou un événement mondial majeur), et 1 seul élément pour 'retro'.\n"
        "Pour la section 'retro' (absente des brèves RSS), génère 1 seul élément relatant un événement historique important survenu en France à cette même date (ou période) impérativement avant 1970 : "
        "['Rétro', 'Année — Titre', 'Résumé détaillé en 3 phrases.', 'https://fr.wikipedia.org/wiki/Histoire_de_France', 'Wikipédia / Archives', 'Pourquoi cet événement a marqué l’histoire'].\n"
        "- 'items': dict {id_section: [[tag, titre_clair, resume_2_phrases, url, source, pourquoi_ca_compte], ...]}. "
        "Si un sujet apparaît dans plusieurs sources, commence son tag par '🔥 Sujet majeur • '.\n"
        "RÈGLE ANTI-DOUBLON STRICTE : chaque événement ou sujet ne doit apparaître que dans UNE SEULE rubrique (la plus pertinente). Ne répète jamais la même info ou le même lien dans deux rubriques différentes.\n"
        f"IDs valides : {list(LABEL_TO_ID.values())}.\n"
        f"Données : {json.dumps(condense, ensure_ascii=False)}"
    )
    try:
        rep = requests.post(
            "https://models.github.ai/inference/chat/completions",
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            json={
                "model": "openai/gpt-4o-mini",
                "messages": [{"role": "user", "content": prompt}],
                "response_format": {"type": "json_object"},
                "temperature": 0.3,
            },
            timeout=55,
        )
        rep.raise_for_status()
        data = json.loads(rep.json()["choices"][0]["message"]["content"])
        if "items" in data and data["items"]:
            return data
    except Exception as err:
        print("Repli RSS suite à erreur IA :", err)
    return construire_secours(bruts)

def generer_bilan_hebdo(editions, date_id, date_label):
    semaine = editions[-7:]
    if not semaine:
        return None
    top_semaine = []
    items_hebdo = {s["id"]: [] for s in SECTIONS_META}
    for ed in semaine:
        for t in ed.get("top", [])[:1]:
            if len(top_semaine) < 5:
                top_semaine.append(t)
        for sid, arts in ed.get("items", {}).items():
            if sid in items_hebdo and arts:
                art = list(arts[0])
                art[0] = f"📅 {ed.get('id', '')} • {art[0]}"
                items_hebdo[sid].append(art)
    return {
        "id": f"{date_id}-hebdo",
        "date": f"Bilan de la semaine — {date_label}",
        "figures": [
            {"l": "Période", "v": f"{len(semaine)} jours", "c": "intl"},
            {"l": "Temps fort", "v": "Top 5", "c": "fin"},
            {"l": "Format", "v": "Hebdo", "c": "tech"},
        ],
        "top": top_semaine,
        "summary": {k: f"{len(v)} faits marquants de la semaine." for k, v in items_hebdo.items() if v},
        "items": {k: v[:5] for k, v in items_hebdo.items() if v},
        "footer": "Compilation hebdomadaire automatique générée le dimanche.",
    }


def ecrire_feed_rss(editions):
    lignes = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rss version="2.0"><channel>',
        "<title>L’Essentiel</title>",
        "<link>https://github.com</link>",
        "<description>L'essentiel de l'actualité quotidienne</description>",
        "<language>fr</language>",
    ]
    for ed in reversed(editions[-5:]):
        for sid, arts in ed.get("items", {}).items():
            for a in arts[:2]:
                titre = sax.escape(f"[{ed.get('id', '')}] {a[1]}")
                desc = sax.escape(a[2])
                lien = sax.escape(a[3] if str(a[3]).startswith("http") else "https://github.com")
                lignes.append(f"<item><title>{titre}</title><description>{desc}</description><link>{lien}</link></item>")
    lignes.append("</channel></rss>")
    with open("feed.xml", "w", encoding="utf-8") as f:
        f.write("\n".join(lignes))


def main():
    maintenant = datetime.datetime.now(datetime.timezone.utc)
    hier = maintenant - datetime.timedelta(days=1)
    date_id = maintenant.strftime("%Y-%m-%d")
    date_label = maintenant.strftime("Édition du %d/%m/%Y")

    bruts = collecter_articles()
    synthese = generer_avec_ia(bruts, date_label)

    nouvelle_edition = {
        "id": date_id,
        "date": date_label,
        "figures": synthese.get("figures", []),
        "top": synthese.get("top", []),
        "summary": synthese.get("summary", {}),
        "items": synthese.get("items", {}),
        "footer": f"Généré automatiquement le {maintenant.strftime('%d/%m/%Y à %H:%M UTC')}.",
    }

    if os.path.exists("editions.json"):
        with open("editions.json", "r", encoding="utf-8") as f:
            contenu = json.load(f)
    else:
        contenu = {"sections": SECTIONS_META, "editions": []}

    contenu["sections"] = SECTIONS_META
    editions = [e for e in contenu.get("editions", []) if e.get("id") != date_id]
    editions.append(nouvelle_edition)

    if maintenant.weekday() == 6:
        hebdo_id = f"{date_id}-hebdo"
        editions = [e for e in editions if e.get("id") != hebdo_id]
        bilan = generer_bilan_hebdo(editions, date_id, date_label)
        if bilan:
            editions.append(bilan)

    contenu["editions"] = editions[-365:]
    with open("editions.json", "w", encoding="utf-8") as f:
        json.dump(contenu, f, ensure_ascii=False, indent=2)

    ecrire_feed_rss(contenu["editions"])
    print(f"Édition {date_id} enregistrée ({len(contenu['editions'])} éditions en archive).")


if __name__ == "__main__":
    main()
