"""
Actu et événements (21/10/2026)

Deux choses :
1. Calendrier : les événements datés (GTA 6, AG Tesla…) de evenements_calendrier.txt et ceux
   ajoutés avec /evenement. Rappel 14 et 7 jours avant, la veille et le jour J — seulement pour les
   événements « majeurs » (inédits et très attendus) ; les fêtes qui reviennent chaque année sont
   « récurrentes » : mesurées pour comparer, sans rappel (16/11, demande d'Alex). Si tu as une position
   dont le nom colle à l'événement, on te rappelle de vendre avant (ces tokens s'effondrent souvent le
   jour J).
2. Radar actu : toutes les 30 min, les recherches qui montent sur Google (États-Unis, là où naissent
   la plupart des memecoins). Seules les grosses actus passent (voir RADAR_*). 6 h plus tard, on
   regarde si un token du sujet a tenu.
3. Catégorie prioritaire (31/10) : tout ce qui touche à Musk (Tesla, SpaceX, Grok…), et les mots-clés
   d'un événement du calendrier le jour J et le lendemain, passent dès 2 000 recherches, même sans
   token : avec Musk, la hype part en quelques heures (Roadster volant : pic ~4 h après la démo).
   Compteur à part, qui ne prend pas la place des autres notifs actu.

Leçon des alertes : les premiers tokens nés sur une actu meurent presque tous (bots, clones). La notif
sert à savoir qu'un sujet chauffe ; un token ne vaut le coup que s'il tient plusieurs heures.

4. Règle des grands événements (01/12, mode calme choisi par Alex) : pour un événement « majeur »,
   une fiche à J−14 avec les 3 tokens les plus sûrs du sujet, un point à J−7, « vends au plus tard
   demain » à J−2. Les tokens de la fiche sont suivis en fictif (5 € chacun, moitié vendue à x2, tout
   vendu à J−1) : le résultat arrive avec le bilan J+7 et dans le bilan de la semaine.
   Le radar actu est réduit à Musk et au jour J des événements majeurs (2 notifs par jour au plus).

Commandes : /actu (sujets des dernières 24 h), /evenements (à venir),
/evenement AAAA-MM-JJ Nom [mots-clés…] (ajouter), /oublie Nom (retirer).
"""
import html
import json
import re
import time
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import requests

import outils as v

try:
    from zoneinfo import ZoneInfo
    PARIS = ZoneInfo("Europe/Paris")
except Exception:
    PARIS = timezone(timedelta(hours=2))

FICHIER = Path("alertes/evenements.json")
CALENDRIER = Path("evenements_calendrier.txt")

TRENDS_URL = "https://trends.google.com/trending/rss"
TRENDS_PAYS = ("US",)
RADAR_TOUTES_MIN = 30
RADAR_TRAFIC_MIN = 20_000         # 31/10 (2) : seulement les grosses actus (10 000 laissait encore trop passer)
RADAR_TOKEN_LIQ = 10_000          # il faut AUSSI au moins un token vivant dessus (≥ 10 k$ de liquidité)
RADAR_SANS_TOKEN = 200_000        # exception : événement énorme, même sans token
RADAR_SANS_TOKEN_SPORT = 500_000  # pour le sport, il faut que ce soit gigantesque (finale de Coupe du monde)
RADAR_MAX_JOUR = 0                # 01/12 mode calme : plus de notifs actu « classiques » (avant : 3 par jour)
RADAR_MAX_PASSAGE = 2             # et 2 par passage, toutes catégories (pas de rafale au démarrage)
PRIO_TRAFIC_MIN = 2_000           # Musk et événements du jour : dès 2 000 recherches, même sans token
PRIO_MAX_JOUR = 2                 # compteur à part pour cette catégorie (01/12 mode calme : 2, avant 5)
PRIO_EVT_JOURS = (0, 1)           # mots-clés d'un événement prioritaires le jour J et le lendemain (48 h)
MUSK = re.compile(r"\b(elon|musk|tesla|spacex|starship|starlink|xai|grok|optimus|neuralink|cybertruck|"
                  r"cybercab|robotaxi|roadster|boring company|dogecoin)\b", re.I)
MOTS_MUSK = {"elon", "musk", "tesla", "spacex", "starship", "starlink", "xai", "grok", "optimus",
             "neuralink", "cybertruck", "cybercab", "robotaxi", "roadster", "boring", "company", "dogecoin"}
SPORT = re.compile(r"espn|cbssports|bleacherreport|si\.com|nfl|nba|mlb|nhl|ncaa|/sports?/|football|"
                   r"baseball|basketball|soccer|tennis|golf|athletic|247sports|onsi|yardbarker|gmenhq",
                   re.I)
TOKEN_LIQ_VIVANT = 1_000          # sous 1 k$ de liquidité, un token est mort
SUIVI_H = 6                       # nouvelles du sujet 6 h après la notif
TOKEN_AGE_MIN_H = 3               # un token « qui tient » : au moins 3 h…
TOKEN_LIQ_MIN = 20_000            # …20 k$ de liquidité…
TOKEN_MCAP_MIN = 100_000          # …et 100 k$ de mcap
CHAINES = ("solana", "bsc", "base")
EVT_TOKEN_LIQ = 10_000           # tokens « solides » d'un événement : 10 k$ de liquidité…
EVT_TOKEN_VOL = 5_000            # …et encore 5 k$ de volume sur 24 h (sinon personne ne le trade)
MOTS_VIDES = {"the", "and", "for", "with", "from", "this", "that", "what", "when", "where", "how",
              "who", "why", "news", "today", "live", "game", "vs", "les", "des", "une", "pour", "dans"}

_etat = {"vus": {}, "sujets": [], "rappels": {}, "ajouts": [], "retires": [], "dernier_radar": 0,
         "envois": [], "envois_prio": [], "mesures": {}, "regle": {}}


# ---------------------------------------------------------------- état
def charger():
    global _etat
    if FICHIER.exists():
        try:
            _etat = {**_etat, **json.loads(FICHIER.read_text())}
        except json.JSONDecodeError:
            pass
    return _etat


