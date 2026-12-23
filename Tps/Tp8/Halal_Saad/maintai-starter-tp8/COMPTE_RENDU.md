# Compte rendu · TP8, partie 1 : un LLM dans MaintAI, et la recherche par le sens

***Groupe :** G6  ·  **Membres :** [Samouh Hajar - Benchakroune Imane - Halal Saad - Bounjoume Oussama]  ·  **Date :** 23/12/2026 17h40

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP8.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).
> Quand une partie demande une **prédiction**, écrivez-la **avant** d'exécuter, et ne la corrigez pas ensuite.

---

## 1. Mise en place (dans `TP/TP8`)

Sortie de `ollama list` (les deux modèles) :

```
NAME                    ID              SIZE      MODIFIED           
qwen3-embedding:0.6b    ac6da0dfba84    639 MB    14 seconds ago        
qwen2.5:1.5b            65ec06548149    986 MB    About a minute ago    
qwen2.5vl:3b            fb90415cde1e    3.2 GB    3 weeks ago           
moondream:latest        55fc3abd3867    1.7 GB    3 weeks ago           
qwen2.5:3b              357c53fb659c    1.9 GB    3 weeks ago     
```

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```
==================================================== 17 failed, 56 passed, 4 warnings in 141.79s (0:02:21) ====================================================
```

## 2. Sprint 1 : du message du technicien à un incident vérifié

**Prédiction.** Sur les 5 messages de `messages.txt`, combien de réponses du LLM seront valides **sans** le schéma imposé ? Et avec ?

Sans : 0  ·  Avec : 5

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
            erreur = err.errors()[0]
            consigne += f"\n\nRéponse précédente invalide {erreur['loc']} : {erreur['msg']}. Corrige-la."
    raise ValueError("Le LLM n'a pas produit de JSON valide")
```

Sortie de `python -m maintai.llm "..."` pour deux messages, et le temps de réponse :

```
(.venv) PS C:\Users\dell\Desktop\GRP App Intelligente\Groupe-Samouh-Benchakroun-Halal-Bounjoume\Tps\Tp8\Halal_Saad\maintai-starter-tp8> Measure-Command { python -m maintai.llm "la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin" | Out-Host }
{"machine": "la presse 3", "symptome": "vibration", "urgence": 3, "temperature_c": 85.0}
TotalSeconds      : 25.7071751

(.venv) PS C:\Users\dell\Desktop\GRP App Intelligente\Groupe-Samouh-Benchakroun-Halal-Bounjoume\Tps\Tp8\Halal_Saad\maintai-starter-tp8> Measure-Command { python -m maintai.llm "fuite d'huile sous le tour T1, la flaque grandit, j'ai arrêté la machine" | Out-Host }
{"machine": "T1", "symptome": "fuite", "urgence": 2, "temperature_c": null}
TotalSeconds      : 9.6358323

===================================================================== 10 passed in 5.90s ======================================================================
```

Un incident **valide mais faux** que vous avez obtenu : le message, la réponse, et ce qui est faux.

- Message : « la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin »
- Réponse : `{"machine": "la presse 3", "symptome": "vibration", "urgence": 3, "temperature_c": 85.0}`
- Ce qui est faux : la réponse respecte le schéma mais ne retient que la vibration. La surchauffe, pourtant citée en premier, disparaît du symptôme, car le formulaire n'a qu'une seule case.

## 3. Sprint 2 : chercher par le sens

**Prédiction.** Avec des morceaux de 30 mots, puis de 150 mots : lequel aura le meilleur hit@3 ? le meilleur hit@1 ? Pourquoi ?

- Je pense que 150 mots aura le meilleur hit@3 car chaque morceau contient plus de contexte et a plus de chance d'inclure la reponse. Je pense que 30 mots aura le meilleur hit@1, car un petit morceau traite une idee plus precise, donc son vecteur est plus proche de la question. 

Vos fonctions `decouper` et `chercher` :

```python
def decouper(texte: str, taille: int = 60, chevauchement: int = 15) -> list[str]:
    if not 0 <= chevauchement < taille:
        raise ValueError("Il faut 0 <= chevauchement < taille")
    mots = texte.split()
    pas = taille - chevauchement
    morceaux = []
    for debut in range(0, len(mots), pas):
        morceaux.append(" ".join(mots[debut:debut + taille]))
        if debut + taille >= len(mots):
            break
    return morceaux


def chercher(question: str, index: Index, embed: Embedder, k: int = 3) -> list[dict]:
    q = normaliser(embed([question]))[0]
    scores = index.vecteurs @ q
    meilleurs = np.argsort(scores)[::-1][:k]
    return [{**index.morceaux[i], "score": round(float(scores[i]), 3)} for i in meilleurs]
```

Sorties de `python -m maintai.rag.index` et `python -m maintai.rag.evaluate` (et `-k 1`) pour vos deux tailles :

```
===================================================== 1 failed, 72 passed, 4 warnings in 89.74s (0:01:29) ===================================================== (failed pour test_ci)

