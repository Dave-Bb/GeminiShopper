# Google Cloud Run Deployment - REQUIRED FOR HACKATHON

> **MANDATORY**: This app MUST use Google Cloud Run for the Gemini Live Agent Challenge hackathon.
> The judging criteria requires "robustly hosted backend on Google Cloud" and "visual proof of Cloud deployment".

---

## What Gets Deployed

Your **ADK research agents** are deployed to Google Cloud Run as a FastAPI service.

- Desktop app runs locally (Gemini Live voice + screen capture)
- Research backend runs on Google Cloud Run (ADK agents + google_search)
- Desktop calls Cloud Run via HTTPS when user says "research this"

This satisfies the hackathon requirement for Google Cloud deployment.

---

## Prerequisites

1. **Google Cloud CLI** installed: https://cloud.google.com/sdk/docs/install

2. **Google API Key** (from AI Studio): https://aistudio.google.com/apikey

3. **Google Cloud Project** created:
   ```bash
   gcloud projects create geminishop-hackathon --set-as-default
   gcloud config set project geminishop-hackathon
   ```

4. **Enable billing** on your project (Cloud Run requires it, but free tier covers hackathon usage)

---

## Step 1: Enable Required APIs

```bash
gcloud services enable run.googleapis.com
gcloud services enable artifactregistry.googleapis.com
gcloud services enable aiplatform.googleapis.com
```

---

## Step 2: Set Your API Key

Make sure your `.env` file has your Google API key:

```
GOOGLE_API_KEY=your-actual-api-key-here
```

Or set it as an environment variable:

```bash
# Windows
set GOOGLE_API_KEY=your-actual-api-key-here

# Linux/Mac
export GOOGLE_API_KEY=your-actual-api-key-here
```

---

## Step 3: Deploy to Cloud Run

**EASIEST WAY - Just run:**

```bash
deploy.bat
```

This will:
1. Build a Docker container from `cloud/`
2. Push it to Google Artifact Registry
3. Deploy it to Cloud Run in `us-central1`
4. Give you a public HTTPS URL

**Manual deployment (if deploy.bat doesn't work):**

```bash
cd cloud

gcloud run deploy geminishop-research ^
    --source . ^
    --region us-central1 ^
    --allow-unauthenticated ^
    --memory 1Gi ^
    --timeout 60 ^
    --set-env-vars GOOGLE_API_KEY=%GOOGLE_API_KEY% ^
    --max-instances 10

cd ..
```

---

## Step 4: Save Your Cloud Run URL

After deployment completes, you'll see:

```
Service URL: https://geminishop-research-XXXXXXXXXXX-uc.a.run.app
```

**COPY THIS URL** and add it to your `.env` file:

```
CLOUD_RUN_URL=https://geminishop-research-XXXXXXXXXXX-uc.a.run.app
```

Without this, the desktop app will crash on startup (by design - cloud deployment is mandatory).

---

## Step 5: Test the Deployment

```bash
# Health check
curl https://YOUR-CLOUD-RUN-URL/health

# Should return:
# {"status":"healthy","agent_loaded":true,"api_key_present":true}
```

---

## Step 6: Run the Desktop App

Now that Cloud Run is deployed and `CLOUD_RUN_URL` is set:

```bash
python main.py
```

The app will print:

```
[ADK] Using Google Cloud Run backend: https://geminishop-research-...
```

When you say "research this" in the app, it will call your Cloud Run service.

---

## For the Hackathon Demo

### Show These in Your Video

1. **Google Cloud Console - Cloud Run Service**
   - https://console.cloud.google.com/run
   - Screenshot showing `geminishop-research` service deployed and running
   - Shows region: `us-central1`
   - Shows "Service URL" (publicly accessible)

2. **Architecture Diagram**
   ```
   Desktop App (Local)
   ├─ Gemini Live API (voice + vision)
   └─ HTTPS call ──► Google Cloud Run
                     └─ ADK Research Agents
                        └─ google_search tool
   ```

3. **Live Demo**
   - Open app
   - Say "research this phone"
   - Show Research tab populating with results
   - Mention: "This is calling my Cloud Run backend"

4. **Logs Proof** (optional but impressive)
   ```bash
   gcloud run services logs read geminishop-research --region us-central1 --limit 50
   ```
   Shows real-time requests hitting your Cloud Run service.

---

## Cost

- **Cloud Run**: Free tier includes 2 million requests/month
- **Gemini API**: Usage-based, ~$0.10/1M tokens
- **For hackathon demo**: Should cost $0-$2 total

---

## Troubleshooting

### Desktop app crashes: "CLOUD_RUN_URL environment variable is required"

**Fix**: Add `CLOUD_RUN_URL=https://...` to your `.env` file.

### Cloud Run deploy fails: "Permission denied"

**Fix**:
```bash
gcloud auth login
gcloud config set project geminishop-hackathon
```

### Research fails: "Failed to reach cloud service"

**Fix**:
1. Check service is running: https://console.cloud.google.com/run
2. Test health endpoint: `curl https://YOUR-URL/health`
3. Check API key is set in Cloud Run environment variables

### "No response from agent"

**Fix**: Check Cloud Run logs:
```bash
gcloud run services logs read geminishop-research --region us-central1 --limit 20
```

---

## Updating After Code Changes

If you modify the research agents (`agents/research_agent.py`):

```bash
deploy.bat
```

Cloud Run automatically rebuilds and redeploys. No need to update `CLOUD_RUN_URL`.

---

## Deleting (After Hackathon)

```bash
gcloud run services delete geminishop-research --region us-central1
```

---

**You're ready for the hackathon!** Your app now uses Google Cloud Run, satisfying the judging criteria.