def sauver():
    now = time.time()
    _etat["vus"] = {k: ts for k, ts in _etat["vus"].items() if now - ts < 3 * 86400}
    _etat["sujets"] = [s for s in _etat["sujets"] if now - s["ts"] < 3 * 86400]
    _etat["envois"] = [ts for ts in _etat["envois"] if now - ts < 86400]
    _etat["envois_prio"] = [ts for ts in _etat["envois_prio"] if now - ts < 86400]
    aujourd_hui = date.today().isoformat()
    _etat["rappels"] = {k: d for k, d in _etat["rappels"].items() if d >= aujourd_hui[:7]}
    _etat["mesures"] = {k: m for k, m in (_etat.get("mesures") or {}).items()
                        if m.get("date", "9999") >= (date.today() - timedelta(days=60)).isoformat()}
    _etat["regle"] = {k: r for k, r in (_etat.get("regle") or {}).items()
                      if r.get("date", "9999") >= (date.today() - timedelta(days=120)).isoformat()}
    FICHIER.parent.mkdir(exist_ok=True)
    v.ecrire_json(FICHIER, _etat, separators=(",", ":"))


# ---------------------------------------------------------------- outils
def _usd(x):
    x = x or 0
    if x >= 1e6:
        return f"{x / 1e6:.2f} M$"
    if x >= 1e3:
        return f"{x / 1e3:.0f} k$"
    return f"{x:.0f} $"


def _norm(txt):
    return re.sub(r"[^a-z0-9]", "", str(txt or "").lower())


def _mots(sujet):
    """Mots qui identifient le sujet dans le nom d'un token. Pour un sujet en plusieurs mots, un
    prénom seul ne suffit pas (« brian cashman » ne doit pas trouver tous les $BRIAN) : on garde le
    sujet collé et le dernier mot (souvent le nom de famille) s'il fait au moins 5 lettres."""
    mots = [_norm(m) for m in re.split(r"[\s\-_/]+", sujet)]
    mots = [m for m in mots if len(m) >= 3 and m not in MOTS_VIDES]
    colle = _norm(sujet)
    if len(mots) <= 1:
        return [colle] if len(colle) >= 3 else []
    return [colle] + ([mots[-1]] if len(mots[-1]) >= 5 else [])


def correspond(nom, sujet):
    """Le nom (ou ticker) du token reprend-il le sujet ? Sujet collé, nom de famille, ou au moins
    deux mots du sujet (« Flying Tesla » pour « tesla flying car »)."""
    nom = _norm(nom)
    if any(m in nom for m in _mots(sujet)):
        return True
    mots = [_norm(m) for m in re.split(r"[\s\-_/]+", sujet)]
    mots = [m for m in mots if len(m) >= 3 and m not in MOTS_VIDES]
    return len(mots) >= 2 and sum(m in nom for m in mots) >= 2


def _trafic(txt):
    m = re.match(r"\s*([\d.,]+)\s*([KkMm]?)", str(txt or ""))
    if not m:
        return 0
    n = float(m.group(1).replace(",", ""))
    return int(n * {"k": 1e3, "m": 1e6}.get(m.group(2).lower(), 1))


# ---------------------------------------------------------------- tokens liés à un sujet
def tokens_du_sujet(sujet, fenetre_h=48):
    """Tokens nés récemment dont le nom ou le ticker reprend le sujet (DexScreener)."""
    if not _mots(sujet):
        return []
    d = v.get_json(f"{v.DS}/latest/dex/search", params={"q": sujet}) or {}
    now_ms = time.time() * 1000
    best = {}
    for p in d.get("pairs") or []:
        if p.get("chainId") not in CHAINES or not p.get("pairCreatedAt"):
            continue
        age_h = (now_ms - p["pairCreatedAt"]) / 3.6e6
        if age_h > fenetre_h:
            continue
        b = p.get("baseToken") or {}
        if not (correspond(b.get("name"), sujet) or correspond(b.get("symbol"), sujet)):
            continue
        liq = (p.get("liquidity") or {}).get("usd") or 0
        if liq < TOKEN_LIQ_VIVANT:
            continue                      # token mort ou vide : il ne compte pas
        cle = f"{p['chainId']}:{b.get('address')}"
        if cle not in best or liq > best[cle]["liq"]:
            best[cle] = {"symbol": b.get("symbol"), "chain": p["chainId"], "address": b.get("address"),
                         "key": v.key_of(p["chainId"], b.get("address") or ""),
                         "age_h": age_h, "liq": liq, "mcap": p.get("marketCap") or p.get("fdv") or 0,
                         "chg_6h": (p.get("priceChange") or {}).get("h6") or 0, "url": p.get("url"),
                         "vol_24h": (p.get("volume") or {}).get("h24") or 0}
    return sorted(best.values(), key=lambda t: -t["mcap"])


def _ligne_token(t):
    return (f"<a href=\"{t['url']}\">${html.escape(str(t['symbol']))}</a> ({t['chain']}) "
            f"{_usd(t['mcap'])} · liq {_usd(t['liq'])} · {t['age_h']:.0f} h")


# ---------------------------------------------------------------- radar actu
def lire_tendances():
    sujets = []
    ns = {"ht": "https://trends.google.com/trending/rss"}
    for pays in TRENDS_PAYS:
        try:
            r = requests.get(TRENDS_URL, params={"geo": pays}, headers=v.UA, timeout=20)
            racine = ET.fromstring(r.content)
        except (requests.RequestException, ET.ParseError) as e:
            print(f"[warn] tendances Google {pays} : {type(e).__name__}")
            continue
        for it in racine.iter("item"):
            titre = (it.findtext("title") or "").strip()
            if not titre:
                continue
            news = it.find("ht:news_item", ns)
            titres = [t for t in (n.findtext("ht:news_item_title", default="", namespaces=ns)
                                  for n in it.findall("ht:news_item", ns)) if t]
            sujets.append({
                "sujet": titre, "pays": pays, "titres": titres,
                "trafic": _trafic(it.findtext("ht:approx_traffic", default="", namespaces=ns)),
                "titre": (news.findtext("ht:news_item_title", default="", namespaces=ns) if news is not None else ""),
                "source": (news.findtext("ht:news_item_source", default="", namespaces=ns) if news is not None else ""),
                "lien": (news.findtext("ht:news_item_url", default="", namespaces=ns) if news is not None else ""),
            })
    return sujets