python -m maintai.rag.index --taille 30 --chevauchement 10
118 morceaux de 30 mots (chevauchement 10), vecteurs de 1024 nombres, 87 s -> C:\Users\dell\Desktop\GRP App Intelligente\Groupe-Samouh-Benchakroun-Halal-Bounjoume\Tps\Tp8\Halal_Saad\maintai-starter-tp8\index
python -m maintai.rag.evaluate
hit@3 = 0.80 (12/15 questions)
  ratée : Tous les combien faut-il vidanger l'huile de la presse hydraulique ?
  ratée : Pourquoi la presse 3 est-elle tombée en panne en 2024 ?
  ratée : Quelle pression doit-on avoir aux prises d'air de l'atelier ?
python -m maintai.rag.evaluate -k 1
hit@1 = 0.53 (8/15 questions)
  ratée : Que faire si la vibration dépasse 15 mm/s ?
  ratée : Le moteur de la presse est brûlant, faut-il l'arrêter ?
  ratée : Tous les combien faut-il vidanger l'huile de la presse hydraulique ?
  ratée : Quelles sont les étapes pour mettre une machine en sécurité avant de la réparer ?
  ratée : Pourquoi la presse 3 est-elle tombée en panne en 2024 ?
  ratée : Quelle pression doit-on avoir aux prises d'air de l'atelier ?
  ratée : Combien de temps faut-il pour recharger un chariot élévateur ?
python -m maintai.rag.index --taille 150 --chevauchement 30
22 morceaux de 150 mots (chevauchement 30), vecteurs de 1024 nombres, 57 s -> C:\Users\dell\Desktop\GRP App Intelligente\Groupe-Samouh-Benchakroun-Halal-Bounjoume\Tps\Tp8\Halal_Saad\maintai-starter-tp8\index
python -m maintai.rag.evaluate
hit@3 = 0.87 (13/15 questions)
  ratée : Où faut-il jeter les chiffons pleins d'huile ?
  ratée : Quand a-t-on changé la courroie du compresseur C1 ?
python -m maintai.rag.evaluate -k 1
hit@1 = 0.67 (10/15 questions)
  ratée : Le moteur de la presse est brûlant, faut-il l'arrêter ?
  ratée : Le compresseur fait un bruit de métal quand il démarre, d'où ça vient ?
  ratée : Que se passe-t-il si la pompe tourne sans eau ?
  ratée : Où faut-il jeter les chiffons pleins d'huile ?
  ratée : Quand a-t-on changé la courroie du compresseur C1 ?
```

| Taille, chevauchement | Morceaux | Durée de l'index (s) | hit@1 | hit@3 |
|---|---|---|---|---|
| 30, 10 | 118 | 87 | 0,53 | 0,80 |
| 150, 30 | 22 | 57 | 0,67 | 0,87 |

Une question ratée : quel morceau la recherche a-t-elle rendu à la place, et pourquoi selon vous ?

**Question :** « Où faut-il jeter les chiffons pleins d'huile ? »
 
**Passage attendu** (`manuel_atelier.md`, section 5) : les chiffons souillés d'huile vont dans le fût rouge du local technique.
 
**Morceau rendu au rang 1** (score 0,434) : un morceau du même document qui commence par « les poubelles ordinaires. Les huiles usagées sont vidées dans la cuve… ».
 
**Explication :** le découpage a coupé la phrase : ce morceau n'en garde que la fin, sans « fût rouge ». Grâce au chevauchement, le morceau précédent contient la phrase entière, mais il n'est pas dans les trois premiers, sans doute parce que ses 150 mots mélangent plusieurs sujets et diluent cette consigne. Avec des morceaux de 30 mots, la question était réussie dès le rang 1.

## 4. Décision : l'ADR 007 « taille des morceaux »

Copiez `docs/adr/000-modele.md` en `docs/adr/007-taille-des-morceaux.md` et remplissez-le avec **vos** mesures.

## 5. Questions de compréhension

**1. Pourquoi `extraire_incident` reçoit-elle le LLM en paramètre ? Que se passerait-il dans la CI de GitHub sinon ?**
 
Pour pouvoir remplacer le vrai modèle par un faux dans les tests, qui sont alors rapides, reproductibles et sans réseau. Si la fonction appelait directement Ollama, la CI échouerait à la connexion, car aucun serveur Ollama n'y tourne.
 
**2. Votre test `test_une_reponse_invalide_est_renvoyee_une_fois_avec_l_erreur` passe. Prouve-t-il que le vrai modèle corrige ses erreurs ?**
 
Non. Le faux LLM donne des réponses écrites d'avance. Le test vérifie le comportement de notre code (renvoyer l'erreur et réessayer une fois), pas la capacité du modèle à se corriger.
 
**3. Pourquoi faut-il le même modèle d'embedding pour l'index et pour les questions ?**
 
Chaque modèle place les textes dans son propre espace de vecteurs. Comparer par cosinus des vecteurs issus de deux modèles n'a pas de sens, et leurs dimensions peuvent même différer.
 
**4. Un score de 0,40 entre une question et un morceau : est-ce une bonne correspondance ?**
 
On ne peut pas le juger seul, mais c'est probablement faible : le polycopié donne 0,38 pour une phrase sans rapport et 0,634 pour deux phrases de sens proche. Il faut comparer ce score à ceux des autres morceaux et vérifier le contenu du passage.

## 6. Le rendu Git

Branche, commits, lien de la pull request, état de la CI (verte ?) :

https://github.com/HajarSmh/Groupe-Samouh-Benchakroun-Halal-Bounjoume/tree/dev/Tps

## 7. Ce qui reste flou

- Rien.
