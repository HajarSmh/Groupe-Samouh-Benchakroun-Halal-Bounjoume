# Compte rendu · TP8, partie 1 : un LLM dans MaintAI, et la recherche par le sens

**Author :** Hajar Samouh  · **Groupe :** G6  ·  **Membres :** [Samouh Hajar - Benchakroune Imane - Halal Saad - Bounjoume Oussama]  ·  **Date :** 23-12-2026 **Heure :** 17:50

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP8.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).
> Quand une partie demande une **prédiction**, écrivez-la **avant** d'exécuter, et ne la corrigez pas ensuite.

---

## 1. Mise en place (dans `TP/TP8`)

Sortie de `ollama list` (les deux modèles) :

```
NAME                    ID              SIZE      MODIFIED      
qwen3-embedding:0.6b    ac6da0dfba84    639 MB    9 minutes ago    
qwen2.5:1.5b            65ec06548149    986 MB    9 minutes ago    
qwen3:4b                359d7dd4bcda    2.5 GB    6 weeks ago      
gemma3:4b               68ceab7e468a    3.4 GB    7 weeks ago      
qwen2.5:3b              357c53fb659c    1.9 GB    7 weeks ago      
qwen3:8b                500a1f067a9f    5.2 GB    5 months ago     
qwen3.5:cloud           a7bf6f7891c3    -         9 months ago    
```

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```
======================= 16 failed, 57 passed, 4 warnings in 20.24s ===============================
```

## 2. Sprint 1 : du message du technicien à un incident vérifié

**Prédiction.** Sur les 5 messages de `messages.txt`, combien de réponses du LLM seront valides **sans** le schéma imposé ? Et avec ?

>Sans : 0  ·  Avec : 5

Votre classe `Incident` et votre fonction `extraire_incident` :

```python
class Incident(BaseModel):
    """Le formulaire que le LLM doit remplir."""

    machine: str
    symptome: Literal["surchauffe", "vibration", "bruit", "fuite", "arret", "autre"]
    urgence: int = Field(ge=1, le=3)
    temperature_c: float | None = Field(default=None, ge=-20, le=150)


def extraire_incident(message: str, llm: LLM) -> Incident:
    """Demande au LLM de remplir le formulaire ; vérifie ; renvoie l'erreur une fois ; abandonne."""
    consigne = (
        "Extrais l'incident de ce message de technicien. Réponds uniquement en JSON "
        f"avec les champs machine, symptome, urgence (1 à 3), temperature_c.\n\n{message}"
    )
    for _ in range(2):
        brut = llm(consigne)
        try:
            return Incident.model_validate_json(brut)
        except ValidationError as err:
            consigne += f"\n\nRéponse invalide : {err.errors()[0]['msg']}. Corrige."
    raise ValueError("Le LLM n'a pas produit de JSON valide")
```

Sortie de `python -m maintai.llm "..."` pour deux messages, et le temps de réponse :

```
python -m maintai.llm "la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin" 
{"machine": "la presse 3", "symptome": "surchauffe", "urgence": 3, "temperature_c": 85.0}
TotalSeconds      : 5,4465997

Measure-Command { python -m maintai.llm "fuite d'huile sous le tour T1, la flaque grandit, j'ai arrêté la machine" | Out-Host }
{"machine": "T1", "symptome": "fuite", "urgence": 2, "temperature_c": null}
TotalSeconds      : 4,3009916
```

Un incident **valide mais faux** que vous avez obtenu : le message, la réponse, et ce qui est faux.

> Message : « la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin ».
Réponse : {"machine": "la presse 3", "symptome": "surchauffe", "urgence": 3, "temperature_c": 85.0}
Ce qui est faux : la réponse est incomplète. La forte vibration a disparu, car le formulaire n'a qu'une case symptome. Pydantic vérifie la forme, pas la fidélité au message.

## 3. Sprint 2 : chercher par le sens

**Prédiction.** Avec des morceaux de 30 mots, puis de 150 mots : lequel aura le meilleur hit@3 ? le meilleur hit@1 ? Pourquoi ?

>Je pense que 150 mots aura le meilleur hit@3, car chaque morceau contient plus de contexte et a plus de chances d'inclure la réponse. Je pense que 30 mots aura le meilleur hit@1, car un petit morceau traite une idée plus précise, donc son vecteur est plus proche de la question.


Vos fonctions `decouper` et `chercher` :

