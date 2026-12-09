# Triton Inference

[![Python](https://img.shields.io/badge/Python-3.13-blue.svg?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.163+-009688.svg?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Triton](https://img.shields.io/badge/Triton-24.06-76B900.svg?style=for-the-badge&logo=nvidia&logoColor=white)](https://github.com/triton-inference-server/server)
[![vLLM](https://img.shields.io/badge/vLLM-0.5.3-orange.svg?style=for-the-badge)](https://docs.vllm.ai/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.67+-FF4B4B.svg?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791.svg?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Nginx](https://img.shields.io/badge/Nginx-1.27-009639.svg?style=for-the-badge&logo=nginx&logoColor=white)](https://nginx.org/)
[![Docker](https://img.shields.io/badge/Docker-24.0+-2496ED.svg?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)

Полноценный, изолированный сервис для локального инференса: классификация изображений и чат с языковой моделью.

---

## Требования к железу (Hardware Requirements)

> **ВНИМАНИЕ:** Для работы этого проекта **обязательна видеокарта NVIDIA** с поддержкой CUDA.
>
> В конфигурации две модели на одной карте: `Qwen/Qwen2.5-1.5B-Instruct` и MobileNet v3 Large. Qwen забирает **70% видеопамяти (VRAM)** под веса и KV-cache (`gpu_memory_utilization: 0.7`, `max_model_len: 4096`). На **8 ГБ VRAM** обе модели помещаются.
>
> На системе должен быть установлен [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html) для проброса GPU в Docker.

---

## Архитектура проекта

Проект построен по принципу **единой точки входа (Reverse Proxy)**. Наружу опубликован только Nginx, и только на `127.0.0.1:80`. Все остальные сервисы изолированы в приватной Docker-сети.

1. **Nginx** принимает `http://localhost` и отдает это Streamlit.
2. **Streamlit** показывает вход, регистрацию, вкладку классификации и вкладку чата.
3. **FastAPI** проверяет JWT, готовит картинку и промпт и ходит в Triton.
4. **Triton** считает обе модели: MobileNet через ONNX Runtime, Qwen через backend vLLM.
5. **PostgreSQL** хранит пользователей и refresh-токены.
6. **Prometheus и Grafana** снимают метрики приложения, Triton, хоста и GPU внутри сети.

---

## Стек технологий

* **Backend:** Python 3.13, FastAPI, Async SQLAlchemy, Alembic, httpx, Pydantic.
* **Inference:** NVIDIA Triton Inference Server 24.06, vLLM 0.5.3, ONNX Runtime.
* **Frontend:** Streamlit.
* **Database:** PostgreSQL 16 + pgAdmin.
* **Metrics:** Prometheus, Grafana, node-exporter, DCGM Exporter.
* **Infrastructure:** Docker, Docker Compose, Nginx.
* **Package Manager:** uv.

---

## Переменные окружения (.env)

Перед запуском скопируйте шаблон `.env.example` в `.env` и заполните значения:
```bash
cp .env.example .env
```

### Настройка моделей и GPU:
* `TRITON_BASE_URL` — адрес Triton внутри сети. Оставьте `http://triton:8000`.
* `HF_TOKEN` — токен Hugging Face. Для `Qwen/Qwen2.5-1.5B-Instruct` обычно пустой.
* Модель Qwen, доля видеопамяти и длина контекста задаются в `model_repository/qwen2.5-1.5b/1/model.json`, а не в `.env`. По умолчанию это `Qwen/Qwen2.5-1.5B-Instruct`, `gpu_memory_utilization` `0.7` и `max_model_len` `4096`.
* Веса Qwen скачиваются при первом старте Triton. Файл MobileNet кладется в `model_repository/mobilenet-v3-large/1/model.onnx`.

### Настройка базы данных:
* `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` — креды для базы.
* `POSTGRES_HOST` — имя сервиса в Docker. В Compose для приложения подставляется `postgres`.
* `POSTGRES_PORT` — порт БД. Оставьте `5432`.
* `SECRET_KEY`, `ALGORITHM` — подпись JWT. `ALGORITHM` оставьте `HS256`.

### Настройка pgAdmin (Веб-интерфейс для БД):
* `PGADMIN_DEFAULT_EMAIL`, `PGADMIN_DEFAULT_PASSWORD` — логин и пароль для входа в pgAdmin.
* `PGADMIN_LISTEN_PORT` — порт pgAdmin внутри контейнера. Оставьте `5050`.

### Настройка фронтенда:
* `BACKEND_URL` — адрес API для фронтенда. Оставьте `http://app:8081`.

### Настройка метрик:
* `GF_SECURITY_ADMIN_PASSWORD` — пароль Grafana. Логин по умолчанию `admin`.

## Быстрый старт
### 1. Клонируйте репозиторий
```bash
git clone https://github.com/N1k1f0rM/triton_inference.git
cd triton_inference
cp .env.example .env
```

### 2. Положите модели в репозиторий Triton
Каталоги версий моделей в git не входят. Без них Triton не станет ready, и приложение будет ждать его healthcheck.

```bash
mkdir -p model_repository/qwen2.5-1.5b/1 model_repository/mobilenet-v3-large/1

cat > model_repository/qwen2.5-1.5b/1/model.json <<'EOF'
{
  "model": "Qwen/Qwen2.5-1.5B-Instruct",
  "gpu_memory_utilization": 0.7,
  "max_model_len": 4096
}
EOF
```

MobileNet v3 Large экспортируется блокнотом `onnx_converter/onnx.ipynb` (вход `image_tensor`, выход `class_logits`, тензор `1x3x224x224`). Готовый файл положите сюда:

```bash
cp mbn3l.onnx model_repository/mobilenet-v3-large/1/model.onnx
```

### 3. Запустите стек
```bash
docker compose up -d --build
```

Миграции применяются сами при старте приложения. Первый запуск долгий: Triton скачивает Qwen, healthcheck дает на это до нескольких минут. Интерфейс: [http://localhost](http://localhost).

### Опционально: открыть Grafana, Prometheus, API и pgAdmin

В обычном запуске этих портов на хосте нет. Файл `docker-compose.dev.yml` в репозиторий не входит. Создайте его рядом с `docker-compose.yaml`:

```yaml
services:
  grafana:
    ports:
      - "127.0.0.1:13000:3000"
  prometheus:
    ports:
      - "127.0.0.1:19090:9090"
  app:
    ports:
      - "127.0.0.1:8081:8081"
  pgadmin:
    ports:
      - "127.0.0.1:5050:5050"
```

```bash
docker compose -f docker-compose.yaml -f docker-compose.dev.yml up -d
```

* Grafana: `http://127.0.0.1:13000`
* Prometheus: `http://127.0.0.1:19090`
* API: `http://127.0.0.1:8081`
* pgAdmin: `http://127.0.0.1:5050`
