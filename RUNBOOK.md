# Azure Container Demo — Complete Runbook
## No Kubernetes (Phase 1)

---

## 📁 Project Structure

```
azure-containers/
├── container-sum/          # Sum web app (port 5000)
│   ├── app.py
│   ├── requirements.txt
│   └── Dockerfile
├── container-colors/          # Colors web app (port 5001)
│   ├── app.py
│   ├── requirements.txt
│   └── Dockerfile
├── container-api_pg/          # DB API layer over PostgreSQL (port 6000)
│   ├── app.py
│   ├── requirements.txt
│   └── Dockerfile
├── docker-compose.yml    # Local development
├── .github/
│   └── workflows/
│       └── build-push.yml   # CI: build + push to GHCR
└── RUNBOOK.md
```

---

## 🏁 STEP 1 — Local Development

```bash
# Run everything locally with Docker Compose
docker compose up --build

# Verify services
curl http://192.168.1.76:5000/health   # Container sum
curl http://192.168.1.76:5001/health   # Container colors
curl http://192.168.1.76:6000/health   # Container api-pg
curl http://192.168.1.76:6000/colors   # List colors (should return Black + White)

# Tear down
docker compose down -v
```

---

## 🐙 STEP 2 — GitHub Repository Setup

> Replace YOUR_GITHUB_USERNAME and YOUR_REPO_NAME throughout.

```bash
# 1. Install GitHub CLI if not already installed
#    https://cli.github.com/
#    or
#    sudo apt install gh 

# 2. Authenticate
gh auth login

# 3. Navigate to the project folder
cd azure-containers

# 4. Initialize git
git init
git add .
git commit -m "feat: initial project setup — containers A, B, C"

# 5. Create the GitHub repo (public or private)
gh repo create YOUR_GITHUB_USERNAME/azure-container-demo \
  --private \
  --source=. \
  --remote=origin \
  --push

# -- OR if repo already exists on GitHub --
git remote add origin https://github.com/YOUR_GITHUB_USERNAME/azure-container-demo.git
git branch -M main
git push -u origin main
```

---

## 📦 STEP 3 — GitHub Actions builds & pushes to GHCR

The workflow at `.github/workflows/build-push.yml` runs automatically on every
push to `main`. It:
- Builds `container-a`, `container-b`, `container-c` in parallel
- Pushes to `ghcr.io/YOUR_GITHUB_USERNAME/container-{a,b,c}:latest`

**No secrets to configure** — it uses `GITHUB_TOKEN` automatically.

After the first push, images are available at:
```
ghcr.io/YOUR_GITHUB_USERNAME/container-a:latest
ghcr.io/YOUR_GITHUB_USERNAME/container-b:latest
ghcr.io/YOUR_GITHUB_USERNAME/container-c:latest
```

Make images public (optional, easier for Azure to pull):
```bash
gh api \
  --method PATCH \
  -H "Accept: application/vnd.github+json" \
  /user/packages/container/container-a \
  -f visibility=public

gh api \
  --method PATCH \
  -H "Accept: application/vnd.github+json" \
  /user/packages/container/container-b \
  -f visibility=public

gh api \
  --method PATCH \
  -H "Accept: application/vnd.github+json" \
  /user/packages/container/container-c \
  -f visibility=public
```

---

## ☁️ STEP 4 — Azure: Login & Initial Setup

```bash
# Install Azure CLI if needed:
# https://learn.microsoft.com/en-us/cli/azure/install-azure-cli

# Login
az login

# (Optional) Select the right subscription
az account list --output table
az account set --subscription "YOUR_SUBSCRIPTION_ID"

# Set variables (adjust as needed)
RESOURCE_GROUP="rg-container-demo"
LOCATION="westeurope"       # or "northeurope", "eastus", etc.
POSTGRES_SERVER="psql-colors-demo"
POSTGRES_ADMIN="colorsadmin"
POSTGRES_PASS="Str0ngP@ss!2025"     # change this
POSTGRES_DB="colorsdb"
POSTGRES_USER="colorsuser"
POSTGRES_USER_PASS="C0l0rUs3r!2025" # change this

GITHUB_USER="YOUR_GITHUB_USERNAME"

# Create Resource Group
az group create \
  --name $RESOURCE_GROUP \
  --location $LOCATION
```

