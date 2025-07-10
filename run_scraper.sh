#!/bin/bash

export $(grep -v '^#' .env | xargs)

# Parámetros
PROFILE="martin"
REPO_URI="854957066522.dkr.ecr.us-east-1.amazonaws.com/obligatorio/scrapper-api"
IMAGE_TAG="latest"
COMPOSE_FILE="ec2-A.yml"

# Autenticarse en ECR
echo "[+] Logueando en ECR..."
aws ecr get-login-password \
| docker login --username AWS \
  --password-stdin $REPO_URI

# Descargar la última versión de la imagen
#docker pull $REPO_URI:$IMAGE_TAG

# Ejecutar contenedor
#docker run --rm --env-file .env $REPO_URI:$IMAGE_TAG

# Pull de la última imagen
echo "[+] Haciendo pull de la imagen de ECR..."
docker-compose -f $COMPOSE_FILE pull

# Levanta el contenedor en segundo plano
echo "[+] Levantando la API con docker compose..."
docker-compose -f $COMPOSE_FILE up -d
~                                                                                                                                                                                                      
~                                              

