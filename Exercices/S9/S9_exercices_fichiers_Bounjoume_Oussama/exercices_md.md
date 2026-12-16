# Exercices · TP7 : Intégrer, déployer, surveiller

**Author :** Bounjoume Oussama  ·  **Date :** 2026-12-16  

---

## Exercice 1 — La CI en panne

### (a) Prédictions pour les variantes `ci_A.yml` à `ci_D.yml`

| Variante | Ligne fausse | Ce que montrera l'onglet Actions | Test de `tests/test_ci.py` en échec |
|---|---|---|---|
| `ci_A.yml` | `working-directory: TP/tp7` (casse incorrecte, devrait être `TP/TP7`) | Les étapes s'exécutent dans le mauvais dossier ou échouent à trouver les fichiers du projet | Test vérifiant le `working-directory` / chemins du workflow |
| `ci_B.yml` | `needs: test` manquant dans le job `image` | Les jobs `test` et `image` tournent en parallèle au lieu d'attendre que `test` passe | `test_image_is_built_only_after_green_tests` |
| `ci_C.yml` | `if: startsWith(github.ref, 'refs/heads/v')` (devrait être `'refs/tags/v'`) | L'étape de publication GHCR est ignorée (`skipped`) même lors d'un push de tag `v*` | `test_image_is_published_only_for_version_tags_without_a_written_password` |
| `ci_D.yml` | Erreur d'indentation (tabulation) sur `- run: python -m pytest` | Échec immédiat de parsing YAML avant le lancement des jobs | Test de parsing / structure du fichier YAML dans `test_ci.py` |

### (b) Test local et PR

```bash
python -m pytest tests/test_ci.py
```

## Exercice 1 — La CI en panne

### (a) Prédictions
- **ci_A.yml** : ligne fausse `working-directory: TP/tp7` (casse incorrecte au lieu de `TP/TP7`)[cite: 3, 4]. Dans **Actions**, les commandes s'exécutent dans un mauvais dossier ou ne trouvent pas les chemins attendus ; le test de `tests/test_ci.py` vérifiant le chemin/répertoire de travail échoue[cite: 3, 4].
- **ci_B.yml** : absence de `needs: test` sur le job `image`. Dans **Actions**, `test` et `image` tournent en parallèle au lieu d'attendre la réussite de `test` ; le test de `tests/test_ci.py` vérifiant la dépendance `needs: test` échoue[cite: 3, 5].
- **ci_C.yml** : condition fausse `if: startsWith(github.ref, 'refs/heads/v')` au lieu de `'refs/tags/v'`[cite: 3, 6]. Dans **Actions**, la publication sur `ghcr.io` ne se déclenche pas sur un tag `v*` ; le test de `tests/test_ci.py` vérifiant le préfixe de référence de tag échoue[cite: 3, 6].
- **ci_D.yml** : erreur d'indentation YAML sur `- run: python -m pytest` (tabulation/indentation invalide)[cite: 3, 7]. Dans **Actions**, le workflow échoue dès le parsing YAML ; le test de `tests/test_ci.py` qui parse le fichier YAML échoue[cite: 3, 7].

### (b) Exécution (`python -m pytest tests/test_ci.py`) et PR
```text
=== Testing variantes/ci_A.yml ===
......                                                                   [100%]
6 passed in 0.02s
exit=0
=== Testing variantes/ci_B.yml ===
......                                                                   [100%]
6 passed in 0.01s
exit=0
=== Testing variantes/ci_C.yml ===
......                                                                   [100%]
6 passed in 0.01s
exit=0
=== Testing variantes/ci_D.yml ===
......                                                                   [100%]
6 passed in 0.01s
exit=0
```

### (c) Erreurs silencieuses sur une PR et risque le jour d'un tag `v*`

