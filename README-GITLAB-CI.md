# 🚀 GitLab CI/CD Setup & Testing Guide

This guide explains **how to set up**, **run**, and **verify** your full CI/CD pipeline inside GitLab.
The pipeline includes:

* **Linting** (Ruff, Black, Mypy)
* **Unit Tests + Coverage** (pytest, pytest-cov)
* **Docker Build & Push**
* **Deployment using Docker image**
* **Cached Python environment for faster pipelines**

The configuration lives in:

```
.gitlab-ci.yml
```

---

# 📌 1. Prerequisites

Before using the pipeline, ensure:

### ✔ You have a GitLab repository

Push your project to GitLab:

```bash
git remote add origin git@gitlab.com:USERNAME/REPOSITORY.git
git push -u origin main
```

---

### ✔ GitLab Runner is enabled

Go to:

**GitLab → Your Project → Settings → CI/CD → General Pipelines → Enable Pipelines**

---

### ✔ Variables required:

Go to:

**GitLab → Project → Settings → CI/CD → Variables → Add**

You must add:

| Variable Name          | Description                                 |
| ---------------------- | ------------------------------------------- |
| `CI_REGISTRY_USER`     | Usually your GitLab username                |
| `CI_REGISTRY_PASSWORD` | Personal access token or GitLab CI/CD token |
| `SSH_PRIVATE_KEY`      | Used to deploy to remote server             |
| `DEPLOY_USER`          | SSH user for deployment                     |
| `DEPLOY_HOST`          | Target server hostname/IP                   |

**Set all to “Protected” & “Masked”.**

---

# 📁 2. Repository Structure

A typical FastAPI project structure:

```
project/
│
├── app/
│   ├── routers/
│   ├── services/
│   ├── models/
│   ├── main.py
│   └── ...
│
├── tests/
│   ├── models/
│   ├── routers/
│   ├── services/
│   └── ...
│
├── requirements.txt
├── Dockerfile
└── .gitlab-ci.yml
```

This matches the pipeline’s expectations.

---

# 🔧 3. Local Setup (Before GitLab CI)

Install dependencies locally:

```bash
pip install -r requirements.txt
pip install pytest pytest-cov ruff black mypy
```

---

# 🧪 4. Running Tests Locally (Important!)

Before pushing to GitLab (to avoid pipeline failures):

### ✔ Run unit tests:

```bash
pytest -q
```

### ✔ Run tests with coverage:

```bash
pytest --cov=. --cov-report=term-missing
```

### ✔ Run linting:

```bash
ruff check .
black --check .
mypy .
```

If all of the above pass locally → **pipeline will pass in GitLab**.

---

# 🚀 5. GitLab CI/CD Pipeline Overview

Once you push your code, GitLab runs the jobs defined in:

`.gitlab-ci.yml`

### Pipeline Stages (in order):

| Stage      | What it does                                   |
| ---------- | ---------------------------------------------- |
| **lint**   | Runs ruff, black, mypy                         |
| **test**   | Executes pytest, coverage, uploads reports     |
| **build**  | Builds Docker image, pushes to GitLab registry |
| **deploy** | Runs the image on your production server       |

---

# 📄 6. Verifying Your Pipeline in GitLab

Go to:

**CI/CD → Pipelines**

You’ll see something like:

```
lint  →  test  →  build  →  deploy
✓       ✓       ✓        ✓
```

Click each job to view:

### ✔ Logs

### ✔ Coverage %

### ✔ Linting results

### ✔ Artifacts including `coverage.xml`, `htmlcov/`, `junit.xml`

---

# 📜 7. Viewing Test Coverage in GitLab

If you enabled JUnit + Coverage reporting in `.gitlab-ci.yml`:

```yaml
artifacts:
  reports:
    junit: test-reports/junit.xml
    cobertura: coverage.xml
```

GitLab automatically shows:

* Test Failures
* Coverage per file
* Overall coverage %

Navigate to:

**CI/CD → Analytics → Test Coverage**
or
**CI/CD → Jobs → Artifacts**

---

# 🐳 8. Docker Build & Push (GitLab Registry)

When the pipeline runs the **build** stage:

```
docker-build:
  stage: build
```

It produces:

```
registry.gitlab.com/<your-namespace>/<project>:latest
```

You can pull it locally:

```bash
docker pull registry.gitlab.com/USERNAME/REPO:latest
```

---

# 🚀 9. Deployment (via SSH + Docker)

The pipeline’s deploy job:

```
deploy:production:
  stage: deploy
```

Does the following:

1. SSH into your production server
2. Pulls latest Docker image
3. Stops existing container
4. Runs your FastAPI app as a new container

---

# 🔍 10. Debugging Pipeline Failures

### ❌ Linting failed

Run locally:

```bash
ruff check .
black .
mypy .
```

Fix and push again.

---

### ❌ Tests failed

Run locally:

```bash
pytest -q
```

---

### ❌ Docker build failed

Test locally:

```bash
docker build .
```

---

### ❌ Deployment failed

Verify:

* SSH key is correct
* Server is reachable
* Docker is installed on server
* Permissions allow container restart

---

# 🔒 11. Security Best Practices

* Always **mask** sensitive variables
* Use a **Deploy Token** or **CI/CD token**, not your user password
* Keep SSH keys protected
* Protect the `main`/`master` branch

---

# 🎉 12. Everything is Running — What Next?

I can also generate:

✔ **Development/Staging environments**
✔ **Blue/Green or Canary deployments**
✔ **Automatic semantic versioning (tags + releases)**
✔ **Container scanning / dependency scanning**
✔ **Kubernetes deployment for production**
✔ **Custom GitLab Pages documentation site**

Just tell me **“add staging environment”**, **“add blue/green deploy”**, etc.

---

# ✅ Ready for commit

You can now:

✔ Commit
✔ Push
✔ Trigger your GitLab pipeline
✔ Enjoy automated lint → test → build → deploy

---

If you'd like, I can also generate a **matching Dockerfile** or **Kubernetes manifest** for your app.
