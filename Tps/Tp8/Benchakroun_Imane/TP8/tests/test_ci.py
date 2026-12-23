"""Tests du pipeline : pytest ne lance pas GitHub Actions, mais il vérifie ce qui l'empêche de tourner."""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def repo_root() -> Path:
    """Le dossier qui contient .git (la racine du dépôt), ou le projet s'il n'est pas dans un dépôt."""
    for d in (ROOT, *ROOT.parents):
        if (d / ".git").exists():
            return d
    return ROOT


def workflow() -> dict:
    path = repo_root() / ".github" / "workflows" / "ci.yml"
    assert path.exists(), f"GitHub ne lit que {path} : déplacez le dossier .github à la racine du dépôt"
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def all_runs(wf: dict) -> str:
    return "\n".join(s.get("run", "") for job in wf["jobs"].values() for s in job["steps"])


def test_workflow_runs_on_push_and_pull_request():
    wf = workflow()
    triggers = wf.get("on") or wf.get(True)    # PyYAML lit la clé on: comme True
    assert "push" in triggers and "pull_request" in triggers


def test_workflow_works_in_the_project_folder():
    wf = workflow()
    expected = ROOT.relative_to(repo_root()).as_posix()
    if expected != ".":                        # dans le dépôt du groupe : TP/TP8
        assert wf["defaults"]["run"]["working-directory"] == expected


def test_workflow_lints_tests_and_builds_the_image():
    runs = all_runs(workflow())
    for command in ("pip install -r requirements.txt", "ruff check", "pytest", "docker build"):
        assert command in runs, f"il manque l'étape {command}"


def test_image_is_built_only_after_green_tests():
    assert workflow()["jobs"]["image"]["needs"] == "test"


def test_image_is_published_only_for_version_tags_without_a_written_password():
    job = workflow()["jobs"]["image"]
    assert job["permissions"]["packages"] == "write"
    push = next(s for s in job["steps"] if "docker push" in s.get("run", ""))
    assert "refs/tags/v" in push["if"]
    assert "secrets.GITHUB_TOKEN" in push["run"]


def test_deploy_compose_pulls_the_published_image():
    compose = yaml.safe_load((ROOT / "deploy" / "compose.yaml").read_text(encoding="utf-8"))
    api = compose["services"]["api"]
    assert "build" not in api                  # sur le serveur, on ne construit pas : on télécharge
    assert "MAINTAI_IMAGE" in api["image"]     # la version se choisit dans .env (et le retour arrière aussi)
    assert "./models:/app/models:ro" in api["volumes"]
    assert api["env_file"] == ".env"
