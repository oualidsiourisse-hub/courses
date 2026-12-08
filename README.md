## Ce que fait le projet
Ce projet a pour but de faire une liste de courses afin d'apprendre a utiliser   docker et kubernetes.

## Le schéma de la chaîne
```
main.py + requirements.txt + Dockerfile  →  docker build  →  IMAGE
IMAGE  →  docker run  →  CONTENEUR (processus qui tourne, avec sa mémoire) 
git push → workflow GitHub Actions → image sur GHCR (tag = SHA du commit) → Deployment → pods api et db
```

## Lancer en local avec Compose
```
docker compose -f docker-compose.prod.yml up -d
```

## Lancer sur Kubernetes
```
kubectl apply -f k8s/namespace.yaml
kubectl create secret generic db-credentials -n courses --from-literal=POSTGRES_USER=<nom-USER> --from-literal=POSTGRES_PASSWORD=<choisis-un-mot-de-passe> --from-literal=DATABASE_URL='host=db port=5432 dbname=courses user=<nom-USER> password=<choisis-un-mot-de-passe>'
kubectl apply -f k8s/db-pvc.yaml
kubectl apply -f k8s/db-deployment.yaml
kubectl apply -f k8s/db-service.yaml
kubectl apply -f k8s/api-deployment.yaml
```


## Ce que j'ai appris
Creer un docker-compose, un dockerfile avec des dependances, Comment creer et déployer avec un Deployment, creer un service, un volume, un workflow et l'importance d'avoir un volume pour ne pas perdre ses données.

## Ce qui reste à améliorer
- le paquet privé (imagePullSecret)
- un Secret chiffré (Sealed Secrets)
- le déploiement automatique du nouveau tag
- les tests dans le workflow