---

## 🗄️ STEP 5 — Azure Database for PostgreSQL (Flexible Server)

```bash
# Create Flexible Server (cheapest dev tier)
az postgres flexible-server create \
  --resource-group $RESOURCE_GROUP \
  --name $POSTGRES_SERVER \
  --location $LOCATION \
  --admin-user $POSTGRES_ADMIN \
  --admin-password $POSTGRES_PASS \
  --sku-name Standard_B1ms \
  --tier Burstable \
  --storage-size 32 \
  --version 16 \
  --public-access 0.0.0.0  # opens to Azure services; tighten in production

# Create the database
az postgres flexible-server db create \
  --resource-group $RESOURCE_GROUP \
  --server-name $POSTGRES_SERVER \
  --database-name $POSTGRES_DB

# Create app-specific user (connect with psql or Azure Data Studio)
# Get the FQDN first
POSTGRES_HOST=$(az postgres flexible-server show \
  --resource-group $RESOURCE_GROUP \
  --name $POSTGRES_SERVER \
  --query fullyQualifiedDomainName \
  --output tsv)

echo "Postgres host: $POSTGRES_HOST"

# Connect and create app user (run interactively)
psql "host=$POSTGRES_HOST port=5432 dbname=$POSTGRES_DB \
      user=$POSTGRES_ADMIN password=$POSTGRES_PASS sslmode=require" \
  -c "CREATE USER $POSTGRES_USER WITH PASSWORD '$POSTGRES_USER_PASS';
      GRANT ALL PRIVILEGES ON DATABASE $POSTGRES_DB TO $POSTGRES_USER;
      GRANT ALL ON SCHEMA public TO $POSTGRES_USER;"
```

---

## 📦 STEP 6 — Azure Container Apps Environment

Azure Container Apps is the simplest way to run containers without k8s.

```bash
# Add Container Apps extension
az extension add --name containerapp --upgrade

# Register providers (only needed once per subscription)
az provider register --namespace Microsoft.App
az provider register --namespace Microsoft.OperationalInsights

# Create Log Analytics workspace
az monitor log-analytics workspace create \
  --resource-group $RESOURCE_GROUP \
  --workspace-name law-container-demo

LOG_WORKSPACE_ID=$(az monitor log-analytics workspace show \
  --resource-group $RESOURCE_GROUP \
  --workspace-name law-container-demo \
  --query customerId --output tsv)

LOG_WORKSPACE_KEY=$(az monitor log-analytics workspace get-shared-keys \
  --resource-group $RESOURCE_GROUP \
  --workspace-name law-container-demo \
  --query primarySharedKey --output tsv)

# Create Container Apps Environment
az containerapp env create \
  --name env-container-demo \
  --resource-group $RESOURCE_GROUP \
  --location $LOCATION \
  --logs-workspace-id $LOG_WORKSPACE_ID \
  --logs-workspace-key $LOG_WORKSPACE_KEY
```

---

## 🔐 STEP 7 — GHCR Credentials in Azure

If your GHCR packages are **public**, skip this step.

If **private**, create a GitHub Personal Access Token (PAT) with `read:packages`
scope at https://github.com/settings/tokens, then:

```bash
GHCR_TOKEN="ghp_YOUR_PAT_HERE"

# Store as a secret (used in Container App definitions below)
# We pass it directly in the containerapp create commands via --registry-*
```

---

## 🚀 STEP 8 — Deploy Container Apps

### Container C (DB API layer) — internal only

```bash
az containerapp create \
  --name container-c \
  --resource-group $RESOURCE_GROUP \
  --environment env-container-demo \
  --image ghcr.io/$GITHUB_USER/container-c:latest \
  --registry-server ghcr.io \
  --registry-username $GITHUB_USER \
  --registry-password $GHCR_TOKEN \
  --target-port 6000 \
  --ingress internal \
  --min-replicas 1 \
  --max-replicas 3 \
  --cpu 0.25 --memory 0.5Gi \
  --env-vars \
    POSTGRES_HOST=$POSTGRES_HOST \
    POSTGRES_PORT=5432 \
    POSTGRES_DB=$POSTGRES_DB \
    POSTGRES_USER=$POSTGRES_USER \
    "POSTGRES_PASSWORD=secretref:pg-pass"  \
  --secrets "pg-pass=$POSTGRES_USER_PASS"

# Get internal FQDN of container-c (used by container-b)
CONTAINER_C_FQDN=$(az containerapp show \
  --name container-c \
  --resource-group $RESOURCE_GROUP \
  --query properties.configuration.ingress.fqdn \
  --output tsv)

echo "Container C internal URL: https://$CONTAINER_C_FQDN"
```

