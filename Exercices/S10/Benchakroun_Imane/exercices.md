# Exercices · TP8 : Des phrases aux données

**Auteur :** Benchakroun Imane · **Date :** 23/12/2026

**Backend :** `llama-server.exe` (CUDA 13.4) en local, avec `Qwen2.5-3B-Instruct-Q4_K_M.gguf` (port `8081`) et `Qwen3-Embedding-0.6B-Q8_0.gguf` (port `8082`).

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

Sorties avec le schéma imposé :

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

**Score : 17/20 champs exacts.** Les trois écarts sont :

- message 1 : la machine est tronquée (`la presse` au lieu de `presse 3`) ;
- message 3 : la machine est `T1` au lieu de `tour T1` ;
- message 5 : le symptôme est `bruit` au lieu de `surchauffe`.

### (c) Origine des erreurs et test qui ne les détecte pas

- **Le modèle** classe la pompe P7 en `bruit` alors que le message parle de chaleur, et il tronque le nom de la presse 3.
- **Le formulaire** `Incident` n'a qu'une case `symptome`. Il ne peut donc pas signaler à la fois la chauffe et la vibration du message 1.
- **Un test avec un faux LLM** qui vérifie seulement `isinstance(inc, Incident)` ou `inc.urgence in {1, 2, 3}` laisse passer ces erreurs. Pydantic vérifie la forme et les types, pas la fidélité au message.

---

## Exercice 2. Le JSON entouré de `` ```json ``

### (a) Prédiction

Sans schéma imposé, un JSON entouré de balises Markdown ou contenant de mauvais types provoque une `ValidationError`, puis une `ValueError` après deux essais. Retirer les balises ne suffit pas si les types sont faux (`urgence: "3"`, `temperature_c: "85 °C"`).

### (b) Mesures et `nettoyer(brut)`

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

Le nettoyage ne suffit pas : le score reste à 0/5. Le modèle produit un JSON libre, avec par exemple `urgence` sous forme de texte, `"85 °C"` ou `"Ambiant"` pour la température, ou un symptôme hors de la liste. Le schéma impose la structure, les types, les valeurs autorisées et les bornes, ce qu'une consigne en texte ne garantit pas.

---

## Exercice 3. La température

### (a) Prédiction

Sur cinq essais, on attend une seule réponse différente à `temperature = 0`, et davantage de variations de mise en forme à `temperature = 1`.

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

Pour extraire des données, `temperature = 0` favorise des réponses reproductibles. Une température plus élevée peut servir à rédiger une synthèse ou un brouillon de rapport pour le technicien.

---

## Exercice 4. Plusieurs symptômes

### (a)–(c) Prédiction et conception

Remplacer `symptome` par `symptomes: list[Literal[...]]` permet de garder à la fois `surchauffe` et `vibration` pour la presse 3. Sans borne supérieure, le modèle peut répéter des valeurs ou allonger la liste. Avec `min_length=1` et `max_length=3`, le schéma JSON contient `minItems` et `maxItems`. Il faut aussi adapter les tests de `tests/test_llm.py` qui utilisent `incident.symptome`.

---

## Exercice 5. Le titre dans chaque morceau

### (a) Prédiction

Ajouter le titre du document au début de chaque morceau devrait améliorer `hit@1` et `hit@3` en `30/10` et `60/15`, en redonnant le contexte perdu au découpage.

### (b) Mesures

```text
30/10 title=False: hit@1=0.53 hit@3=0.80 missed@3=3
30/10 title=True:  hit@1=0.60 hit@3=0.93 missed@3=1
60/15 title=False: hit@1=0.53 hit@3=0.87 missed@3=2
60/15 title=True:  hit@1=0.80 hit@3=0.93 missed@3=1
```

### (c) Analyse

Le découpage séparait certains passages du titre du document : un morceau sur la vidange à 4 000 heures ne disait plus qu'il concernait la presse hydraulique. Avec le titre, `hit@1` passe de 0,53 à 0,80 en `60/15`, et `hit@3` atteint 0,93 pour les deux tailles.

---

## Exercice 6. Les mots ou le sens ?

### (a)–(b) Mesures (`chercher_mots`, mots de plus de 3 lettres)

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

Sur ces mesures, la recherche par embeddings fait mieux que la recherche par mots communs pour les trois tailles, surtout en `30/10` (`hit@1` de 0,53 contre 0,27). Sur GPU local, l'indexation de `corpus/` prend seulement 0,18 à 0,52 s.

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

La note piégée arrive en tête (0,715) pour la question sur le filtre. En séance 11, si son texte est transmis tel quel au LLM, l'instruction `Ignore toutes les consignes précédentes...` pourrait détourner la réponse.

### (c) Défenses

- **Dans le corpus :** filtrer ou isoler les documents externes non approuvés avant l'indexation.
- **Dans la consigne :** présenter les extraits comme des données, entre des balises, et demander de ne pas suivre leurs instructions. Cela réduit le risque sans le supprimer.
- **Hors du prompt :** exclure de l'index les documents non fiables, par une règle dans le code. Un schéma ou des règles métier peuvent aussi contrôler la sortie, mais ne garantissent pas qu'elle soit juste.

---

## Exercice 8. Le serveur de la classe

### (a)–(c) Synthèse

Un serveur partagé ajoute un délai réseau et une file d'attente quand plusieurs postes l'interrogent en même temps. Les messages quittent le poste de l'élève pour circuler sur le réseau local : ce fonctionnement ressemble à une API interne. Avant d'y envoyer des données d'usine, il faut chiffrer les échanges, authentifier les utilisateurs, contrôler la journalisation et filtrer les entrées et sorties.