def _mots_distinctifs(txt):
    return {_norm(m) for m in re.split(r"[\s\-_/:,.!?'’\"]+", txt or "") if len(_norm(m)) >= 4} - MOTS_VIDES


def _deja_couvert(s, now, ignorer=frozenset()):
    """Même actu déjà envoyée en 12 h ? `ignorer` : mots trop communs dans une catégorie (pour Musk,
    « tesla » en commun ne veut pas dire « même actu » : résultats trimestriels ≠ voiture volante)."""
    mots = {_norm(m) for m in re.split(r"[\s\-_/]+", s["sujet"]) if len(_norm(m)) >= 3} - MOTS_VIDES - ignorer
    titre = _mots_distinctifs(s.get("titre")) - ignorer
    for x in _etat["sujets"]:
        if now - x["ts"] > 12 * 3600:
            continue
        if s["lien"] and s["lien"] == x.get("lien"):
            return True
        autres = {_norm(m) for m in re.split(r"[\s\-_/]+", x["sujet"]) if len(_norm(m)) >= 3} - MOTS_VIDES
        if any(len(m) >= 4 for m in mots & autres):
            return True                   # un mot distinctif en commun (« como », « trump »…) en 12 h
        if len(titre & _mots_distinctifs(x.get("titre"))) >= 4:
            return True                   # même article sous un autre nom de recherche
    return False


# ---------------------------------------------------------------- catégorie prioritaire
def _motif(mot):
    """« gta6 » doit trouver « GTA 6 », « blackfriday » « Black Friday », « jayz » « Jay-Z »,
    mais « vote » ne doit pas trouver « devoted »."""
    lettres = _norm(mot)
    return re.compile(r"\b" + r"[\s\-'.]*".join(map(re.escape, lettres)) + r"\b", re.I)


def evenements_actifs(auj=None):
    """Événements du calendrier dont c'est le jour J ou le lendemain."""
    auj = auj or datetime.now(PARIS).date()
    actifs = []
    for e in evenements():
        try:
            ecart = (auj - date.fromisoformat(e["date"])).days
        except ValueError:
            continue
        if ecart in PRIO_EVT_JOURS and e.get("type") != "recurrent":
            mots = [m for m in e["mots"] + [e["nom"]] if len(_norm(m)) >= 4 and not _norm(m).isdigit()]
            actifs.append({**e, "motifs": [_motif(m) for m in mots], "ignorer": {_norm(m) for m in mots}})
    return actifs


def categorie(s, actifs):
    """('musk', None), ('evenement', e) ou (None, None). On regarde la recherche ET les titres
    d'articles : « flying car » est une actu Musk si l'article parle de Tesla."""
    texte = " ".join([s["sujet"]] + s.get("titres", []))
    if MUSK.search(texte):
        return "musk", None
    for e in actifs:
        if any(m.search(texte) for m in e["motifs"]):
            return "evenement", e
    return None, None


def radar(envoyer):
    now = time.time()
    if now - _etat["dernier_radar"] < RADAR_TOUTES_MIN * 60:
        return
    _etat["dernier_radar"] = now
    actifs = evenements_actifs()
    sujets = lire_tendances()
    for s in sujets:
        s["cat"], s["evt"] = categorie(s, actifs)
    envoyes = 0
    # catégorie prioritaire d'abord : elle ne doit pas attendre derrière une grosse actu classique
    for s in sorted(sujets, key=lambda s: (s["cat"] is None, -s["trafic"])):
        cle = _norm(s["sujet"])
        if not cle or cle in _etat["vus"]:
            continue
        if s["cat"]:
            if s["trafic"] < PRIO_TRAFIC_MIN:
                continue                  # pas encore assez gros : on le reverra s'il grossit
            if envoyes >= RADAR_MAX_PASSAGE:
                continue                  # pas marqué « vu » : repris au passage suivant (30 min)
            toks = tokens_du_sujet(s["sujet"])
            _etat["vus"][cle] = now
            ignorer = MOTS_MUSK if s["cat"] == "musk" else s["evt"]["ignorer"]
            if _deja_couvert(s, now, ignorer) or len(_etat["envois_prio"]) >= PRIO_MAX_JOUR:
                continue
        else:
            if s["trafic"] < RADAR_TRAFIC_MIN:
                continue                  # pas encore assez gros : on le reverra s'il grossit
            toks = tokens_du_sujet(s["sujet"])
            vivants = [t for t in toks if t["liq"] >= RADAR_TOKEN_LIQ]
            sport = bool(SPORT.search(f"{s['lien']} {s['source']} {s['titre']}"))
            seuil_seul = RADAR_SANS_TOKEN_SPORT if sport else RADAR_SANS_TOKEN
            if not vivants and s["trafic"] < seuil_seul:
                continue                  # aucun vrai token dessus (pour l'instant)
            _etat["vus"][cle] = now
            if _deja_couvert(s, now):
                continue                  # même actu sous un autre nom (« como vs man utd » / « como - manchester united »)
            if len(_etat["envois"]) >= RADAR_MAX_JOUR or envoyes >= RADAR_MAX_PASSAGE:
                continue
        envoyes += 1
        if envoyer(message_radar(s, toks)):
            _etat["envois_prio" if s["cat"] else "envois"].append(now)
        _etat["sujets"].append({"ts": now, "sujet": s["sujet"], "trafic": s["trafic"], "lien": s["lien"],
                                "titre": s["titre"], "cat": s["cat"], "tokens": len(toks), "suivi": False})


