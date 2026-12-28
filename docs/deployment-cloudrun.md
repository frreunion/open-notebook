# Google Cloud Run 完整版部署指南

本仓库内置了面向 **Google Cloud Run（Gen2）** 的完整单容器部署方案，可将 SurrealDB v2、FastAPI、异步 Worker、Next.js 前端与 `ffmpeg` 托管在个人 Google Cloud 项目中，并通过 **Cloud Storage（GCS）** 与 **Secret Manager** 实现数据持久化与安全密钥托管。

## 包含的部署文件

- [Dockerfile.cloudrun](../Dockerfile.cloudrun)：在官方单容器构建阶段之上包装 Cloud Run 启动入口
- [cloudbuild.cloudrun.yaml](../cloudbuild.cloudrun.yaml)：Cloud Build 两阶段构建脚本，产出镜像并推送至 Artifact Registry
- [scripts/cloudrun-entrypoint.sh](../scripts/cloudrun-entrypoint.sh)：自动挂载 GCS 存储（uploads / podcasts 直写，SurrealDB 与 SQLite 定时及优雅退出时原子备份、冷启动自动恢复）
- [.gcloudignore](../.gcloudignore)：精准排除本地 `.venv`、`node_modules` 与缓存，将源码上传体积压缩至 ~6 MiB

## 前置准备

确认已安装 `gcloud` CLI，且目标 Google Cloud 项目已关联计费账号（完整版需要 Cloud Build、Secret Manager 与 Cloud Run 4GiB 内存配置）。

设置环境变量：

```bash
export PROJECT_ID="<你的-GCP-项目-ID>"
export REGION="asia-south1"          # 可按需改为 asia-east1 / asia-northeast1 等
export BUCKET_NAME="${PROJECT_ID}-open-notebook-data"
export SERVICE_NAME="open-notebook-full"
export IMAGE_URI="${REGION}-docker.pkg.dev/${PROJECT_ID}/open-notebook/open-notebook:latest"
```

## 1. 启用必要 API 并创建存储与镜像仓库

```bash
gcloud services enable \
  run.googleapis.com \
  cloudbuild.googleapis.com \
  artifactregistry.googleapis.com \
  secretmanager.googleapis.com \
  storage.googleapis.com \
  --project="${PROJECT_ID}"

gcloud artifacts repositories create open-notebook \
  --repository-format=docker \
  --location="${REGION}" \
  --project="${PROJECT_ID}"

gcloud storage buckets create "gs://${BUCKET_NAME}" \
  --project="${PROJECT_ID}" \
  --location="${REGION}" \
  --uniform-bucket-level-access
```

## 2. 在 Secret Manager 中创建加密密钥与登录密码

```bash
openssl rand -hex 32 | tr -d '\n' | \
  gcloud secrets create open-notebook-encryption-key \
    --project="${PROJECT_ID}" --data-file=-

openssl rand -base64 18 | tr -d '\n=/+' | \
  gcloud secrets create open-notebook-password \
    --project="${PROJECT_ID}" --data-file=-
```

为 Cloud Run 默认运行时服务账号（`<PROJECT_NUMBER>-compute@developer.gserviceaccount.com`）授予最小必要权限：

- 对 `gs://${BUCKET_NAME}` 授予 `roles/storage.objectAdmin`
- 对上述两个 Secret 授予 `roles/secretmanager.secretAccessor`
- 对 Artifact Registry 仓库授予 `roles/artifactregistry.writer`（用于 Cloud Build 推送镜像）

## 3. 使用 Cloud Build 构建完整版镜像

```bash
gcloud builds submit \
  --project="${PROJECT_ID}" \
  --region="${REGION}" \
  --config="cloudbuild.cloudrun.yaml" \
  --substitutions="_IMAGE_URI=${IMAGE_URI}" \
  .
```

## 4. 部署到 Cloud Run

```bash
gcloud run deploy "${SERVICE_NAME}" \
  --project="${PROJECT_ID}" \
  --region="${REGION}" \
  --image="${IMAGE_URI}" \
  --port=8502 \
  --cpu=2 \
  --memory=4Gi \
  --execution-environment=gen2 \
  --min-instances=0 \
  --max-instances=1 \
  --no-cpu-throttling \
  --timeout=600 \
  --concurrency=80 \
  --allow-unauthenticated \
  --add-volume="name=open-notebook-data,type=cloud-storage,bucket=${BUCKET_NAME}" \
  --add-volume-mount="volume=open-notebook-data,mount-path=/mnt/gcs" \
  --set-secrets="OPEN_NOTEBOOK_ENCRYPTION_KEY=open-notebook-encryption-key:latest,OPEN_NOTEBOOK_PASSWORD=open-notebook-password:latest" \
  --set-env-vars="API_URL=/api,SURREAL_URL=ws://localhost:8000/rpc,SURREAL_USER=root,SURREAL_PASSWORD=root,SURREAL_NAMESPACE=open_notebook,SURREAL_DATABASE=open_notebook,INTERNAL_API_URL=http://localhost:5055,GCS_MOUNT_PATH=/mnt/gcs,BACKUP_INTERVAL_SECONDS=120"
```

> **重要配置说明**：
> - `API_URL=/api` 不可省略：Cloud Run 外部仅开放标准 HTTPS 443 端口，由 Next.js 服务端将 `/api/*` 代理转发至容器内 `http://localhost:5055`。
> - `--max-instances=1` 避免多实例并发写入同一持久化备份文件造成覆盖冲突。
> - `--min-instances=0` 空闲时自动缩容为零以节省费用，同时在退出前触发最终一次原子备份。

## 5. 查看登录密码与绑定自定义域名（可选）

查看登录密码：

```bash
gcloud secrets versions access latest --secret=open-notebook-password --project="${PROJECT_ID}"
```

如需绑定免费 `.cloud.run` 域名：

```bash
gcloud alpha run domain-mappings create \
  --service="${SERVICE_NAME}" \
  --domain="<your-subdomain>.cloud.run" \
  --project="${PROJECT_ID}" \
  --region="${REGION}"
```

返回 [文档总览](index.md) · 查看 [系统架构](architecture.md)。