### Container B (Colors web app) — public

```bash
az containerapp create \
  --name container-b \
  --resource-group $RESOURCE_GROUP \
  --environment env-container-demo \
  --image ghcr.io/$GITHUB_USER/container-b:latest \
  --registry-server ghcr.io \
  --registry-username $GITHUB_USER \
  --registry-password $GHCR_TOKEN \
  --target-port 5001 \
  --ingress external \
  --min-replicas 1 \
  --max-replicas 5 \
  --cpu 0.25 --memory 0.5Gi \
  --env-vars "DB_SERVICE_URL=https://$CONTAINER_C_FQDN"
```

### Container A (Sum web app) — public

```bash
az containerapp create \
  --name container-a \
  --resource-group $RESOURCE_GROUP \
  --environment env-container-demo \
  --image ghcr.io/$GITHUB_USER/container-a:latest \
  --registry-server ghcr.io \
  --registry-username $GITHUB_USER \
  --registry-password $GHCR_TOKEN \
  --target-port 5000 \
  --ingress external \
  --min-replicas 1 \
  --max-replicas 5 \
  --cpu 0.25 --memory 0.5Gi
```

---

## 🔍 STEP 9 — Verify Deployment

```bash
# Get public URLs
az containerapp show \
  --name container-a \
  --resource-group $RESOURCE_GROUP \
  --query properties.configuration.ingress.fqdn \
  --output tsv

az containerapp show \
  --name container-b \
  --resource-group $RESOURCE_GROUP \
  --query properties.configuration.ingress.fqdn \
  --output tsv

# Check logs
az containerapp logs show \
  --name container-a \
  --resource-group $RESOURCE_GROUP \
  --follow

az containerapp logs show \
  --name container-c \
  --resource-group $RESOURCE_GROUP \
  --follow
```

---

## 🔄 STEP 10 — Update Containers (CI/CD flow)

After every `git push` to `main`, GitHub Actions rebuilds and pushes new images.
To deploy the new image to Azure:

```bash
# Force redeploy with latest image
az containerapp update \
  --name container-a \
  --resource-group $RESOURCE_GROUP \
  --image ghcr.io/$GITHUB_USER/container-a:latest

az containerapp update \
  --name container-b \
  --resource-group $RESOURCE_GROUP \
  --image ghcr.io/$GITHUB_USER/container-b:latest

az containerapp update \
  --name container-c \
  --resource-group $RESOURCE_GROUP \
  --image ghcr.io/$GITHUB_USER/container-c:latest
```

> **Tip for next phase**: Use `sha-<commit>` tags (already emitted by the
> GitHub Action) instead of `latest` for immutable, reproducible deployments.
> This will be key for the k8s + multi-environment (dev/tst) phase.

---

## 🧹 Cleanup (when done testing)

```bash
# Delete everything (irreversible)
az group delete --name $RESOURCE_GROUP --yes --no-wait
```

---

## 📐 Architecture Diagram

```
Internet
   │
   ├──── [Container A] container-a.<env>.azurecontainerapps.io
   │         (Sum Web App, port 5000, public ingress)
   │
   └──── [Container B] container-b.<env>.azurecontainerapps.io
             (Colors Web App, port 5001, public ingress)
                  │
                  │  internal HTTPS
                  ▼
         [Container C] container-c (internal ingress only)
             (DB API layer, port 6000)
                  │
                  │  TCP 5432
                  ▼
         [Azure PostgreSQL Flexible Server]
             (managed, outside Container Apps)
```

---

## 🔮 Next Phase Preview — k8s + IaC

The next phase will add:
- **AKS** (Azure Kubernetes Service) manifests (Deployment, Service, Ingress)
- **Bicep or Terraform** to provision dev + tst environments per client/subscription
- **Helm charts** to parameterise environment differences
- **GitHub Environments** with approval gates (dev auto-deploy, tst manual)