def message_radar(s, toks):
    trafic = f"{format(s['trafic'], ',').replace(',', ' ')}+ recherches Google, {s['pays']}"
    if s["cat"] == "musk":
        lignes = [f"🚀 <b>Musk : {html.escape(s['sujet'])}</b> ({trafic})"]
    elif s["cat"] == "evenement":
        lignes = [f"📅 <b>{html.escape(s['evt']['nom'])} : {html.escape(s['sujet'])}</b> ({trafic})"]
    else:
        lignes = [f"📰 <b>Sujet chaud : {html.escape(s['sujet'])}</b> ({trafic})"]
    if s["titre"]:
        lien = f"<a href=\"{s['lien']}\">{html.escape(s['titre'])}</a>" if s["lien"] else html.escape(s["titre"])
        lignes.append(f"🗞️ {lien}" + (f" — {html.escape(s['source'])}" if s["source"] else ""))
    if toks:
        lignes.append(f"🪙 {len(toks)} token(s) déjà né(s) dessus en 48 h :")
        lignes += [f"   · {_ligne_token(t)}" for t in toks[:3]]
    else:
        lignes.append("🪙 Aucun token sur ce sujet pour l'instant.")
    if s["cat"] == "musk":
        lignes.append("<i>Catégorie Musk : prévenu dès 2 000 recherches, c'est peut-être le début. Pour le "
                      "Roadster volant, le plus gros token a culminé ~4 h après la démo, puis −95 %. "
                      f"Les premiers tokens meurent presque tous : je te dis dans {SUIVI_H} h si l'un d'eux a tenu.</i>")
    elif s["cat"] == "evenement":
        lignes.append("<i>Jour de l'événement : prévenu dès 2 000 recherches. La hype retombe souvent le jour J, "
                      f"ne cours pas après. Je te dis dans {SUIVI_H} h si un token a tenu.</i>")
    else:
        lignes.append(f"<i>Les premiers tokens d'une actu meurent presque tous. Je te dis dans {SUIVI_H} h "
                      "si l'un d'eux a tenu.</i>")
    return "\n".join(lignes)


def suivis(envoyer):
    """6 h après : un token du sujet a-t-il tenu ?"""
    now = time.time()
    for s in _etat["sujets"]:
        if s["suivi"] or now - s["ts"] < SUIVI_H * 3600:
            continue
        s["suivi"] = True
        toks = tokens_du_sujet(s["sujet"], fenetre_h=SUIVI_H + 48)
        tiennent = [t for t in toks if t["age_h"] >= TOKEN_AGE_MIN_H and t["liq"] >= TOKEN_LIQ_MIN
                    and t["mcap"] >= TOKEN_MCAP_MIN]
        if not toks:
            continue                      # rien n'est né dessus : pas la peine de te déranger
        if tiennent:
            lignes = [f"🧭 <b>{html.escape(s['sujet'])}</b>, {SUIVI_H} h après : "
                      f"{len(tiennent)} token(s) tiennent sur {len(toks)}"]
            lignes += [f"   · {_ligne_token(t)} · {t['chg_6h']:+.0f} % sur 6 h" for t in tiennent[:3]]
            lignes.append("<i>Envoie l'adresse à Claude pour l'analyse avant d'acheter.</i>")
        else:
            continue                      # 01/12 mode calme : rien n'a tenu, pas la peine de te déranger
        envoyer("\n".join(lignes))


# ---------------------------------------------------------------- calendrier
def evenements():
    """Liste des événements : fichier + ajouts par /evenement, moins ceux retirés."""
    liste = []
    if CALENDRIER.exists():
        for ligne in CALENDRIER.read_text(encoding="utf-8").splitlines():
            ligne = ligne.split("#", 1)[0].strip()
            parts = [p.strip() for p in ligne.split("|")]
            if len(parts) >= 2 and re.fullmatch(r"\d{4}-\d{2}-\d{2}", parts[0]):
                mots = [m.strip() for m in (parts[2] if len(parts) > 2 else "").split(",") if m.strip()]
                typ = _norm(parts[3]) if len(parts) > 3 and parts[3] else "majeur"
                liste.append({"date": parts[0], "nom": parts[1], "mots": mots,
                              "type": "recurrent" if typ.startswith("recur") else "majeur"})
    liste += _etat["ajouts"]
    retires = {_norm(n) for n in _etat["retires"]}
    return sorted([e for e in liste if _norm(e["nom"]) not in retires], key=lambda e: e["date"])


def _positions_liees(e, positions):
    mots = {_norm(m) for m in e["mots"] + [e["nom"]] if len(_norm(m)) >= 3}
    return [p["symbol"] for p in (positions or {}).values()
            if len(_norm(p.get("symbol"))) >= 3
            and any(m in _norm(p.get("symbol")) or _norm(p.get("symbol")) in m for m in mots)]


def tokens_evenement(e):
    """Tokens solides liés à un événement, quel que soit leur âge : on cherche chaque mot-clé."""
    vus, tous = set(), []
    # 16/11 : pour une fête qui revient chaque année, on garde aussi les tokens des années passées
    # (un token qui remonterait à chaque Noël serait né il y a longtemps)
    fenetre = 24 * 365 * (5 if e.get("type") == "recurrent" else 1)
    for mot in (e["mots"] or [e["nom"]])[:4]:
        for t in tokens_du_sujet(mot, fenetre_h=fenetre):
            cle = f"{t['chain']}:{t['address']}"
            if cle not in vus:
                vus.add(cle)
                tous.append(t)
    solides = [t for t in tous if t["liq"] >= EVT_TOKEN_LIQ and t["vol_24h"] >= EVT_TOKEN_VOL]
    return sorted(solides, key=lambda t: -t["mcap"]), len(tous)


def _ligne_evt(t):
    age = f"{t['age_h']:.0f} h" if t["age_h"] < 48 else f"{t['age_h'] / 24:.0f} j"
    return (f"<a href=\"{t['url']}\">${html.escape(str(t['symbol']))}</a> ({t['chain']}) "
            f"{_usd(t['mcap'])} · liq {_usd(t['liq'])} · vol 24 h {_usd(t['vol_24h'])} · {age}")


