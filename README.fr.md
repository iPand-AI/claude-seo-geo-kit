# Kit Claude SEO + GEO

**8 agents et 8 commandes pour Claude Code qui font tourner le SEO et le GEO d'un site.** Audit technique, visibilité dans les IA (ChatGPT, Gemini, Perplexity et les IA de Google peuvent-ils lire et citer ton site), mots-clés, Google Analytics 4, Search Console, articles, mise à jour des pages et rapport de la semaine.

Une version simple, pas une suite d'expert. Les deux audits marchent en 5 minutes, sans autre compte. Tu branches tes données quand tu veux aller plus loin.

[English version](README.md)

## Ce qu'il contient

| Agent | Ce qu'il fait | Ce qu'il lui faut |
|---|---|---|
| `seo-auditor` | Parcourt le site, vérifie titles, descriptions, H1, canonicals, noindex, liens cassés, données structurées, images et vitesse, puis donne les corrections par priorité | rien (la Search Console en option, pour pondérer par le trafic) |
| `geo-auditor` | Vérifie les robots des IA dans le robots.txt, le llms.txt, les données structurées, les réponses directes et la présence sur les sites tiers, puis liste les questions à suivre | rien |
| `keyword-researcher` | Idées de mots-clés regroupées par intention en plan de contenu. Volumes, difficulté et mots-clés des concurrents quand DataForSEO est branché | rien (Search Console conseillée, DataForSEO en option) |
| `ga4-analyst` | Trafic, canaux, pages d'entrée, événements clés, et les visites envoyées par les IA | Google Analytics 4 |
| `search-console-analyst` | Requêtes à portée de main, taux de clic faible, requêtes en forme de question, pages en baisse, indexation | Search Console |
| `content-writer` | Un brief, puis l'article : introduction qui répond tout de suite, FAQ, liens internes, balises et JSON-LD | rien (DataForSEO en option) |
| `page-optimizer` | Réécrit le title, la description et l'introduction d'une page existante pour les requêtes où elle y est presque | Search Console conseillée |
| `seo-reporter` | Le rapport de la semaine sur une page : ce qui a bougé, ce qui compte, quoi faire ensuite | les autres rapports |

| Commande | Exemple |
|---|---|
| `/setup-check` | ce qui est prêt, ce qu'il reste à brancher |
| `/seo-audit` | `/seo-audit https://exemple.fr 50` |
| `/geo-audit` | `/geo-audit https://exemple.fr "Exemple" "chaussures de running"` |
| `/keyword-plan` | `/keyword-plan "chaussures de trail" France fr exemple.fr` |
| `/traffic-report` | `/traffic-report 28` |
| `/write-article` | `/write-article "comment choisir ses chaussures de trail"` |
| `/optimize-page` | `/optimize-page https://exemple.fr/blog/chaussures-trail` |
| `/weekly-report` | `/weekly-report https://exemple.fr` |

Tu peux aussi demander simplement : « audite mon site », « est-ce que ChatGPT peut nous citer ? », « écris un article sur… ». Claude choisit le bon agent et répond en français.

## Installation (5 minutes)

1. Installe [Claude Code](https://docs.claude.com/en/docs/claude-code/overview).
2. Vérifie Python 3.9 ou plus récent : `python3 --version` (Windows : `py --version`, ou installe-le depuis [python.org](https://www.python.org/downloads/)).
3. Récupère le kit :
   ```
   git clone https://github.com/iPand-AI/claude-seo-geo-kit.git
   cd claude-seo-geo-kit
   ```
4. Lance Claude Code dans le dossier : `./start.sh` (Mac, Linux), `.\start.ps1` (Windows), ou simplement `claude`. Fais confiance au dossier. Claude Code demande s'il peut utiliser les serveurs MCP du projet : accepte ceux que tu vas configurer, les autres restent simplement éteints. Pas de compte DataForSEO ? Refuse-le, tout le reste marche sans lui.
5. Lance tes premiers audits :
   ```
   /seo-audit https://ton-site.fr
   /geo-audit https://ton-site.fr "Ta marque"
   ```
   Les rapports arrivent dans `reports/`.

## Brancher tes données (facultatif)

| Connexion | Ce qu'elle apporte | Guide (en anglais) |
|---|---|---|
| Search Console et Google Analytics 4 | requêtes, positions, taux de clic, indexation, trafic, visites venues des IA | [docs/setup-google.md](docs/setup-google.md) |
| DataForSEO | volumes, difficulté, intention, résultats en direct, mots-clés des concurrents | [docs/setup-dataforseo.md](docs/setup-dataforseo.md) |

Les identifiants vont dans un fichier `.env` (copie de `.env.example`), jamais dans le dépôt. `start.sh` et `start.ps1` le chargent avant de lancer Claude Code.

## Ce que ça coûte

- Claude Code : ton abonnement habituel. `/weekly-report` lance plusieurs agents et consomme plus qu'un audit seul.
- API Google : gratuites dans les limites de Google.
- DataForSEO : en option, paiement à l'usage. Sans lui, `/keyword-plan` marche avec la Search Console et la recherche web, sans les volumes. Une fois branché, chaque commande fait au plus 10 appels payants, sauf si tu en demandes plus, et Claude Code te demande avant chaque appel payant.

## Comment c'est fait

```
.claude/agents/      les 8 agents (un fichier Markdown chacun, facile à modifier)
.claude/skills/      les 8 commandes
.claude/settings.json  ce qui tourne sans demander : les scripts, la recherche web, les outils en lecture seule
.mcp.json            serveurs DataForSEO, Google Analytics et Search Console
scripts/             seo_scan.py et ai_robots.py, bibliothèque standard de Python seulement
reports/  content/   ce que les agents écrivent
tests/               python3 -m unittest discover -s tests -v
```

Modifie les agents comme tu veux, ce sont des fichiers texte.

## Les limites, honnêtement

- Le scan lit le HTML brut. Un contenu construit seulement en JavaScript n'est pas vu, et la vitesse mesurée est le temps de réponse du HTML, pas les Core Web Vitals.
- L'audit GEO vérifie si les IA **peuvent** lire et citer ton site, et où ta marque apparaît sur le web. Il ne mesure pas ce qu'elles **répondent**. Pour ça, il faut poser régulièrement les mêmes questions à chaque IA et lire les réponses. L'audit GEO te donne les questions à suivre.
- Les éditeurs d'IA ajoutent et renomment leurs robots. La liste de `scripts/ai_robots.py` renvoie vers chaque page officielle, vérifie-les si un rapport te paraît étrange.
- Tout est en lecture seule. Le kit ne modifie jamais ton site, ton CMS ni tes propriétés Google.

## Windows

Utilise `.\start.ps1`. Si un serveur MCP ne démarre pas, ouvre `.mcp.json`, remplace `"command": "npx"` (ou `"uvx"`) par `"command": "cmd"`, puis ajoute `"/c", "npx"` (ou `"/c", "uvx"`) au début de `args`.

## À propos

Fait par Christophe Tran. Les issues et les pull requests sont les bienvenues.

Licence MIT.
