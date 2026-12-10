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

À faire une seule fois, dans cet ordre. Ensuite, c'est ArgoCD qui déploie tout le contenu du dossier `k8s/`.

```
kubectl apply -f k8s/namespace.yaml

kubectl create secret generic db-credentials -n courses --from-literal=POSTGRES_USER=<nom-USER> --from-literal=POSTGRES_PASSWORD=<mot-de-passe> --from-literal=DATABASE_URL='host=db port=5432 dbname=courses user=<nom-USER> password=<mot-de-passe>'

kubectl create secret docker-registry ghcr-pull -n courses --docker-server=ghcr.io --docker-username=<compte-github> --docker-password=<jeton-read:packages>

kubectl create namespace argocd
kubectl apply -n argocd --server-side -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml

kubectl apply -f argocd/application.yaml
```

Le jeton de `ghcr-pull` expire : après son expiration, un nouveau déploiement échoue en `ImagePullBackOff`. Il faut alors recréer le Secret avec un nouveau jeton.

## À savoir

Après chaque `git push`, le workflow ajoute un commit (`ci: déploie ...`). Il faut faire un `git pull` avant de pousser à nouveau.

## Ce que j'ai appris

Créer un docker-compose, un Dockerfile avec des dépendances, créer et déployer avec un Deployment, créer un Service, un volume, un workflow, et l'importance d'avoir un volume pour ne pas perdre ses données. Avec ArgoCD, c'est Git qui commande le cluster : on modifie un fichier, on pousse, et le cluster suit.


## Ce qui reste à améliorer

- un Secret chiffré (Sealed Secrets), pour mettre `db-credentials` et `ghcr-pull` dans Git
- des limites de ressources (`resources`) sur les conteneurs
- un filtre `paths:` pour que le workflow ne se lance pas à chaque modification du README
- des tests dans le workflow
- renouveler le jeton de `ghcr-pull` avant son expiration