```python
def decouper(texte: str, taille: int = 60, chevauchement: int = 15) -> list[str]:
    """Des morceaux de `taille` mots ; deux morceaux voisins partagent `chevauchement` mots."""
    if not 0 <= chevauchement < taille:
        raise ValueError("Il faut 0 <= chevauchement < taille")
    mots = texte.split()
    morceaux = []
    for debut in range(0, len(mots), taille - chevauchement):
        morceaux.append(" ".join(mots[debut:debut + taille]))
        if debut + taille >= len(mots):
            break
    return morceaux


def chercher(question: str, index: Index, embed: Embedder, k: int = 3) -> list[dict]:
    """Les k morceaux les plus proches de la question, du plus proche au moins proche."""
    q = normaliser(embed([question]))[0]
    scores = index.vecteurs @ q
    meilleurs = np.argsort(scores)[::-1][:k]
    return [{**index.morceaux[i], "score": round(float(scores[i]), 3)} for i in meilleurs]
```

Sorties de `python -m maintai.rag.index` et `python -m maintai.rag.evaluate` (et `-k 1`) pour vos deux tailles :

```
> python -m maintai.rag.index
55 morceaux de 60 mots (chevauchement 15), vecteurs de 1024 nombres, 53 s
> python -m maintai.rag.evaluate
hit@3 = 0.87 (13/15 questions)
  ratée : Le moteur de la presse est brûlant, faut-il l'arrêter ?
  ratée : Tous les combien faut-il vidanger l'huile de la presse hydraulique ?
> python -m maintai.rag.evaluate -k 1
hit@1 = 0.53 (8/15 questions)
  ratée : Que faire si la vibration dépasse 15 mm/s ?
  ratée : Le moteur de la presse est brûlant, faut-il l'arrêter ?
  ratée : Tous les combien faut-il vidanger l'huile de la presse hydraulique ?
  ratée : Le compresseur fait un bruit de métal quand il démarre, d'où ça vient ?
  ratée : La bande transporteuse ne bouge plus, que vérifier en premier ?
  ratée : Il y a une flaque d'huile sous le tour, que faire ?
  ratée : Quelles sont les étapes pour mettre une machine en sécurité avant de la réparer ?
```

| Taille, chevauchement | Morceaux | Durée de l'index (s) | hit@1 | hit@3 |
|---|---|---|---|---|
| 30, 10 | 118 | 59 | 0,53 (8/15) | 0,73 (11/15) |
| 150, 30 | 22 | 43 | 0,67 (10/15) | 0,87 (13/15) |

Une question ratée : quel morceau la recherche a-t-elle rendu à la place, et pourquoi selon vous ?

>« Où faut-il jeter les chiffons pleins d'huile ? » (150/30). Le premier morceau rendu vient de `manuel_atelier.md` (score 0,435) et commence par « les poubelles ordinaires ». Notre hypothèse : le découpage a coupé la phrase sur les chiffons, et ce morceau, qui parle surtout des huiles usagées, n'en contient que la fin.

## 4. Décision : l'ADR 007 « taille des morceaux »

Copiez `docs/adr/000-modele.md` en `docs/adr/007-taille-des-morceaux.md` et remplissez-le avec **vos** mesures.

## 5. Questions de compréhension

1. Pourquoi `extraire_incident` reçoit-elle le LLM en paramètre ? Que se passerait-il dans la CI de GitHub sinon ?

>Pour pouvoir remplacer le vrai modèle par un faux dans les tests, qui deviennent rapides et reproductibles. Sinon, la CI de GitHub, où Ollama ne tourne pas, échouerait avec une erreur de connexion.
2. Votre test `test_une_reponse_invalide_est_renvoyee_une_fois_avec_l_erreur` passe. Prouve-t-il que le vrai modèle corrige ses erreurs ?

>Non. Le faux LLM renvoie une réponse valide écrite à l'avance. Le test prouve seulement que le code renvoie l'erreur une fois et accepte la seconde réponse.
3. Pourquoi faut-il le même modèle d'embedding pour l'index et pour les questions ?

>Chaque modèle construit son propre espace de vecteurs. Comparer des vecteurs de deux modèles différents donne des scores sans signification.
4. Un score de 0,40 entre une question et un morceau : est-ce une bonne correspondance ?

>Probablement pas. Dans l'exemple du cours, une phrase sans rapport obtient 0,38 et une phrase proche 0,634. Il faut toutefois comparer avec les autres scores et lire le morceau.

## 6. Le rendu Git

Branche, commits, lien de la pull request, état de la CI (verte ?) :

https://github.com/HajarSmh/Groupe-Samouh-Benchakroun-Halal-Bounjoume/tree/dev/Tps/Tp8/Hajar_Samouh

## 7. Ce qui reste flou

Tout est clair
