# Deployment Guide

## Prerequisites

### 1. Azure CLI login
```bash
az login
az account set --subscription "<your-subscription-id>"
az account show  # verify correct subscription is active
```

### 2. Register Azure Resource Providers
Azure subscriptions require explicit registration for each service namespace before resources can be created. This is a one-time step per subscription.

```bash
az provider register --namespace Microsoft.Storage          # Blob Storage, Storage Accounts
az provider register --namespace Microsoft.App              # Container Apps
az provider register --namespace Microsoft.CognitiveServices # Azure OpenAI
az provider register --namespace Microsoft.ContainerRegistry # ACR
az provider register --namespace Microsoft.Search           # Azure AI Search
az provider register --namespace Microsoft.KeyVault         # Key Vault
az provider register --namespace Microsoft.OperationalInsights # Log Analytics
```

Wait for registration to complete (1–2 minutes each):
```bash
az provider show --namespace Microsoft.Search --query "registrationState" -o tsv
# Repeat for each namespace until all show "Registered"
```

**Why this matters:** If a provider is not registered, `terraform apply` or `az` commands will return `SubscriptionNotFound` or `MissingSubscriptionRegistration` errors even when the subscription ID is correct. Every new Azure subscription starts with most providers unregistered.

**Check all at once:**
```bash
for ns in Microsoft.Storage Microsoft.App Microsoft.CognitiveServices \
          Microsoft.ContainerRegistry Microsoft.Search Microsoft.KeyVault \
          Microsoft.OperationalInsights; do
  state=$(az provider show --namespace $ns --query "registrationState" -o tsv 2>/dev/null)
  echo "$ns: $state"
done
```

---

## Step 1 — Create Terraform Remote State Storage

Terraform needs a storage backend before `terraform init` can run. This must be created manually — it cannot be managed by Terraform itself (chicken-and-egg).

```bash
# Create resource group for all TF state (shared across projects)
az group create --name rg-tf-state --location centralus

# Create storage account for this project
az storage account create \
  --name sttfstatecyberrisk \
  --resource-group rg-tf-state \
  --location centralus \
  --sku Standard_LRS

# Create container
az storage container create \
  --name tfstate \
  --account-name sttfstatecyberrisk
```

**Why remote state:** Local `terraform.tfstate` is tied to one machine. Remote state in Azure Blob Storage is shared, locked during applies (prevents concurrent changes), and never lost if your laptop dies.

---

## Step 2 — Provision Azure Infrastructure

```bash
cd terraform
terraform init      # downloads azurerm provider, connects to remote state
terraform plan      # shows what will be created — review before applying
terraform apply     # creates all Azure resources
```

Resources created by Terraform:
- Azure OpenAI (GPT-4o deployment)
- Azure Blob Storage (model artifacts)
- Azure Key Vault (secrets)
- Azure Container Registry (Docker images)
- Azure Container Apps (FastAPI hosting)
- Log Analytics Workspace (container logs)

---

## Step 3 — Train and Push Model

```bash
# Install dependencies
pip install -r requirements.txt

# Download training data
kaggle datasets download -d jayjoshi37/enterprise-cloud-data-breach-risk-prediction \
  --unzip -p data/

# Train model
python3 -m training.train

# Verify model artifacts exist
ls models/   # should show model.pkl, scaler.pkl, metadata.json
```

---

## Step 4 — Build and Push Docker Image

```bash
ACR_NAME=acrCyberRisk
ACR_SERVER=$ACR_NAME.azurecr.io

# Login to ACR
az acr login --name $ACR_NAME

# Build and push
docker build -t $ACR_SERVER/cyber-risk:latest .
docker push $ACR_SERVER/cyber-risk:latest
```

---

## Step 5 — Verify Deployment

```bash
# Get the Container App URL
URL=$(az containerapp show \
  --name ca-cyber-risk \
  --resource-group rg-cyber-risk \
  --query "properties.configuration.ingress.fqdn" -o tsv)

echo "API URL: https://$URL"

# Health check
curl https://$URL/health

# Model info
curl https://$URL/model/info
```

---

## CI/CD (GitHub Actions)

After the one-time setup above, all subsequent deployments are automated:

```
git push main
    ↓
GitHub Actions: lint → pip-audit → train model → docker build → push to ACR → deploy
    ↓
Container App updated with new revision
    ↓
/health check verifies deployment
```

**GitHub Secrets required:**
| Secret | How to get |
|---|---|
| `AZURE_CREDENTIALS` | `az ad sp create-for-rbac --name "github-actions" --role Contributor --scopes /subscriptions/<id> --sdk-auth` |
| `KAGGLE_USERNAME` | From kaggle.com → Settings → API |
| `KAGGLE_KEY` | From `~/.kaggle/kaggle.json` |

---

## Troubleshooting

| Error | Cause | Fix |
|---|---|---|
| `SubscriptionNotFound` | Stale auth token or wrong subscription active | `az logout && az login && az account set --subscription <id>` |
| `MissingSubscriptionRegistration` | Resource provider not registered | `az provider register --namespace <namespace>` |
| `StorageAccountNotFound` during `terraform init` | Remote state storage not created yet | Run Step 1 first |
| `ImageNotFound` in Container App | Docker image not pushed to ACR | Run Step 4 before `terraform apply` |
| Model not found on `/score` | `models/` not included in Docker image | Run `python3 -m training.train` before `docker build` |
