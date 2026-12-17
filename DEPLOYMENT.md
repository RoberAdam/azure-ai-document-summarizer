# Deployment guide (Azure Container Apps)

Run the commands in **Azure Cloud Shell (Bash)**: portal.azure.com, the `>_` icon, choose Bash.
It already has `az` and `git`. Replace the values in `< >`. Names marked *unique* must be globally unique.

## 0. Prerequisites
- An Azure subscription (student credit is fine) and a GitHub account.
- This repository on GitHub (private is fine).

## 1. Variables and resource group
```bash
RG=rg-docsum
LOC=swedencentral
DI=di-docsum-<unique>          # Document Intelligence name (also its sub-domain)
ACR=acrdocsum<unique>          # lowercase letters and digits only
ENVN=cae-docsum
APP=ai-doc

az login
az account set --subscription "<subscription name or id>"
az group create -n $RG -l $LOC
az provider register --namespace Microsoft.App
az provider register --namespace Microsoft.OperationalInsights
az extension add --name containerapp --upgrade
```

## 2. Microsoft Foundry project and chat model (portal)
1. Open https://ai.azure.com and sign in. Create a **project** in region **Sweden Central**, resource group `rg-docsum`.
2. In the project: **Models + endpoints → Deploy model**, pick a chat model available to you (for example a GPT model).
   Note the **deployment name** (this is `MODEL_DEPLOYMENT`).
3. On the project overview copy the **Project endpoint**
   (looks like `https://<resource>.services.ai.azure.com/api/projects/<project>`). This is `PROJECT_ENDPOINT`.

> The portal changes often. If a button is named differently, look for "Deploy a base model" or "Models + endpoints".

## 3. Document Intelligence (free tier)
```bash
az cognitiveservices account create -n $DI -g $RG -l $LOC \
  --kind FormRecognizer --sku F0 --custom-domain $DI --yes
DI_ENDPOINT=$(az cognitiveservices account show -n $DI -g $RG --query properties.endpoint -o tsv)
DI_KEY=$(az cognitiveservices account keys list -n $DI -g $RG --query key1 -o tsv)
echo $DI_ENDPOINT
```
If F0 is already used in your subscription, use `--sku S0` (billed per page; first pages are not free).

## 4. Registry, environment and first deployment
```bash
az acr create -n $ACR -g $RG --sku Basic -l $LOC --admin-enabled true
az containerapp env create -n $ENVN -g $RG -l $LOC

# build the image inside Azure from the repository root
git clone https://github.com/<you>/<repo>.git && cd <repo>
az acr build -r $ACR -t docsum:v1 .

az containerapp create -n $APP -g $RG --environment $ENVN \
  --image $ACR.azurecr.io/docsum:v1 \
  --registry-server $ACR.azurecr.io \
  --registry-username $(az acr credential show -n $ACR --query username -o tsv) \
  --registry-password $(az acr credential show -n $ACR --query "passwords[0].value" -o tsv) \
  --target-port 8000 --ingress external --min-replicas 0 --max-replicas 1 \
  --secrets di-key=$DI_KEY \
  --env-vars ENV=azure \
             PROJECT_ENDPOINT="<project endpoint>" \
             MODEL_DEPLOYMENT="<deployment name>" \
             DOCUMENTINTELLIGENCE_ENDPOINT=$DI_ENDPOINT \
             DOCUMENTINTELLIGENCE_API_KEY=secretref:di-key
```

## 5. Let the app call the model without a key (managed identity)
```bash
az containerapp identity assign -n $APP -g $RG --system-assigned
PRINCIPAL=$(az containerapp show -n $APP -g $RG --query identity.principalId -o tsv)
```
In the portal: open the **Foundry resource** (the Azure AI Foundry/AI Services resource of your project)
→ **Access control (IAM)** → **Add role assignment** → role **Azure AI User** → assign to
**Managed identity** → select the Container App `ai-doc`. Wait 1-2 minutes.

Optional (no Document Intelligence key at all): give the same identity the **Cognitive Services User**
role on the Document Intelligence resource, then remove `DOCUMENTINTELLIGENCE_API_KEY` from the app.

## 6. Open and test
```bash
az containerapp show -n $APP -g $RG --query properties.configuration.ingress.fqdn -o tsv
```
Open `https://<that address>`, upload `data/samples/order.txt`, click **Analyze document**.
If you see an authorization error, the role from step 5 has not propagated yet or is on the wrong resource.
Logs: `az containerapp logs show -n $APP -g $RG --follow`.

## 7. Automatic deployment from GitHub (optional)
```bash
SUB=$(az account show --query id -o tsv)
az ad sp create-for-rbac --name sp-docsum-gh --role contributor \
  --scopes /subscriptions/$SUB/resourceGroups/$RG --sdk-auth
```
In the GitHub repo: **Settings → Secrets and variables → Actions**
- Secret `AZURE_CREDENTIALS` = the JSON printed above.
- Variables `CONTAINER_APP_NAME=ai-doc`, `RESOURCE_GROUP=rg-docsum`, `ACR_NAME=<your ACR>`.

Every push to `main` now runs the tests, builds the image in ACR and updates the app.
(If `--sdk-auth` is rejected in your tenant, use the OIDC setup from the `azure/login` documentation.)

## 8. Cost control
- `--min-replicas 0` lets the app scale to zero when nobody uses it.
- Output is capped by `MAX_OUTPUT_TOKENS`. Document Intelligence F0 is free up to 500 pages per month.
- Create a **Budget** with an e-mail alert (Cost Management → Budgets).
- When you are done: `az group delete -n rg-docsum --yes --no-wait` (deletes everything created here;
  the Foundry project is deleted too if it lives in this group).