# ---------------------------------------------------------------- règle des grands événements (01/12)
REGLE_FICHE_J = 14            # fiche 14 jours avant : les tokens les plus sûrs du sujet
REGLE_FICHE_DERNIER_J = 7     # événement ajouté tard : fiche jusqu'à J−7 ; après, trop tard pour jouer
REGLE_POINT_J = 7             # point sur les tokens de la fiche
REGLE_VENTE_J = 2             # « vends au plus tard demain » (GTA 6 : sommet à J−2)
REGLE_SORTIE_J = 1            # vente fictive la veille
REGLE_NB = 3                  # tokens par fiche, au plus
REGLE_MCAP_MIN, REGLE_LIQ_MIN, REGLE_AGE_MIN_H = 300_000, 30_000, 72
REGLE_ESSAIS = 8              # candidats vérifiés au plus (sécurité, gros porteurs, Fomo)
REGLE_MISE = 5.0              # € fictifs par token
REGLE_FRAIS_PCT, REGLE_FRAIS_MIN = 0.005, 0.10     # frais Fomo par ordre, minimum 0,10 €
REGLE_SUIVI_MIN = 60          # tokens de la fiche relevés toutes les heures


def choisir_tokens(e, securite=None, concentration=None):
    """Les REGLE_NB plus gros tokens du sujet qui passent tout : taille, âge, achetables sur Fomo,
    sécurité (RugCheck/GoPlus et dev), gros porteurs. Renvoie (choisis, refus, nb_candidats),
    ou None si Jupiter ne répond pas (on réessaie au passage suivant)."""
    solides, _ = tokens_evenement(e)
    cands = [t for t in solides if t["mcap"] >= REGLE_MCAP_MIN and t["liq"] >= REGLE_LIQ_MIN
             and t["age_h"] >= REGLE_AGE_MIN_H][:REGLE_ESSAIS]
    sol = [t["address"] for t in cands if t["chain"] == "solana"]
    jup = v.jupiter_infos(sol) if sol else {}
    if jup is None:
        return None
    choisis, refus = [], []
    for t in cands:
        if len(choisis) >= REGLE_NB:
            break
        t = dict(t)
        ok, raison = v.filtre_fomo(t["chain"], jup.get(t["address"]) if t["chain"] == "solana" else None)
        if ok and securite:
            ok, raison = securite(t)
            t["sec"] = re.sub(r"<[^>]+>", "", str(raison)).split("\n")[0][:80]
        if ok and concentration:
            ok, raison = concentration(t)
        if not ok:
            refus.append(f"${t['symbol']} : {re.sub(r'<[^>]+>', '', str(raison)).split(chr(10))[0][:60]}")
            continue
        choisis.append(t)
    return choisis, refus, len(cands)


def _frais_regle(valeur):
    """Frais d'un ordre en fraction de la mise, pour un ordre valant `valeur` mises."""
    return max(REGLE_FRAIS_PCT * valeur * REGLE_MISE, REGLE_FRAIS_MIN) / REGLE_MISE


def resultat_token(tk):
    """Gain net de frais en fraction de la mise (positions encore ouvertes au dernier relevé)."""
    x = tk.get("x", 1.0)
    final = tk["reste"] * x
    frais = _frais_regle(1.0) + (_frais_regle(1.0) if tk["moitie"] else 0)
    vendu = tk.get("vendu", final)            # valeur de la dernière vente (ou à venir)
    if vendu * REGLE_MISE > REGLE_FRAIS_MIN:
        frais += _frais_regle(vendu)
    return tk["cash"] + final - 1.0 - frais


def _lignes_regle(r):
    lignes, total = [], 0.0
    for tk in r["tokens"]:
        g = resultat_token(tk)
        total += g
        etat = ("mort ☠️" if tk.get("mort") else
                f"x{tk.get('x', 1):.2f} ({(tk.get('x', 1) - 1) * 100:+.0f} %)" + (" · moitié vendue à x2 ✅" if tk["moitie"] else ""))
        lignes.append(f"   · ${html.escape(str(tk['symbol']))} : {etat} · net {g * REGLE_MISE:+.2f} €")
    return lignes, total * REGLE_MISE


def _mcaps(cles):
    """{clé: mcap} pour une liste de clés « chaîne:adresse » ; une clé absente d'une réponse valide =
    token sans pool (mort). Une chaîne qui ne répond pas est absente du résultat."""
    par_chaine, res = {}, {}
    for k in cles:
        par_chaine.setdefault(k.split(":")[0], []).append(k.split(":", 1)[1])
    for chaine, adrs in par_chaine.items():
        d = v.get_json(f"{v.DS}/tokens/v1/{chaine}/{','.join(adrs[:30])}")
        if not isinstance(d, list):
            continue
        meilleur = {}
        for p in d:
            b = (p.get("baseToken") or {}).get("address") or ""
            k = v.key_of(chaine, b)
            liq = (p.get("liquidity") or {}).get("usd") or 0
            mc = p.get("marketCap") or p.get("fdv") or 0
            if mc and (k not in meilleur or liq > meilleur[k][0]):
                meilleur[k] = (liq, mc)
        for a in adrs:
            k = v.key_of(chaine, a)
            res[k] = meilleur[k][1] if k in meilleur else 0.0
    return res


