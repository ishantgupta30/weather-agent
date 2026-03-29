#!/bin/bash
# ═══════════════════════════════════════════════════════════════════
#  deploy.sh — Build & Deploy Weather Intelligence Agent to Cloud Run
# ═══════════════════════════════════════════════════════════════════
set -euo pipefail

# ── Configuration (edit these) ────────────────────────────────────
PROJECT_ID="${GCP_PROJECT_ID:-weather-agent-491707}"
REGION="${GCP_REGION:-us-central1}"
SERVICE_NAME="weather-intelligence-agent"
REPO_NAME="weather-agent-repo"
IMAGE_TAG="latest"

# ── Derived values ────────────────────────────────────────────────
AR_REPO="${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPO_NAME}"
IMAGE_URI="${AR_REPO}/${SERVICE_NAME}:${IMAGE_TAG}"

echo "════════════════════════════════════════════"
echo " Weather Intelligence Agent — Cloud Run Deploy"
echo "════════════════════════════════════════════"
echo "Project : ${PROJECT_ID}"
echo "Region  : ${REGION}"
echo "Service : ${SERVICE_NAME}"
echo "Image   : ${IMAGE_URI}"
echo "════════════════════════════════════════════"

# ── 1. Authenticate & set project ────────────────────────────────
echo ""
echo "▶ Step 1/5: Setting GCP project …"
gcloud config set project "${PROJECT_ID}"

# ── 2. Enable required APIs ───────────────────────────────────────
echo ""
echo "▶ Step 2/5: Enabling APIs …"
gcloud services enable \
  run.googleapis.com \
  artifactregistry.googleapis.com \
  cloudbuild.googleapis.com \
  --quiet

# ── 3. Create Artifact Registry repository ────────────────────────
echo ""
echo "▶ Step 3/5: Creating Artifact Registry repo (if not exists) …"
gcloud artifacts repositories describe "${REPO_NAME}" \
  --location="${REGION}" &>/dev/null \
|| gcloud artifacts repositories create "${REPO_NAME}" \
     --repository-format=docker \
     --location="${REGION}" \
     --description="Weather Agent Docker images"

# ── 4. Build & push image ─────────────────────────────────────────
echo ""
echo "▶ Step 4/5: Building & pushing Docker image …"
gcloud auth configure-docker "${REGION}-docker.pkg.dev" --quiet

docker build -t "${IMAGE_URI}" .
docker push "${IMAGE_URI}"

# ── 5. Deploy to Cloud Run ────────────────────────────────────────
echo ""
echo "▶ Step 5/5: Deploying to Cloud Run …"
gcloud run deploy "${SERVICE_NAME}" \
  --image="${IMAGE_URI}" \
  --region="${REGION}" \
  --platform=managed \
  --allow-unauthenticated \
  --memory=512Mi \
  --cpu=1 \
  --min-instances=0 \
  --max-instances=10 \
  --port=8080 \
  --timeout=60 \
  --set-env-vars="AGENT_MODEL=gemini-2.0-flash" \
  --quiet

# ── Get service URL ───────────────────────────────────────────────
SERVICE_URL=$(gcloud run services describe "${SERVICE_NAME}" \
  --region="${REGION}" \
  --format="value(status.url)")

echo ""
echo "════════════════════════════════════════════"
echo " ✅ Deployment complete!"
echo "════════════════════════════════════════════"
echo " Service URL : ${SERVICE_URL}"
echo " Health     : ${SERVICE_URL}/health"
echo " Chat UI    : ${SERVICE_URL}/"
echo " API Docs   : ${SERVICE_URL}/docs"
echo " Agent Info : ${SERVICE_URL}/info"
echo "════════════════════════════════════════════"
echo ""
echo "Test it:"
echo "  curl -X POST ${SERVICE_URL}/chat \\"
echo "    -H 'Content-Type: application/json' \\"
echo "    -d '{\"message\": \"What is the weather in London?\"}'"