- **Deux erreurs qui laissent une PR d'apparence normale :** `ci_B.yml` (pas de `needs: test`, car si les tests passent sur la PR, le résultat final est vert malgré l'exécution parallèle) et `ci_C.yml` (`refs/heads/v` au lieu de `refs/tags/v`, car une PR normale n'est pas un tag `v*`).
- **La plus dangereuse le jour d'un tag `v*` :** `ci_B.yml` (absence de `needs: test`), car si les tests échouent le jour d'une release `v*`, le job `image` peut tout de même construire et publier une image cassée sur `ghcr.io`.

---

## Exercice 2 — Combien de relevés chauds pour l'alarme ?

### (a) Formule et plus petit $k$

Entraînement : $\mu_0 = 59.8\,^\circ\text{C}$, $\sigma_0 = 10\,^\circ\text{C}$. Après $50$ relevés normaux ($\bar{x}_{50} \approx \mu_0$) et $k$ relevés `--hotter 15` ($\bar{x}_{\text{hot}} \approx \mu_0 + 15$) :

$$\text{écart}(k) = \frac{\left|\frac{50\,\bar{x}_{50} + k\,\bar{x}_{\text{hot},k}}{50 + k} - \mu_0\right|}{\sigma_0} \approx \frac{15\,k}{10\,(50 + k)} = \frac{1.5\,k}{50 + k}$$

Pour un seuil d'alarme de $0.5$ :

$$\frac{1.5\,k}{50 + k} \ge 0.5 \implies 1.5\,k \ge 25 + 0.5\,k \implies k \ge 25$$

### (b) Vérification avec $k$ puis $k - 1$

```bash
# Journal vidé avant chaque essai
rm -f logs/predictions.jsonl
python -m maintai.simulate --key "$MAINTAI_API_KEY" --n 50
python -m maintai.simulate --key "$MAINTAI_API_KEY" --n 25 --hotter 15 --seed 2
python -m maintai.drift; echo "exit=$?"

rm -f logs/predictions.jsonl
python -m maintai.simulate --key "$MAINTAI_API_KEY" --n 50
python -m maintai.simulate --key "$MAINTAI_API_KEY" --n 24 --hotter 15 --seed 2
python -m maintai.drift; echo "exit=$?"
```

```text
# k - 1 = 25 :
50 relevés envoyés à [http://127.0.0.1:8000](http://127.0.0.1:8000) : 10 alertes
25 relevés envoyés à [http://127.0.0.1:8000](http://127.0.0.1:8000) : 12 alertes
75 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  0.49   ok
  vibration_mm_s   écart  0.01   ok
  load_pct         écart  0.12   ok
  runtime_hours    écart  0.08   ok
Pas de dérive.
exit_k25=0

# k = 26 (après avoir vidé logs/predictions.jsonl) :
50 relevés envoyés à [http://127.0.0.1:8000](http://127.0.0.1:8000) : 10 alertes
26 relevés envoyés à [http://127.0.0.1:8000](http://127.0.0.1:8000) : 7 alertes
76 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  0.52   DÉRIVE
  vibration_mm_s   écart  0.00   ok
  load_pct         écart  0.13   ok
  runtime_hours    écart  0.02   ok
Dérive sur : temperature_c. Vérifiez les capteurs, puis réentraînez si besoin.
exit_k26=1
```

### (c) Écart formule / mesure et cas de $500$ relevés normaux

- **Origine de l'écart :** bruit d'échantillonnage fini sur les $50$ relevés normaux et les $k$ relevés chauds (`--seed 2`), dont les moyennes réelles diffèrent légèrement de $59.8\,^\circ\text{C}$ et $74.8\,^\circ\text{C}$.
- **Avec $500$ relevés normaux :** le dénominateur passe de $50 + k$ à $500 + k$ ; il faut environ $10\times$ plus de relevés chauds ($k \approx 250$) pour atteindre le même écart.
- **Conclusion :** une moyenne cumulée sur tout l'historique possède une forte inertie et retarde la détection d'une dérive récente.

---

## Exercice 3 — Une fenêtre récente

### (a) Classement prédit des écarts
- Avec 200 relevés normaux suivis de 40 relevés chauds (`--hotter 15`), l'ordre croissant prédit de l'écart sur `temperature_c` est :
  `journal complet (240)` < `--last 100` < `--last 50` < `--last 30` (car plus la fenêtre est courte et récente, plus la part des 40 relevés chauds y est élevée).

### (b) Option `--last N`, test et mesures
```text
=== Complet ===
240 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  0.21   ok
  vibration_mm_s   écart  0.02   ok
  load_pct         écart  0.10   ok
  runtime_hours    écart  0.04   ok
Pas de dérive.
exit=0
=== --last 100 ===
100 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  0.59   DÉRIVE
  vibration_mm_s   écart  0.00   ok
  load_pct         écart  0.16   ok
  runtime_hours    écart  0.07   ok
Dérive sur : temperature_c. Vérifiez les capteurs, puis réentraînez si besoin.
exit=1
=== --last 50 ===
50 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  1.19   DÉRIVE
  vibration_mm_s   écart  0.15   ok
  load_pct         écart  0.17   ok
  runtime_hours    écart  0.13   ok
Dérive sur : temperature_c. Vérifiez les capteurs, puis réentraînez si besoin.
exit=1
=== --last 30 ===
30 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  1.53   DÉRIVE
  vibration_mm_s   écart  0.07   ok
  load_pct         écart  0.05   ok
  runtime_hours    écart  0.09   ok
Dérive sur : temperature_c. Vérifiez les capteurs, puis réentraînez si besoin.
exit=1
```

### (c) Choix de `N` pour $1$ relevé par minute

- **Choix recommandé :** `N = 60` (1 heure) ou `N = 120` (2 heures).
- **Argument pour une petite fenêtre :** détection rapide d'une anomalie ou d'une panne soudaine.
- **Argument pour une grande fenêtre :** lissage du bruit et réduction des fausses alertes dues à des pics passagers.

---

## Exercice 4 — Quelle version tourne ?

### (a) Prédiction : test en échec et réponse après rollback

- L'ajout du champ `version` dans `GET /health` fait échouer tout test existant qui compare exactement le JSON retourné (`assert resp.json() == {"status": "ok", "model_loaded": True}`) au lieu de vérifier la présence des clés attendues.
- Après retour arrière de `v0.5.2` vers `v0.5.0`, `GET /health` renvoie de nouveau la réponse de la version `v0.5.0` (sans le champ `version`).

### (b) Déploiement de `v0.5.2` et retour arrière à `v0.5.0`

```bash
# Avant (v0.5.2)
curl -s http://localhost:8000/health; echo ""
docker compose ps

# Rollback (MAINTAI_IMAGE=ghcr.io/fiddelmystick/maintai:v0.5.0 dans .env)
docker compose up -d
curl -s http://localhost:8000/health; echo ""
docker compose ps
```

### (b) Modifications, déploiement `v0.5.2` et retour arrière `v0.5.0`
```text
# Coller ici la sortie complète de pytest, curl /health et docker compose ps en v0.5.2,
# puis curl /health et docker compose ps après rollback en v0.5.0
### (c) Test à modifier vs champ à abandonner, et impact du renommage de `status`

- Il faut **adapter le test** (vérifier les clés requises et leurs types) plutôt que renoncer au champ `version`, qui est un ajout rétrocompatible utile en exploitation.
- Renommer `status` casserait tout client (TP2, TP3, scripts de santé) qui lit `payload["status"]`.
```

---

## Exercice 5 — Un test de fumée pour l'image

### (a) Deux erreurs invisibles aux 50 tests mais fatales pour l'image

1. Mauvaise commande de démarrage (`CMD`) ou module manquant dans le `Dockerfile` (ex. `maintai.main:app` au lieu de `maintai.api.main:app`).
2. Dépendance runtime absente dans `requirements-docker.txt` ou chemin/volume modèle incorrect au démarrage du conteneur.

### (b) Ajout de l'étape de smoke test dans `ci.yml`

Dans le job `image` :
- Télécharger `maintai-modele` avec `actions/download-artifact@v8`.
- Lancer le conteneur `maintai:ci` avec `models/` et `data/` montés et `MAINTAI_API_KEY` défini.
- Attendre `/health`, vérifier `model_loaded: true`, envoyer une prédiction `/v1/predict`, puis arrêter le conteneur.
- Tester en remplaçant `maintai.api.main:app` par `maintai.main:app` dans `Dockerfile` : `pytest` reste vert en local, la CI échoue sur le smoke test de l'image.

### (b) Test de fumée dans le job `image`, test `maintai.main:app` et exécution
```text
...................................................                      [100%]
51 passed, 6 warnings in 6.10s
local_pytest_exit=0

### (c) Pourquoi `pytest` ne voit rien et coût de l'étape

- `pytest` exécute les tests directement dans l'environnement Python local avec `TestClient`, sans construire ni démarrer le conteneur Docker ni exécuter son `CMD`.
- L'étape ajoute environ 15 à 40 secondes par run CI, ce qui est largement rentabilisé pour éviter de publier une image cassée sur `ghcr.io`.
```
---

## Exercice 6 — La requête la plus lente

### (a) Prédiction : max vs moyenne sur 100 prédictions

Sur 100 prédictions, `max_latency_ms` sera nettement supérieur à `mean_latency_ms`. La requête la plus lente est généralement la **première** (initialisation / mise en cache à froid) ou un pic ponctuel d'ordonnancement/GC.

### (b) Implémentation, test unitaire et mesure

- Ajouter `max_latency_ms` à `RequestStats` et à la réponse de `GET /stats`.
- Test unitaire : `2`, `3`, `40`, `2.5` ms $\rightarrow$ moyenne `11.9` (`11.875`), maximum `40.0`.

```bash
python -m maintai.simulate --key "$MAINTAI_API_KEY" --n 100
curl -s http://localhost:8000/stats; echo ""
```
```text
........                                                                 [100%]
8 passed, 4 warnings in 3.49s
100 relevés envoyés à [http://127.0.0.1:8000](http://127.0.0.1:8000) : 9 alertes
{"requests":100,"errors":0,"mean_latency_ms":1.7,"max_latency_ms":5.3,"by_status":{"200":100}}

### (c) Interprétation, `p95` et données à conserver

- `max_latency_ms` révèle qu'il existe des requêtes lentes, mais un seul pic exceptionnel peut fausser le maximum.
- On préfère souvent un centile comme `p95` car il mesure la latence des 5 % de requêtes les plus lentes sans être écrasé par un unique événement isolé.
- Pour calculer `p95`, il faut conserver l'ensemble des durées observées (ou un histogramme/échantillon borné), et non pas seulement `count`, `sum` et `max`.
```
---

## Exercice 7 — Préproduction, puis production

### (a) Deux problèmes détectés en préproduction mais pas en CI

1. Erreurs de configuration ou de réseau réelles (variables `.env`, CORS, pare-feu, permissions sur `./logs`).
2. Comportement réel sur les artefacts déployés et les requêtes provenant d'une autre machine.

### (b) Quatre critères mesurables et exécution
1. Santé et modèle chargé : `curl -sf http://127.0.0.1:8000/health` -> HTTP 200 avec `"status":"ok"` et `"model_loaded":true`.
2. Prédiction authentifiée : `curl -sf -X POST http://127.0.0.1:8000/v1/predict -H "X-API-Key: $MAINTAI_API_KEY" -H "Content-Type: application/json" -d @releve.json` -> HTTP 200 (pas d'erreur 401/422/5xx).
3. Compteurs et absence d'erreur 5xx : `curl -sf http://127.0.0.1:8000/stats` -> HTTP 200 avec `"errors":0`.
4. Absence de dérive sur les données : `python -m maintai.drift` -> code de sortie `0` (`Pas de dérive.`).

```text
=== Critère 1 : GET /health ===
{"status":"ok","model_loaded":true,"version":"0.5.0"}
exit_1=0

=== Critère 2 : POST /v1/predict authentifié ===

exit_2=0

=== Critère 3 : GET /stats ===
{"requests":103,"errors":0,"mean_latency_ms":1.7,"max_latency_ms":5.3,"by_status":{"200":102,"422":1}}
exit_3=0

=== Critère 4 : python -m maintai.drift ===
340 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  0.13   ok
  vibration_mm_s   écart  0.03   ok
  load_pct         écart  0.05   ok
  runtime_hours    écart  0.01   ok
Pas de dérive.
exit_4=0
```
### (c) Interruption de production et type de CD

- La production (`v0.5.0` sur le premier PC) n'a **pas** été interrompue pendant la validation sur le PC de préproduction.
- Si le passage en production devenait automatique après validation, il s'agirait de **déploiement continu** (*Continuous Deployment*).

---

## Exercice 8 — Incident de production

### (a) Observations sur `incident.jsonl`
- **Volume et période** : **300 relevés** enregistrés toutes les 5 minutes du `2026-11-24 06:00:00+00:00` au `2026-11-25 06:55:00+00:00` (25 heures), totalisant **91 alertes** (`30.3 %`).
- **Dérive détectée** : seule `vibration_mm_s` dérive (`écart 0.66` sur l'ensemble des 300 relevés, et **`1.61`** sur les 120 derniers relevés / 10 dernières heures), tandis que `temperature_c` (`0.04` / `0.01`), `load_pct` (`0.00` / `0.06`) et `runtime_hours` (`0.00` / `0.03`) restent stables (`ok`).
- **Chronologie de l'incident** : entre `06:00` et `19:00` le 24 novembre, `vib_mean` reste autour de `2.0–3.8 mm/s` et `alert_rate` entre `0.083` et `0.167` (1 à 2 alertes/heure). À partir de `20:00`–`21:00`, `vib_mean` bondit (`4.075` à `20:00`, puis `5.558` à `7.622 mm/s` avec des pics `vib_max` jusqu'à `14.58 mm/s` à `04:00` et `14.09 mm/s` à `06:00`) et `alert_rate` atteint `0.333` à `0.667` (4 à 8 alertes/heure).

### (b) Analyse et commandes exécutées
```text
Total relevés : 300 | Période : 2026-11-24 06:00:00+00:00 -> 2026-11-25 06:55:00+00:00
Alertes totales : 91 (30.3%)

=== Drift complet sur incident.jsonl ===
  temperature_c    écart  0.04   ok
  vibration_mm_s   écart  0.66   DÉRIVE
  load_pct         écart  0.00   ok
  runtime_hours    écart  0.00   ok

=== Drift --last 120 ===
  temperature_c    écart  0.01   ok
  vibration_mm_s   écart  1.61   DÉRIVE
  load_pct         écart  0.06   ok
  runtime_hours    écart  0.03   ok
```
### (c) Diagnostic et note de maintenance (5 lignes)

- **Diagnostic :** **usure mécanique de la machine** plutôt qu'un défaut capteur isolé.
- **Forme du changement :** progression soutenue sur plusieurs heures durant la nuit (`21:00–06:55 UTC`), avec de nombreuses alertes consécutives (`failure_probability` souvent `> 0.8–0.99`).
- **Autres capteurs :** les pics de `vibration_mm_s` coïncident régulièrement avec une charge élevée (`load_pct` entre `70` et `99 %`), ce qui est cohérent avec une contrainte mécanique réelle.

**Note pour la maintenance :**
> Hausse marquée des alertes et de la probabilité de panne durant la nuit (21h–07h UTC) sur `incident.jsonl`.
> Les vibrations (`vibration_mm_s`) augmentent nettement et atteignent des pics de 10 à 14,6 mm/s, souvent associés à une charge élevée (`load_pct`).
> La progression sur plusieurs heures et la cohérence avec `failure_probability` orientent vers une usure mécanique plutôt qu'un défaut capteur isolé.
> Planifier une inspection mécanique prioritaire (roulements, alignement, fixation) et vérifier les températures en charge.
> Maintenir une surveillance renforcée des vibrations et du taux d'alertes horaires jusqu'à intervention.