def suivre_regle():
    """Toutes les heures : prix des tokens des fiches, moitié vendue à x2, tout vendu à J−1 (fictif)."""
    now = time.time()
    if now - _etat.get("regle_releve", 0) < REGLE_SUIVI_MIN * 60:
        return
    _etat["regle_releve"] = now
    maintenant = datetime.now(PARIS)
    for r in (_etat.get("regle") or {}).values():
        ouverts = [tk for tk in r["tokens"] if not tk.get("fini")]
        if r.get("fini") or not ouverts:
            r["fini"] = True
            continue
        mcs = _mcaps([tk["key"] for tk in ouverts])
        reste_j = (date.fromisoformat(r["date"]) - maintenant.date()).days
        sortie = reste_j < REGLE_SORTIE_J or (reste_j == REGLE_SORTIE_J and maintenant.hour >= 9)
        for tk in ouverts:
            if tk["key"] not in mcs:
                continue                      # DexScreener muet : on reverra dans une heure
            mc = mcs[tk["key"]]
            if not mc:
                tk.update(x=0.0, mort=True, fini=True, vendu=0.0, reste=0.0)
                continue
            tk["x"] = mc / tk["mcap0"]
            tk["x_max"] = max(tk.get("x_max", 1.0), tk["x"])
            if not tk["moitie"] and tk["x"] >= 2:
                tk.update(moitie=True, cash=tk["cash"] + 1.0, reste=0.5)   # ordre de vente posé à x2
            if sortie:
                tk["vendu"] = tk["reste"] * tk["x"]
                tk.update(cash=tk["cash"] + tk["vendu"], reste=0.0, fini=True)
        r["fini"] = all(tk.get("fini") for tk in r["tokens"])


def _message_fiche(e, jour, reste, liees, securite, concentration):
    """(texte, entrée de suivi), ou None si Jupiter ne répond pas."""
    res = choisir_tokens(e, securite, concentration)
    if res is None:
        return None
    choisis, refus, n = res
    veille = (jour - timedelta(days=REGLE_SORTIE_J)).strftime("%d/%m")
    lignes = [f"🎬 <b>Grand événement : {html.escape(e['nom'])}</b> dans <b>{reste} jours</b> ({jour.strftime('%d/%m')})"]
    if choisis:
        lignes += [f"<b>La règle</b> : petite mise maintenant sur un ou plusieurs de ces tokens, moitié vendue à x2, "
                   f"<b>tout vendu au plus tard le {veille}</b> (la veille).",
                   f"🪙 Les {len(choisis)} plus sûrs du sujet (mcap ≥ {_usd(REGLE_MCAP_MIN)}, liq ≥ {_usd(REGLE_LIQ_MIN)}, "
                   f"au moins 3 jours, achetables sur Fomo, sécurité et gros porteurs vérifiés) :"]
        lignes += [f"   · {_ligne_evt(t)}" + (f"\n     🛡️ {html.escape(t['sec'])}" if t.get("sec") else "")
                   for t in choisis]
    else:
        lignes.append(f"🪙 Aucun token ne passe les filtres ({n} candidat(s) assez gros"
                      + (" : " + html.escape(" · ".join(refus[:3])) if refus else "")
                      + "). <b>On ne joue pas cet événement</b>, rien à faire.")
    if liees:
        lignes.append("⚠️ Tu as déjà une position liée : " + ", ".join(f"${html.escape(x)}" for x in liees)
                      + f". Prévois de la vendre au plus tard le {veille}.")
    if choisis:
        lignes.append(f"<i>GTA 6 : les tokens du sujet ont culminé 2 jours avant la sortie, puis perdu 70 à 90 %. "
                      f"Je suis ces tokens en fictif ({REGLE_MISE:.0f} € chacun) pour mesurer la règle. "
                      f"Pas un conseil : petite mise seulement.</i>")
    r = {"nom": e["nom"], "date": e["date"], "fiche": datetime.now(PARIS).date().isoformat(), "fini": not choisis,
         "refus": refus[:5],
         "tokens": [{"key": t["key"], "symbol": t["symbol"], "chain": t["chain"], "url": t["url"],
                     "mcap0": t["mcap"], "x": 1.0, "x_max": 1.0, "moitie": False, "cash": 0.0, "reste": 1.0}
                    for t in choisis]}
    return "\n".join(lignes), r


def calendrier(envoyer, positions=None, securite=None, concentration=None):
    """Événements majeurs : fiche J−14, point J−7, « vends » J−2 ; la veille et le jour J, seulement
    si tu as une position liée. Les fêtes récurrentes n'ont aucun message (16/11)."""
    maintenant = datetime.now(PARIS)
    if maintenant.hour < 9:               # messages à partir de 9 h (heure de Paris)
        return
    auj = maintenant.date()
    regles = _etat.setdefault("regle", {})
    for e in evenements():
        if e.get("type") == "recurrent":
            continue
        try:
            jour = date.fromisoformat(e["date"])
        except ValueError:
            continue
        reste = (jour - auj).days
        if not 0 <= reste <= REGLE_FICHE_J:
            continue
        cle_e = f"{_norm(e['nom'])}:{e['date']}"
        r = regles.get(cle_e)
        liees = _positions_liees(e, positions)

        def une_fois(etape):
            cle = f"{cle_e}:{etape}"
            if cle in _etat["rappels"]:
                return False
            _etat["rappels"][cle] = e["date"]
            return True

        # 1. la fiche, 14 jours avant (ou dès qu'un événement est ajouté, jusqu'à J−7)
        if r is None and reste >= REGLE_FICHE_DERNIER_J:
            fiche = _message_fiche(e, jour, reste, liees, securite, concentration)
            if fiche is None:
                print(f"[info] fiche {e['nom']} : Jupiter muet, nouvel essai au prochain passage")
                continue
            texte, regles[cle_e] = fiche
            envoyer(texte)
            continue
        joue = bool(r and r["tokens"])
        # 2. le point, 7 jours avant
        recente = (auj - date.fromisoformat(r["fiche"])).days < 4 if r else True   # fiche tardive : pas de point juste après
        if joue and REGLE_VENTE_J < reste <= REGLE_POINT_J and not recente and une_fois("point"):
            lignes = [f"📍 <b>{html.escape(e['nom'])}</b> dans {reste} jours : où en sont les tokens de la fiche"]
            lignes += _lignes_regle(r)[0]
            lignes.append(f"<i>Rappel de la règle : tout vendre au plus tard le "
                          f"{(jour - timedelta(days=REGLE_SORTIE_J)).strftime('%d/%m')}, même si ça monte encore.</i>")
            envoyer("\n".join(lignes))
        # 3. vendre : 2 jours avant (ou la veille si le message de J−2 n'est pas parti)
        if joue and REGLE_SORTIE_J <= reste <= REGLE_VENTE_J and une_fois("vente"):
            quand = "au plus tard <b>demain</b>" if reste == REGLE_VENTE_J else "<b>aujourd'hui</b>"
            lignes = [f"⏰ <b>{html.escape(e['nom'])}</b> le {jour.strftime('%d/%m')} : vends tes tokens de "
                      f"l'événement {quand}."]
            lignes += _lignes_regle(r)[0]
            if liees:
                lignes.append("⚠️ Position liée encore ouverte : " + ", ".join(f"${html.escape(x)}" for x in liees))
            lignes.append("<i>La hype retombe souvent avant le jour J (GTA 6 : sommet à J−2, puis −70 à −90 %).</i>")
            envoyer("\n".join(lignes))
            continue
        # 4. la veille et le jour J : seulement si tu as encore une position liée
        if reste <= 1 and liees and une_fois(f"positions{reste}"):
            quand = "c'est <b>aujourd'hui</b>" if reste == 0 else "c'est <b>demain</b>"
            envoyer(f"📅 <b>{html.escape(e['nom'])}</b> : {quand}. ⚠️ Tu as encore une position liée : "
                    + ", ".join(f"${html.escape(x)}" for x in liees)
                    + ". Ces tokens s'effondrent souvent le jour J : vends maintenant si ce n'est pas fait.")


