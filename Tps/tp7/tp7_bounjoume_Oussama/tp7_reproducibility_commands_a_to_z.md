# TP7 · A-to-Z Commands for Full Reproducibility

Test repository used for CI/CD & GHCR: `https://github.com/FiddelMyStick/MaintainAI_CI-DI` (`ghcr.io/fiddelmystick/maintai:v0.5.0` and `ghcr.io/fiddelmystick/maintai:v0.5.1`).

---

## 1. VM Setup (`archer`) & Virtual Environment

```bash
sudo apt update && sudo apt install -y git
git --version
git config --global user.name "FiddelMyStick"
git config --global user.email "bounjoum.noujoum@gmail.com"

mkdir -p ~/Desktop/tp7_work
cd ~/Desktop/tp7_work/TP7

python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install setuptools
pip install -e . --no-build-isolation --no-deps

python -m maintai.dataset
python -m maintai.train
cp .env.example .env
# Edit .env to set MAINTAI_API_KEY (replace default placeholder)
python -m pytest
```

---

## 2. Sprint 1 & Sprint 2 Implementation + Checks

1. Place `.github/workflows/ci.yml` at the **repository root** with `defaults.run.working-directory: TP/TP7`, `jobs.image.needs: test`, `permissions: { contents: read, packages: write }`, and `if: startsWith(github.ref, 'refs/tags/v')` on `docker push`.
2. In `maintai/api/main.py`:
   - Time requests in `log_requests` with `time.perf_counter()`, call `stats.record(response.status_code, ms)`, and log with `logger.info("%s %s %d %.1f ms", request.method, request.url.path, response.status_code, ms)`.
   - In `predict`, call `log_prediction(get_settings().predictions_log, reading.model_dump(), result)`.
3. In `maintai/drift.py`:
   - Implement `mean_shift(reference, current)` returning `0.0` when `reference.std() == 0` and `abs(current.mean() - reference.mean()) / reference.std()` otherwise.

```bash
cd ~/Desktop/tp7_work/TP7
source .venv/bin/activate
ruff check --fix maintai tests ui
ruff check maintai tests ui
python -m pytest
```

---

## 3. Local Compose & Monitoring Verification

```bash
cd ~/Desktop/tp7_work/TP7
source .venv/bin/activate
source .env

docker compose up -d --build
python -m maintai.simulate --key "$MAINTAI_API_KEY"
python -m maintai.drift
python -m maintai.simulate --key "$MAINTAI_API_KEY" --hotter 15 --seed 2
python -m maintai.drift; echo "exit=$?"
curl -s http://localhost:8000/stats; echo ""
docker compose logs --tail=10 api
```

---

## 4. Test Repository Push, CI/CD & GHCR Tags

```bash
mkdir -p ~/Desktop/tp7_ci_test/TP
cp -r ~/Desktop/tp7_work/TP7 ~/Desktop/tp7_ci_test/TP/TP7
rm -rf ~/Desktop/tp7_ci_test/TP/TP7/.venv \
       ~/Desktop/tp7_ci_test/TP/TP7/models \
       ~/Desktop/tp7_ci_test/TP/TP7/logs \
       ~/Desktop/tp7_ci_test/TP/TP7/mlflow.db \
       ~/Desktop/tp7_ci_test/TP/TP7/mlruns \
       ~/Desktop/tp7_ci_test/TP/TP7/__pycache__ \
       ~/Desktop/tp7_ci_test/TP/TP7/.pytest_cache \
       ~/Desktop/tp7_ci_test/TP/TP7/.ruff_cache \
       ~/Desktop/tp7_ci_test/TP/TP7/data/*.csv

mkdir -p ~/Desktop/tp7_ci_test/.github/workflows
cp ~/Desktop/tp7_work/TP7/.github/workflows/ci.yml ~/Desktop/tp7_ci_test/.github/workflows/ci.yml

cd ~/Desktop/tp7_ci_test
rm -rf TP/TP7/TP7
git init -b main
git add -A
git commit -m "TP7: CI workflow and monitoring implementation"
git remote add origin https://github.com/FiddelMyStick/MaintainAI_CI-DI.git
git branch -M main
git push -u origin main

git tag -f v0.5.0
git push -f origin v0.5.0

git tag v0.5.1
git push origin v0.5.1
```

On GitHub (`https://github.com/FiddelMyStick/MaintainAI_CI-DI`):
- Ensure workflow permissions allow package writes (`Settings -> Actions -> General -> Workflow permissions`).
- Make `maintai` package versions (`v0.5.0`, `v0.5.1`) **Public** under **Packages**.
- Download the `maintai-modele` artifact from the green Actions run.

---

## 5. Deployment (`~/Desktop/maintai-prod`), Drift, Update & Rollback

```bash
mkdir -p ~/Desktop/maintai-prod
# Move/place maintai-modele.zip into ~/Desktop/maintai-prod
cd ~/Desktop/maintai-prod
unzip maintai-modele.zip

cp ~/Desktop/tp7_work/TP7/deploy/compose.yaml ~/Desktop/maintai-prod/compose.yaml
cp ~/Desktop/tp7_work/TP7/deploy/.env.example ~/Desktop/maintai-prod/.env.example
cp ~/Desktop/maintai-prod/.env.example ~/Desktop/maintai-prod/.env
# Set MAINTAI_IMAGE=ghcr.io/fiddelmystick/maintai:v0.5.0 and MAINTAI_API_KEY in .env

docker compose up -d
docker compose ps
curl -s http://localhost:8000/health; echo ""

cd ~/Desktop/tp7_work/TP7
source .venv/bin/activate
source .env
python -m maintai.simulate --url http://localhost:8000 --key "$MAINTAI_API_KEY" --hotter 15

cd ~/Desktop/maintai-prod
docker compose exec api python -m maintai.drift; echo "exit=$?"
docker compose logs --tail=10 api

# Update to v0.5.1 (update MAINTAI_IMAGE in .env to ghcr.io/fiddelmystick/maintai:v0.5.1)
time docker compose up -d
curl -s http://localhost:8000/openapi.json | grep -o '"version":"[^"]*"'

# Rollback to v0.5.0 (update MAINTAI_IMAGE in .env back to ghcr.io/fiddelmystick/maintai:v0.5.0)
time docker compose up -d
curl -s http://localhost:8000/openapi.json | grep -o '"version":"[^"]*"'

# Clean up and stop deployment containers
rm -f 'maintai-modele (1).zip'
docker compose down
```