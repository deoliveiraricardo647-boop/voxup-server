# Deploy VoxUp Server no Google Cloud Run

### 1. Preparação Local
- Instale o [Google Cloud SDK](https://cloud.google.com/sdk/docs/install).
- `gcloud auth login`
- `gcloud config set project [ID-DO-SEU-PROJETO]`

### 2. Criar Bucket no GCS
- Vá no console do Google Cloud -> Storage.
- Crie um bucket (ex: `voxup-audio-storage`).
- Deixe o acesso público (opcional para teste) ou configure permissões da Service Account do Cloud Run.

### 3. Deploy no Cloud Run
Substitua `BUCKET_NAME` pelo nome que você criou:

```bash
gcloud run deploy voxup-api \
  --source . \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars STORAGE_MODE=gcs,BUCKET_NAME=voxup-audio-storage
```

### 4. Variáveis de Ambiente
No Cloud Run, você pode alterar:
- `STORAGE_MODE`: `local` ou `gcs`.
- `BUCKET_NAME`: nome do bucket.

### 5. Teste Local
```bash
npm install
STORAGE_MODE=local npm start
```
Acesse `http://localhost:8080/health`.
