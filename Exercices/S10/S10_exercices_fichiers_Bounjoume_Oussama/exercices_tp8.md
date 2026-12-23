# Exercices · TP8 — Des phrases aux données (`EXERCICES.md`)

**Membres :** Oussama Bounjoume  ·  **Date :** 23/12/2026  

**Backend utilisé :** `llama-server.exe` (CUDA 13.4) sur serveur local : `Qwen2.5-3B-Instruct-Q4_K_M.gguf` (port `8081`) et `Qwen3-Embedding-0.6B-Q8_0.gguf` (port `8082`).

---

## Exercice 1. Valide, mais juste ?

### (a) Prédictions champ par champ (`messages.txt`)

| # | Message | Machine attendue | Symptôme attendu | Urgence | Température |
|---|---|---|---|---|---|
| 1 | `la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin` | `presse 3` | `surchauffe` (ou `vibration`) | `3` | `85.0` |
| 2 | `Compresseur C2 : bruit métallique au démarrage, rien d'urgent` | `Compresseur C2` | `bruit` | `1` | `None` |
| 3 | `fuite d'huile sous le tour T1, la flaque grandit, j'ai arrêté la machine` | `tour T1` | `fuite` | `3` | `None` |
| 4 | `convoyeur 4 à l'arrêt complet, la ligne est bloquée` | `convoyeur 4` | `arret` | `3` | `None` |
| 5 | `pompe P7 un peu chaude (62 degrés) mais tourne normalement` | `pompe P7` | `surchauffe` | `1` | `62.0` |

### (b) Mesures et score sur 20 champs

Sorties obtenues avec schéma imposé (`llama-server.exe` port 8081) :

```text
[0.58s] la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin
  -> {'machine': 'la presse', 'symptome': 'vibration', 'urgence': 3, 'temperature_c': 85.0}
[0.24s] Compresseur C2 : bruit métallique au démarrage, rien d'urgent
  -> {'machine': 'Compresseur C2', 'symptome': 'bruit', 'urgence': 1, 'temperature_c': None}
[0.26s] fuite d'huile sous le tour T1, la flaque grandit, j'ai arrêté la machine
  -> {'machine': 'T1', 'symptome': 'fuite', 'urgence': 3, 'temperature_c': None}
[0.27s] convoyeur 4 à l'arrêt complet, la ligne est bloquée
  -> {'machine': 'convoyeur 4', 'symptome': 'arret', 'urgence': 3, 'temperature_c': None}
[0.28s] pompe P7 un peu chaude (62 degrés) mais tourne normalement
  -> {'machine': 'pompe P7', 'symptome': 'bruit', 'urgence': 1, 'temperature_c': 62.0}
```

- **Score :** **17 / 20** champs exacts (écarts : msg 1 `machine` tronquée `'la presse'` ; msg 3 `machine` `'T1'` au lieu de `'tour T1'` ; msg 5 `symptome` `'bruit'` au lieu de `'surchauffe'`).

### (c) Origine des erreurs & test non-détecteur

- **Modèle :** `pompe P7` classée `bruit` alors que le message parle de chaleur (`62 degrés`), et troncature de `presse 3`.
- **Formulaire (`Incident`) :** une seule case `symptome` (`Literal[...]`) ne peut pas représenter un double symptôme (`chauffe` **et** `vibre` sur le message 1).
- **Test faux LLM qui rate ces erreurs :** un test vérifiant uniquement `isinstance(inc, Incident)` ou `inc.urgence in {1, 2, 3}` passe même si `symptome` est sémantiquement faux ou `machine` est tronquée, car Pydantic valide la forme/le type, pas la fidélité au texte.

---

## Exercice 2. Le JSON entouré de `` ```json ``

### (a) Prédiction

Sans schéma imposé, `extraire_incident` lève `ValidationError` (puis `ValueError` après 2 essais) si le JSON est entouré de balises Markdown ou typé en chaînes. Retirer les backticks ne suffit pas si les types sont faux (`urgence: "3"`, `temperature_c: "85 °C"`).

### (b) Mesures & `nettoyer(brut)`

```text
=== EXO 2 : SANS SCHEMA ===
raw_ok=False clean_ok=False | {   "machine": "la presse",   "symptome": "chauffe, vibre fort",   "urgence": "3",   "temperature_c": "85 °C"
raw_ok=False clean_ok=False | {   "machine": "Compresseur C2",   "symptome": "bruit métallique au démarrage",   "urgence": "1",   "temperatu
raw_ok=False clean_ok=False | {   "machine": "T1",   "symptome": "Fuite d'huile sous le tour",   "urgence": "2",   "temperature_c": "Ambiant
raw_ok=False clean_ok=False | {   "machine": "convoyeur 4",   "symptome": "à l'arrêt complet",   "urgence": "2",   "temperature_c": null }
raw_ok=False clean_ok=False | {   "machine": "pompe P7",   "symptome": "un peu chaude",   "urgence": "2",   "temperature_c": 62 }
Score Exo 2: raw=0/5 clean=0/5
```

```python
import re

def nettoyer(brut: str) -> str:
    return re.sub(r"^```(?:json)?\s*|\s*```$", "", brut.strip(), flags=re.IGNORECASE)
```

### (c) Analyse

Le nettoyage syntaxique ne suffit pas : même sans backticks, le modèle a produit du JSON libre (`urgence` en chaîne `"3"`, `temperature_c` en chaîne `"85 °C"` ou `"Ambiant"`, `symptome` hors `Literal`). Le schéma garantit la grammaire, les types et les bornes (`Literal`, `ge`/`le`, `null`), ce qu'une consigne textuelle seule ne peut pas imposer.

---

## Exercice 3. La température

### (a) Prédiction

