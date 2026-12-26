## Ce que fait le projet

Ce projet est une API de liste de courses (FastAPI + PostgreSQL), pour apprendre à utiliser Docker et Kubernetes, de bout en bout : de l'image jusqu'au déploiement automatique.

## Le schéma de la chaîne

Chez moi :

```
main.py + requirements.txt + Dockerfile  →  docker build  →  IMAGE
IMAGE  →  docker run  →  CONTENEUR (processus qui tourne, avec sa mémoire)
```

À chaque `git push` :

```
git push
  → workflow GitHub Actions
      → construit l'image et la pousse sur GHCR (tag = SHA du commit)
      → écrit ce SHA dans k8s/api-deployment.yaml et commite
  → ArgoCD (dans le cluster) voit le nouveau commit et applique k8s/
  → le Deployment api crée de nouveaux pods avec la nouvelle image
```

Dans le cluster :

```
pods api  →  Service db  →  pod db  →  PVC db-data (les données)
```

## Lancer en local avec Compose

```
docker compose up -d --build
```

La version `docker-compose.prod.yml` utilise une image déjà publiée sur GHCR :

```
docker compose -f docker-compose.prod.yml up -d
```

## Lancer sur Kubernetes

Ces commandes ne sont à lancer qu'une fois, sur un cluster neuf. Ensuite, tout est géré par Git.

1. Créer le namespace :
   ```
   kubectl apply -f k8s/namespace.yaml
   ```
2. Installer le contrôleur Sealed Secrets (il déchiffre les secrets stockés dans Git) :
   ```
   kubectl apply -f https://github.com/bitnami/sealed-secrets/releases/download/v0.39.0/controller.yaml
   ```
3. **Cluster neuf uniquement** : restaurer la clé privée sauvegardée, puis redémarrer le contrôleur :
   ```
   kubectl apply -f sealed-secrets-key.yaml
   kubectl rollout restart deployment sealed-secrets-controller -n kube-system
   ```
   Sans cette clé, les fichiers `k8s/*-sealed.yaml` ne peuvent pas être déchiffrés.
4. Installer ArgoCD (même commande qu'avant, avec `--server-side`).
5. Déclarer l'application :
   ```
   kubectl apply -f argocd/application.yaml
   ```

ArgoCD lit ensuite le dossier `k8s/` du dépôt et crée tout le reste, y compris les Secrets à partir des fichiers chiffrés.

## Secrets

Aucun mot de passe ni jeton n'est stocké en clair dans Git. Les Secrets (`db-credentials`, `ghcr-pull`) sont chiffrés avec Sealed Secrets : seul le contrôleur du cluster peut les déchiffrer.

Pour créer ou changer un secret :
```
kubectl create secret generic db-credentials -n courses `
  --from-literal=CLE=valeur `
  --dry-run=client -o yaml | kubeseal --format yaml -w k8s/db-credentials-sealed.yaml
```
Puis commit et push : ArgoCD applique le fichier, le contrôleur le déchiffre.

La clé privée du contrôleur est sauvegardée **hors du dépôt**, dans un gestionnaire de mots de passe. Elle ne doit jamais être commitée.

## À savoir

Après chaque `git push`, le workflow ajoute un commit (`ci: déploie ...`). Il faut faire un `git pull` avant de pousser à nouveau.
- Le jeton `ghcr-pull` (lecture des paquets GHCR) expire autour du **11 mars 2027**. Pour le renouveler : créer un nouveau jeton `read:packages` sur GitHub, refaire le `kubectl create secret docker-registry … | kubeseal …`, commiter le fichier.
- Le workflow ne se lance que pour les changements dans `app/**`. Modifier `k8s/` ou le README ne reconstruit pas l'image.
- Les deux Deployments ont des `requests` et des `limits` de CPU et de mémoire.

## Ce que j'ai appris

Créer un docker-compose, un Dockerfile avec des dépendances, créer et déployer avec un Deployment, créer un Service, un volume, un workflow, et l'importance d'avoir un volume pour ne pas perdre ses données. Avec ArgoCD, c'est Git qui commande le cluster : on modifie un fichier, on pousse, et le cluster suit.


## Ce qui reste à améliorer

- Exécuter des tests dans le workflow avant de construire l'image.
- Utiliser `strategy: Recreate` pour la base de données (volume en lecture-écriture unique).
- Mettre à jour le tag périmé de `docker-compose.prod.yml`.

## Sécurité (DevSecOps)

Scans avec [Trivy](https://trivy.dev) (v0.76.2), lancé en conteneur.

| Scan | Commande (résumé) | Résultat |
|---|---|---|
| CVE de l'image de base `python:3.12-slim` | `trivy image --severity HIGH,CRITICAL` | 53 HIGH, tous sans correctif ; 0 avec `--ignore-unfixed` |
| CVE de l'image de l'API | `trivy image --ignore-unfixed` | 0 faille (Debian + 21 paquets Python) |
| Configuration (Dockerfile, k8s) | `trivy config` | API : 3 → 0 après durcissement ; base de données : 3 HIGH restantes |
| Secrets | `trivy fs --scanners secret` | rien détecté |

### Dans la CI
Le workflow `build.yml` construit l'image, la scanne (`--exit-code 1`), et ne la publie sur GHCR que si le scan passe. Sur une pull request, il scanne sans publier. Vérifié : une dépendance volontairement vulnérable (`urllib3==1.26.4`) a fait échouer le run, la version corrigée (2.8.0) l'a fait repasser au vert.

### Durcissement de l'API (Kubernetes)
`securityContext` : non-root (uid 1000), système de fichiers en lecture seule, pas d'élévation de privilèges, toutes les capabilities retirées, profil seccomp par défaut. Testé en local avec `docker run --read-only --user 1000 --cap-drop ALL`.

### Limites connues
- `db-deployment.yaml` : 3 alertes HIGH laissées volontairement. PostgreSQL démarre en root et écrit dans son système de fichiers. Les mêmes réglages le casseraient. À revoir avec un utilisateur et des volumes dédiés.
- Le scan de secrets ne lit pas l'historique Git.
- Les actions GitHub utilisées signalent une dépréciation de Node.js 20 : mise à jour des versions à prévoir.
- Les changements Kubernetes ne sont pas encore appliqués : ils le seront par ArgoCD à la fusion dans `main`.

### Ce que j'ai appris en sécurité

Une vulnérabilité (CVE) est une faille connue et publiée dans un logiciel. Trivy compare ce qu'il y a dans mon image (système et paquets Python) à une base de ces failles. Dans la colonne `Fixed Version`, il indique la version qui corrige chaque faille, ce qui m'a permis de réparer le run rouge : j'ai remplacé `urllib3==1.26.4` par `2.8.0`.

J'utilise `--ignore-unfixed` parce que les 53 failles de l'image de base n'avaient aucun correctif : je ne peux rien y changer, donc elles feraient échouer le scan pour rien. Avec `--exit-code 1`, Trivy renvoie une erreur quand il trouve une faille, et c'est ce qui fait échouer le workflow.

Je scanne l'image avant de la publier sur GHCR, pour qu'une image vulnérable n'atteigne jamais le registre ni le cluster. Je lance Trivy avec `docker run` plutôt qu'avec une action tierce, pour ne pas dépendre du code d'un tiers dans ma chaîne de déploiement.

J'ai aussi appris à lire un scan de configuration : durcir le `securityContext` de l'API (non-root, système de fichiers en lecture seule) a fait passer les alertes de 3 à 0. J'ai laissé la base de données telle quelle, car PostgreSQL a besoin d'écrire sur son disque, et je l'ai notée comme limite connue.