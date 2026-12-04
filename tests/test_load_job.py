"""The in-cluster load Job (deploy/k8s/jobs), the image that carries load.py and the record-demo.sh switch --load-in-cluster."""
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
JOBS = ROOT / "deploy" / "k8s" / "jobs"


def _job():
    return next(d for d in yaml.safe_load_all((JOBS / "load-job.yaml").read_text()) if d)


def test_job_runs_load_py_against_the_service_and_is_safe_to_leave_in_the_cluster():
    job = _job()
    assert job["kind"] == "Job" and job["apiVersion"] == "batch/v1"
    spec = job["spec"]
    assert spec["ttlSecondsAfterFinished"] > 0 and spec["backoffLimit"] == 0 and spec["activeDeadlineSeconds"] >= 300
    pod = spec["template"]["spec"]
    assert pod["restartPolicy"] == "Never" and {"key": "energy-role", "operator": "Exists", "effect": "NoExecute"} in pod["tolerations"]
    assert pod["nodeSelector"] == {"energy-pool": "standard"}
    c = pod["containers"][0]
    assert set(c["resources"]) == {"requests", "limits"} and c["securityContext"]["readOnlyRootFilesystem"] is True
    env = {e["name"]: e["value"] for e in c["env"]}
    assert env["LOAD_BASE"] == "http://shopping-api"                       # the Service (port 80), not a pod and not a port-forward
    assert (env["LOAD_RPS"], env["LOAD_SECONDS"], env["LOAD_RAMP"]) == ("40", "180", "30")
    assert "/app/scripts/load.py" in " ".join(c["command"]) and "--ramp" in " ".join(c["command"])


def test_job_is_outside_the_base_and_uses_the_application_image():
    base = yaml.safe_load((ROOT / "deploy" / "k8s" / "base" / "kustomization.yaml").read_text())
    assert not any("job" in r.lower() or "load" in r.lower() for r in base["resources"])
    kind = yaml.safe_load((ROOT / "deploy" / "k8s" / "overlays" / "kind" / "kustomization.yaml").read_text())
    assert not any("jobs" in r for r in kind["resources"])                  # a normal deployment never starts a load test
    k = yaml.safe_load((JOBS / "kustomization.yaml").read_text())
    assert k["namespace"] == "shopping" and k["resources"] == ["load-job.yaml"]
    assert k["images"][0]["name"] == "ghcr.io/anchelesr/aacc-smart-shopping" and (k["images"][0]["newName"], k["images"][0]["newTag"]) == ("shopping", "dev")
    assert _job()["spec"]["template"]["spec"]["containers"][0]["image"] == "ghcr.io/anchelesr/aacc-smart-shopping:latest"


def test_image_contains_load_py_and_nothing_else_from_scripts():
    assert "COPY scripts/load.py ./scripts/load.py" in (ROOT / "Dockerfile").read_text()
    ignore = (ROOT / ".dockerignore").read_text().split()
    assert "scripts/*" in ignore and "!scripts/load.py" in ignore and "tests" in ignore and "docs" in ignore


@pytest.mark.skipif(shutil.which("kustomize") is None, reason="kustomize is not installed")
def test_job_builds_and_the_demo_script_can_override_the_load():
    out = subprocess.run(["kustomize", "build", str(JOBS)], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    job = next(d for d in yaml.safe_load_all(out.stdout) if d)
    assert job["metadata"]["namespace"] == "shopping" and job["spec"]["template"]["spec"]["containers"][0]["image"] == "shopping:dev"
    sed = ["sed", "-e", "/name: LOAD_RPS$/{n;s/value:.*/value: \"55\"/}"]
    new = subprocess.run(sed, input=out.stdout, capture_output=True, text=True).stdout
    env = {e["name"]: e["value"] for e in next(d for d in yaml.safe_load_all(new) if d)["spec"]["template"]["spec"]["containers"][0]["env"]}
    assert env["LOAD_RPS"] == "55" and env["LOAD_SECONDS"] == "180"          # the same substitution record-demo.sh makes


def test_record_demo_has_the_in_cluster_load_and_leaves_the_old_load_alone():
    text = (ROOT / "scripts" / "record-demo.sh").read_text()
    assert "--load-in-cluster) LOAD_IC=1" in text and "kubectl kustomize deploy/k8s/jobs" in text and "shopping-load" in text
    assert "HPA scaled up DURING the load and the new replica served requests" in text and "-o wide" in text and "sleep 15" not in text or "IC_NEXT=$((SECONDS + 15))" in text
    assert "kubectl -n \"$NS\" logs job/shopping-load" in text and "pod(s)" in text
    assert 'python3 "$ROOT/scripts/load.py" --base "http://127.0.0.1:$API_PORT"' in text          # the original --load is unchanged
    assert "check SKIP \"HPA scaled up DURING the load" in text                                  # --local reports it as SKIP, never PASS