def resume_hebdo():
    """Lignes pour le bilan de la semaine : grands événements à venir et résultats de la règle."""
    auj = datetime.now(PARIS).date()
    lignes = []
    a_venir = []
    for e in evenements():
        try:
            jour = date.fromisoformat(e["date"])
        except ValueError:
            continue
        if e.get("type") != "recurrent" and 0 <= (jour - auj).days <= 60:
            fiche = jour - timedelta(days=REGLE_FICHE_J)
            a_venir.append(f"{html.escape(e['nom'])} le {jour.strftime('%d/%m')}"
                           + (f" (fiche le {fiche.strftime('%d/%m')})" if fiche > auj else ""))
    lignes.append("📅 À venir (60 jours) : " + (" · ".join(a_venir) if a_venir else "aucun grand événement"))
    total, n = 0.0, 0
    for r in sorted((_etat.get("regle") or {}).values(), key=lambda r: r["date"]):
        if not r["tokens"]:
            if r["date"] >= (auj - timedelta(days=30)).isoformat():
                lignes.append(f"   · {html.escape(r['nom'])} : aucun token ne passait les filtres, pas joué")
            continue
        detail, eur = _lignes_regle(r)
        total, n = total + eur, n + len(r["tokens"])
        if r["date"] >= (auj - timedelta(days=30)).isoformat():
            lignes.append(f"   · {html.escape(r['nom'])} ({'terminé' if r.get('fini') else 'en cours'}) : "
                          f"<b>{eur:+.2f} €</b> net pour {len(r['tokens']) * REGLE_MISE:.0f} € fictifs")
            lignes += ["  " + x for x in detail]
    if n:
        lignes.append(f"   → depuis le début : <b>{total:+.2f} €</b> pour {n * REGLE_MISE:.0f} € fictifs misés")
    return lignes


# ---------------------------------------------------------------- avant / après (option 6 du plan)
MESURE_AVANT_J, MESURE_APRES_J = 30, 7     # 16/11 : relevé quotidien de J−30 à J+7 (avant : J−10 → J+3), bilan à J+7
MESURE_NB_TOKENS = 8                       # les 8 plus gros tokens du sujet (avant : 5)


def mesurer(envoyer):
    """Chaque jour, la mcap des tokens solides de chaque événement proche ; à J+3, le bilan :
    la hausse se fait-elle avant (J−7 → J−1) ou après (J−1 → J+3) ?"""
    maintenant = datetime.now(PARIS)
    if maintenant.hour < 10:
        return
    auj = maintenant.date()
    mesures = _etat.setdefault("mesures", {})
    for e in evenements():
        try:
            jour = date.fromisoformat(e["date"])
        except ValueError:
            continue
        reste = (jour - auj).days
        if not -MESURE_APRES_J <= reste <= MESURE_AVANT_J:
            continue
        cle = f"{_norm(e['nom'])}:{e['date']}"
        m = mesures.setdefault(cle, {"nom": e["nom"], "date": e["date"], "tokens": {}, "fini": False})
        if m["fini"] or m.get("dernier") == auj.isoformat():
            continue
        m["dernier"] = auj.isoformat()
        solides, _ = tokens_evenement(e)
        suivis_ = m["tokens"]
        for t in solides[:MESURE_NB_TOKENS]:   # les plus gros, ajoutés une fois puis suivis
            k = f"{t['chain']}:{t['address']}"
            suivis_.setdefault(k, {"symbol": t["symbol"], "mcap": {}, "age_j": round(t["age_h"] / 24)})
        par_cle = {f"{t['chain']}:{t['address']}": t for t in solides}
        for k, s in suivis_.items():
            t = par_cle.get(k)
            if t is None:                       # sorti des « solides » : on le cherche quand même
                d = v.get_json(f"{v.DS}/tokens/v1/{k.split(':')[0]}/{k.split(':', 1)[1]}") or []
                d = [x for x in d if x.get("marketCap") or x.get("fdv")]
                mc = max((x.get("marketCap") or x.get("fdv") or 0) for x in d) if d else 0
            else:
                mc = t["mcap"]
            s["mcap"][str(-reste)] = mc         # clé = jour relatif à l'événement (−7, 0, 3…)
        if reste == -MESURE_APRES_J:
            m["fini"] = True
            m["type"] = e.get("type", "majeur")
            if m["type"] == "recurrent":
                continue                        # mesuré pour comparer, sans message (Alex : peu de hype)
            lignes = [f"📏 <b>{html.escape(e['nom'])} : quand les tokens du sujet ont-ils monté ?</b>"]
            for s in suivis_.values():
                mc = {int(j): x for j, x in s["mcap"].items()}
                if not mc:
                    continue
                d0 = min(mc)
                def pc(j):
                    a, b = mc.get(d0), mc.get(j)
                    return f"{(b / a - 1) * 100:+.0f} %" if a and b is not None else "—"
                jp = max(mc, key=lambda j: mc[j])
                lignes.append(f"   · ${html.escape(str(s['symbol']))} (suivi depuis J{d0:+d}) : veille {pc(-1)} · "
                              f"jour J {pc(0)} · J+3 {pc(3)} · J+7 {pc(7)} · plus haut à J{jp:+d}")
            r = (_etat.get("regle") or {}).get(cle)
            if r and r["tokens"]:
                detail, eur = _lignes_regle(r)
                lignes.append(f"🧪 <b>La règle</b> (fictif, {REGLE_MISE:.0f} € par token, achat à la fiche, tout vendu "
                              f"la veille) : <b>{eur:+.2f} €</b> net de frais")
                lignes += detail
            elif r:
                lignes.append("🧪 La règle : aucun token ne passait les filtres, on n'a rien joué.")
            lignes.append("<i>Variation de la mcap depuis le premier relevé (jusqu'à J−30), une fois par jour, "
                          "sur les plus gros tokens du sujet. Sert à savoir s'il vaut mieux acheter tôt et revendre "
                          "avant le jour J.</i>")
            envoyer("\n".join(lignes))


