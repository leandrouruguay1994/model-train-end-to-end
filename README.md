[![Review Assignment Due Date](https://classroom.github.com/assets/deadline-readme-button-22041afd0340ce965d47ae6ef1cefeee28c7c493a6346c4f15d667ab976d596c.svg)](https://classroom.github.com/a/2g3w8Y9D)
# Práctico 3 - Web Scraping en AWS

En este práctico se implementará un web scraper utilizando Python y Docker para extraer información de propiedades inmobiliarias de un sitio web, a través de la utilización de servicios cloud en Amazon Web Services (AWS).

## Objetivos
- Implementar un web scraper utilizando Playwright
- Empaquetar la aplicación en un contenedor Docker
- Ejecutar la solución en algún servicio de AWS

**Nota:** se recomienda seguir los pasos en ese orden, dejando la ejecución en AWS una vez que el scraper ya funciona de manera local en Docker.

## Estructura del Proyecto

El proyecto está organizado de la siguiente manera:

- `src/main.py`: Punto de entrada de la aplicación
- `src/scrapers/gallito.py`: Implementación del scraper de referencia
- `src/scraper/<nombre>.py`: Implementación del scraper nuevo a implementar
- `src/structs/property.py`: Modelos de datos con Pydantic
- `Dockerfile`: Configuración del contenedor Docker
- `requirements.in`: Dependencias del proyecto

## Índice de Contenidos

1. [AWS CLI](https://docs.aws.amazon.com/es_es/cli/latest/userguide/getting-started-install.html)

   1.1 [¿Qué es AWS CLI?](#11-qué-es-aws-cli)

   1.2 [Instalación](#12-instalación)

   1.3 [Configuración](#13-configuración)

2. [Elastic Container Registry (ECR)](https://docs.aws.amazon.com/es_es/AmazonECR/latest/userguide/what-is-ecr.html)

   2.1 [¿Qué es ECR?](#21-qué-es-ecr)

   2.2 [¿Para qué sirve ECR?](#22-para-qué-sirve-ecr)

   2.3 [Creación de un repositorio en ECR](#23-creación-de-un-repositorio-en-ecr)

   2.4 [Subir una imagen a ECR](#24-subir-una-imagen-a-ecr)

   2.5 [Descargar una imagen desde ECR](#25-descargar-una-imagen-desde-ecr)

3. [Elastic Compute Cloud (EC2)](https://docs.aws.amazon.com/es_es/AmazonEC2/latest/UserGuide/concepts.html)

   3.1 [¿Qué es EC2?](#31-qué-es-ec2)

   3.2 [¿Para qué sirve EC2?](#32-para-qué-sirve-ec2)

   3.3 [Creación de una instancia en EC2](#33-creación-de-una-instancia-en-ec2)

   3.4 [Conexión desde computadora local a EC2](#34-conexión-desde-computadora-local-a-ec2)

   3.5 [Comparación de precios y especificaciones de instancias](#35-comparación-de-precios-y-especificaciones-de-instancias) 

4. [Amazon Simple Storage Service (S3)](https://docs.aws.amazon.com/es_es/AmazonS3/latest/userguide/Welcome.html?utm_source=chatgpt.com)

   4.1 [¿Qué es S3?](#41-qué-es-s3)

   4.2 [¿Para qué sirve S3?](#42-para-qué-sirve-s3)

   4.3 [Creación de un bucket en S3](#43-creación-de-un-bucket-en-s3)

   4.4 [Subir archivos a S3](#44-subir-archivos-a-s3)

   4.5 [Descargar archivos desde S3](#45-descargar-archivos-desde-s3)

   4.6 [Sincronizar directorios con S3](#46-sincronizar-directorios-con-s3)


## 1. AWS CLI

### 1.1 ¿Qué es AWS CLI?

La **AWS CLI** es una herramienta para gestionar servicios de AWS desde la línea de comandos, facilitando la automatización de tareas.

### 1.2 Instalación

**Windows:**
1. Descarga el instalador desde [AWS CLI Windows Installer](https://awscli.amazonaws.com/AWSCLIV2.msi).
2. Ejecuta el instalador y sigue las instrucciones.
3. Verifica la instalación con: 
   ```bash
   aws --version
   ```

**macOS:**
1. Descarga el instalador desde [AWS CLI macOS Installer](https://awscli.amazonaws.com/AWSCLIV2.pkg).
2. Ejecuta el instalador.
3. Verifica la instalación con: 
   ```bash
   aws --version
   ```

**Linux:**
1. Abre la terminal y descarga el instalador: 
   ```bash
   curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
   ```
2. Descomprime y ejecuta el instalador:
   ```bash
   unzip awscliv2.zip
   sudo ./aws/install
   ```
3. Verifica con: 
   ```bash
   aws --version
   ```

### 1.3 Configuración

Para configurar AWS CLI de manera segura, puedes usar perfiles múltiples:

```bash
# Crear un nuevo perfil
aws configure --profile mi-perfil

# O configurar el perfil por defecto
aws configure
```

En ambos casos, se te pedirá:
- **AWS Access Key ID**: Tu ID de clave de acceso
- **AWS Secret Access Key**: Tu clave secreta de acceso
- **Default region name**: La región de AWS (ej: us-east-1)
- **Default output format**: El formato de salida (json, text, table)

**Nota importante:** 
- Nunca compartas tus credenciales de AWS
- Usa perfiles diferentes para diferentes entornos (desarrollo, producción)
- Para usar un perfil específico, añade `--profile mi-perfil` a tus comandos
- Considera usar AWS SSO o roles IAM en lugar de claves de acceso cuando sea posible

### 1.4 AWS Academy

AWS Academy es un programa de formación en la nube que ofrece cursos y certificaciones para estudiantes y profesionales.

Para poder acceder a los servicios de una sesión temporal de AWS Academy, es necesario iniciar el lab y copiar las credenciales de acceso. Luego, habrá que exportar las credenciales como variables de entorno para poder utilizarlas en la línea de comandos de AWS CLI.

Ejemplo en Mac/Linux:
```bash
export AWS_ACCESS_KEY_ID="access_key_id"
export AWS_SECRET_ACCESS_KEY="secret_access_key"
export AWS_SESSION_TOKEN="session_token"
```

Ejemplo en Windows:
```bash
set AWS_ACCESS_KEY_ID="access_key_id"
set AWS_SECRET_ACCESS_KEY="secret_access_key"
set AWS_SESSION_TOKEN="session_token"
```

Estas credenciales son temporales durante la sesión del lab (máximo 4 horas) y, en caso de iniciar nuevamente el mismo lab, habrá que copiar nuevamente las credenciales y exportarlas como variables de entorno.

Podrán verificar que las credenciales están correctamente configuradas con el siguiente comando:
```bash
aws sts get-caller-identity
```


## 2. Elastic Container Registry (ECR)

### 2.1 ¿Qué es ECR?  
Amazon Elastic Container Registry (ECR) es un servicio de AWS para almacenar y administrar imágenes de contenedores de manera segura. Es un registro de contenedores completamente administrado que permite almacenar, gestionar y desplegar imágenes de contenedores Docker. Está integrado con Amazon Elastic Kubernetes Service (EKS) y AWS Fargate, pero también funciona con cualquier servicio de contenedores que use imágenes Docker. ([docs.aws.amazon.com](https://docs.aws.amazon.com/es_es/AmazonECR/latest/userguide/what-is-ecr.html))

### 2.2 ¿Para qué sirve ECR?  
ECR ofrece las siguientes funcionalidades y beneficios:

- Registro privado y seguro para almacenar imágenes Docker en AWS
- Integración nativa con servicios como: `ECS`, `EKS` y `Fargate`
- Escaneo automático de vulnerabilidades en las imágenes
- Control de acceso basado en `IAM` para gestionar permisos
- Replicación automática de imágenes entre regiones

### 2.3 Creación de un repositorio en ECR  
1. Accede a la consola de AWS y navega a **ECR**.
2. Haz clic en **"Create repository"**.
3. Asigna un nombre al repositorio y selecciona privado o público.
4. Haz clic en **"Create repository"**.

### 2.4 Subir una imagen a ECR  
1. **Autenticarse en ECR** con AWS CLI:  
   ```bash
   aws ecr get-login-password --region <REGION> | docker login --username AWS --password-stdin <AWS_ACCOUNT_ID>.dkr.ecr.<REGION>.amazonaws.com
   ```
2. **Etiquetar la imagen**:  
   ```bash
   docker tag <MI-IMAGEN>:latest <AWS_ACCOUNT_ID>.dkr.ecr.<REGION>.amazonaws.com/<MI-REPOSITORIO>:latest
   ```
3. **Subir la imagen a ECR**:  
   ```bash
   docker push <AWS_ACCOUNT_ID>.dkr.ecr.<REGION>.amazonaws.com/<MI-REPOSITORIO>:latest
   ```

### 2.5 Descargar una imagen desde ECR  
1. **Autenticarse en ECR**:  
   ```bash
   aws ecr get-login-password --region <REGION> | docker login --username AWS --password-stdin <AWS_ACCOUNT_ID>.dkr.ecr.<REGION>.amazonaws.com
   ```
2. **Descargar la imagen**:  
   ```bash
   docker pull <AWS_ACCOUNT_ID>.dkr.ecr.<REGION>.amazonaws.com/<MI-REPOSITORIO>:latest
   ```


## 3. Elastic Compute Cloud (EC2)

### 3.1 ¿Qué es EC2?  
Amazon Elastic Compute Cloud (EC2) es un servicio de AWS que proporciona servidores virtuales escalables en la nube. Permite ejecutar aplicaciones sin necesidad de gestionar hardware físico, ofreciendo opciones flexibles en cuanto a CPU, memoria y almacenamiento.  

**Servicios equivalentes en otras plataformas:**  
- **Microsoft Azure:** Azure Virtual Machines  
- **Google Cloud Platform (GCP):** Google Compute Engine  

### 3.2 ¿Para qué sirve EC2?  
EC2 se utiliza para ejecutar aplicaciones en la nube, desde sitios web hasta sistemas de Machine Learning en producción. Sus usos incluyen:  
- **Ejecución de contenedores o aplicaciones personalizadas:** Despliegue de aplicaciones en entornos controlados.  
- **Desarrollo y pruebas de software:** Creación de entornos de desarrollo y pruebas sin necesidad de hardware físico.  
- **Procesamiento de datos a gran escala:** Uso de instancias optimizadas para cómputo o GPU para tareas intensivas en recursos.  
- **Alojamiento de APIs o servicios web:** Implementación de servicios accesibles desde internet.  

### 3.3 Creación de una instancia en EC2   
1. Accede a la [consola de AWS](https://aws.amazon.com/console/) y navega a **EC2**.  
2. Haz clic en **"Launch instance"**.  
3. Asigna un nombre a la instancia y selecciona una imagen del sistema operativo (Amazon Linux, Ubuntu, etc.).  
4. Elige el tipo de instancia adecuado (por ejemplo, `t3.medium` para un equilibrio entre costo y rendimiento).  
5. Configura el almacenamiento (se recomienda un mínimo de 20 GB si se manejarán imágenes y archivos JSON).  
6. Crea o selecciona un **par de claves SSH** para la conexión.  
7. Configura el grupo de seguridad: permite el tráfico SSH (`22`) y otros puertos necesarios (por ejemplo, `8080` para una API).  
8. Haz clic en **"Launch"** y espera a que la instancia se inicie.  

### 3.4 Conexión desde computadora local a EC2  
Una vez que la instancia esté en funcionamiento:  
1. Obtén la dirección IP pública desde la consola de EC2.  
2. Conéctate desde tu terminal local utilizando SSH. Si usaste una clave llamada `mi-clave.pem` y el usuario es `ec2-user` (para Amazon Linux), el comando sería:  
   ```bash
   ssh -i mi-clave.pem ec2-user@<IP_PUBLICA>
   ```
3. Si la conexión es exitosa, tendrás acceso al servidor EC2.  

### 3.5 Comparación de precios y especificaciones de instancias  
Para comparar las especificaciones y precios de los diferentes tipos de instancias en AWS EC2, Azure Virtual Machines y GCP Compute Engine, puedes utilizar herramientas como [Vantage](https://www.vantage.sh/). Estas plataformas ofrecen comparativas detalladas que te ayudarán a seleccionar la opción más adecuada según tus necesidades y presupuesto.  

*Nota:* Los precios y especificaciones pueden variar según la región y el proveedor. Es recomendable revisar las calculadoras de precios oficiales y las herramientas de comparación antes de tomar una decisión.


## 4. Amazon Simple Storage Service (S3)

### 4.1 ¿Qué es S3?
Amazon Simple Storage Service (S3) es un servicio de almacenamiento de objetos que ofrece escalabilidad, disponibilidad de datos, seguridad y rendimiento líderes en el sector. Permite almacenar y recuperar cualquier cantidad de datos en cualquier momento, desde cualquier lugar. ([docs.aws.amazon.com](https://docs.aws.amazon.com/es_es/AmazonS3/latest/userguide/Welcome.html?utm_source=chatgpt.com))

### 4.2 ¿Para qué sirve S3?
S3 se utiliza para:
- Almacenar y respaldar datos de aplicaciones web y móviles.
- Archivar datos y realizar recuperaciones ante desastres.
- Almacenar datos para análisis y aprendizaje automático.
- Servir contenido estático para sitios web y aplicaciones.

### 4.3 Creación de un bucket en S3

**Desde la consola web:**
1. Inicia sesión en la [Consola de AWS](https://aws.amazon.com/console/).
2. Navega al servicio **S3**.
3. Haz clic en **"Crear bucket"**.
4. Asigna un nombre único y selecciona la región deseada.
5. Configura las opciones adicionales según tus necesidades y haz clic en **"Crear"**.

**Desde la línea de comandos:**
```bash
aws s3 mb s3://<nombre-del-bucket> --region <REGION>
```
Reemplaza `<nombre-del-bucket>` por el nombre deseado y `<REGION>` por la región de AWS donde se creará el bucket.

### 4.4 Subir archivos a S3

**Subir un archivo:**
```bash
aws s3 cp <archivo-local> s3://<nombre-del-bucket>/<ruta-del-objeto>
```

**Subir una carpeta completa:**
```bash
aws s3 cp <carpeta-local> s3://<nombre-del-bucket>/<ruta-del-objeto> --recursive
```

### 4.5 Descargar archivos desde S3

**Descargar un archivo:**
```bash
aws s3 cp s3://<nombre-del-bucket>/<ruta-del-objeto> <archivo-local>
```

**Descargar una carpeta completa:**
```bash
aws s3 cp s3://<nombre-del-bucket>/<ruta-del-objeto> <carpeta-local> --recursive
```

### 4.6 Sincronizar directorios con S3

Para sincronizar un directorio local con un bucket de S3, asegurando que solo se transfieran archivos nuevos o modificados:
```bash
aws s3 sync <directorio-local> s3://<nombre-del-bucket>/<ruta-del-objeto>
```
Para más detalles sobre el comando `sync`, consulta la [documentación oficial](https://docs.aws.amazon.com/cli/latest/reference/s3/sync.html).