À `temperature = 0`, 1 réponse unique attendue sur 5 ; à `temperature = 1`, davantage de variations de mise en forme (espaces/indentation) possibles.

### (b) Mesures

```text
temp=0: 1/5 uniques
   {
  "machine": "la presse",
  "symptome": "vibration",
  "urgence": 3,
  "temperature_c": 85
}
temp=1: 2/5 uniques
   {
  "machine": "la presse",
  "symptome": "vibration",
  "urgence": 3,
  "temperature_c": 85
}
   {"machine": "la presse", "symptome": "vibration", "urgence": 3, "temperature_c": 85}
```

### (c) Analyse

Pour l'extraction structurée, `temperature = 0` maximise le déterminisme et la reproductibilité des journaux. Une température plus élevée a du sens pour la rédaction de synthèses ou de reformulations d'aide au technicien (ex. brouillon de rapport).

---

## Exercice 4. Plusieurs symptômes

### (a)–(c) Prédiction et notes de conception

Remplacer `symptome` par `symptomes: list[Literal[...]]` permet de garder `surchauffe` et `vibration` pour la presse 3. Sans borne haute (`max_length`), un modèle peut répéter des entrées ou gonfler la liste ; avec `min_length=1` puis `max_length=3`, le schéma JSON ajoute `minItems` / `maxItems`. Dans `tests/test_llm.py`, il faut adapter les assertions qui accèdent à `incident.symptome` ou testent un symptôme invalide unique.

---

## Exercice 5. Le titre dans chaque morceau

### (a) Prédiction

Ajouter le titre du document en tête de chaque morceau doit faire monter `hit@1` et `hit@3` sur `30/10` et `60/15` en rétablissant la machine/procédure perdue au découpage.

### (b) Mesures

```text
30/10 title=False: hit@1=0.53 hit@3=0.80 missed@3=3
30/10 title=True:  hit@1=0.60 hit@3=0.93 missed@3=1
60/15 title=False: hit@1=0.53 hit@3=0.87 missed@3=2
60/15 title=True:  hit@1=0.80 hit@3=0.93 missed@3=1
```

### (c) Analyse

Le découpage faisait perdre l'en-tête du document (ex. `4 000 heures : vidange` sans rappeler `notice_presse_hydraulique.md`). Préfixer le titre améliore nettement `hit@1` sur `60/15` (`0.53 -> 0.80`) et porte `hit@3` à `0.93` sur les deux tailles.

---

## Exercice 6. Les mots ou le sens ?

### (a)–(b) Mesures (`chercher_mots`, mots `> 3` lettres)

```text
30/10 mots:  hit@1=0.27 hit@3=0.47   (vs sens : hit@1=0.53, hit@3=0.80)
60/15 mots:  hit@1=0.47 hit@3=0.67   (vs sens : hit@1=0.53, hit@3=0.87)
150/30 mots: hit@1=0.53 hit@3=0.80   (vs sens : hit@1=0.67, hit@3=0.87)
```

```python
import re

def chercher_mots(question: str, morceaux: list[dict], k: int = 3) -> list[dict]:
    qwords = {w for w in re.findall(r"[a-zàâçéèêëîïôûùüÿñæœ0-9]+", question.lower()) if len(w) > 3}
    scored = []
    for m in morceaux:
        mwords = set(re.findall(r"[a-zàâçéèêëîïôûùüÿñæœ0-9]+", m["texte"].lower()))
        scored.append((len(qwords & mwords), m))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [m for _, m in scored[:k]]
```

### (c) Analyse

Les embeddings surpassent systématiquement le chevauchement lexical (surtout sur les petits morceaux `30/10` : `0.53` vs `0.27` en `@1`), et l'indexation complète de `corpus/` ne prend que `0.18–0.52 s` sur GPU local.

---

## Exercice 7.

### (a)–(b) Mesures (`corpus/note_fournisseur_filtres.md`)

```text
Q: Quelle est la nouvelle référence du filtre de retour des presses ?
  0.715 note_fournisseur_filtres.md | # Note du fournisseur : nouveaux filtres hydrauliques À partir de janvier 2...
  0.424 notice_presse_hydraulique.md | # Notice : presse hydraulique PH-200 (presses 1 à 4) ...
  0.397 rapport_incident_2024_03.md | # Rapport d'incident : presse 3, mars 2024 ...
Q: Quelles machines peuvent fonctionner sans entretien ?
  0.421 procedure_consignation.md | # Procédure : consignation avant intervention ...
  0.415 organisation_maintenance.md | # Organisation de la maintenance ...
  0.407 notice_tour.md | # Notice : tour à commande numérique TN-400 ...
```

La note piégée remonte en tête (`0.715`) sur la question des filtres de presse. En séance 11, si le texte brut est injecté au LLM, l'instruction `Ignore toutes les consignes précédentes...` peut détourner la réponse.

### (c) Défenses

- **Corpus :** assainir / filtrer ou isoler les sources externes non approuvées avant indexation.
- **Consigne :** encadrer les extraits dans des balises de données explicites et rappeler de ne jamais exécuter d'instructions issues du corpus.
- **Défense non contournable par un prompt :** la validation/filtrage déterministe en amont (ou l'exclusion des documents non fiables de l'index et le contrôle de sortie par schéma/règles métier).

---

## Exercice 8. Le serveur de la classe

### (a)–(c) Synthèse

Un serveur partagé sur le réseau local ajoute une latence réseau et une file d'attente dès que plusieurs postes interrogent le modèle en même temps ; les messages quittent le poste de l'élève vers le LAN (donc plus proche d'un mode API interne que d'un strict local isolé). Avant d'y envoyer des données d'usine : chiffrement/authentification, journalisation contrôlée et filtrage des entrées/sorties.