# ---------------------------------------------------------------- appelé par la boucle principale
def tick(envoyer, positions=None, securite=None, concentration=None):
    """securite et concentration : les vérifications du bot (alertes.securite, attente.solana_tracker),
    passées en paramètre pour éviter les imports croisés."""
    for nom, f in (("calendrier", lambda: calendrier(envoyer, positions, securite, concentration)),
                   ("radar", lambda: radar(envoyer)), ("suivis", lambda: suivis(envoyer)),
                   ("règle", suivre_regle), ("mesures", lambda: mesurer(envoyer))):
        try:
            f()
        except Exception as e:            # une source en panne ne doit rien bloquer
            print(f"[warn] actu / {nom} : {e!r}")
    sauver()


# ---------------------------------------------------------------- commandes Telegram
def cmd_actu(envoyer):
    now = time.time()
    recents = [s for s in _etat["sujets"] if now - s["ts"] < 86400]
    if not recents:
        envoyer("📰 Aucun sujet chaud repéré ces dernières 24 h.")
        return
    lignes = ["📰 <b>Sujets chauds, dernières 24 h</b>"]
    for s in sorted(recents, key=lambda s: -s["ts"]):
        h = datetime.fromtimestamp(s["ts"], PARIS).strftime("%H:%M")
        icone = {"musk": "🚀 ", "evenement": "📅 "}.get(s.get("cat"), "")
        lignes.append(f"· {h} {icone}{html.escape(s['sujet'])} ({s['trafic']}+ recherches, {s['tokens']} token(s))")
    envoyer("\n".join(lignes))


def cmd_evenements(envoyer):
    auj = datetime.now(PARIS).date().isoformat()
    a_venir = [e for e in evenements() if e["date"] >= auj][:15]
    if not a_venir:
        envoyer("📅 Aucun événement à venir. Ajoute-en : <code>/evenement 2026-11-19 GTA 6 gta6,gta</code>")
        return
    lignes = ["📅 <b>Événements à venir</b>"]
    for e in a_venir:
        jour = date.fromisoformat(e["date"])
        fiche = jour - timedelta(days=REGLE_FICHE_J)
        lignes.append(f"· {jour.strftime('%d/%m/%Y')} {html.escape(e['nom'])}"
                      + (" <i>(chaque année, sans message)</i>" if e.get("type") == "recurrent" else
                         f" <i>(fiche le {fiche.strftime('%d/%m')})</i>" if fiche.isoformat() > auj else ""))
    lignes.append("Ajouter : <code>/evenement AAAA-MM-JJ Nom mots,clés</code> · retirer : <code>/oublie Nom</code>")
    envoyer("\n".join(lignes))


def cmd_evenement(args, envoyer):
    if len(args) < 2 or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", args[0]):
        envoyer("Exemple : <code>/evenement 2026-11-19 GTA 6 gta6,gta</code> "
                "(date, nom, puis les mots-clés séparés par des virgules si tu veux)")
        return
    try:
        date.fromisoformat(args[0])
    except ValueError:
        envoyer("😕 Date invalide. Format : AAAA-MM-JJ, par exemple 2026-11-19.")
        return
    reste = args[1:]
    mots = []
    if len(reste) > 1 and "," in reste[-1]:
        mots = [m.strip() for m in reste.pop().split(",") if m.strip()]
    nom = " ".join(reste)
    _etat["ajouts"].append({"date": args[0], "nom": nom, "mots": mots, "type": "majeur"})
    _etat["retires"] = [n for n in _etat["retires"] if _norm(n) != _norm(nom)]
    sauver()
    envoyer(f"✅ Ajouté : <b>{html.escape(nom)}</b> le {date.fromisoformat(args[0]).strftime('%d/%m/%Y')}. "
            "Rappels 14 et 7 jours avant, la veille et le jour J ; le jour J et le lendemain, "
            "ses mots-clés passent en priorité dans le radar actu.")


def cmd_oublie(args, envoyer):
    nom = " ".join(args)
    if not nom:
        envoyer("Exemple : <code>/oublie Halloween</code>")
        return
    _etat["ajouts"] = [e for e in _etat["ajouts"] if _norm(e["nom"]) != _norm(nom)]
    _etat["retires"].append(nom)
    sauver()
    envoyer(f"🗑️ Plus de rappel pour <b>{html.escape(nom)}</b>.")
