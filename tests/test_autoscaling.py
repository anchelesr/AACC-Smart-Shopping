"""Autoscaling of the shopper API (HorizontalPodAutoscaler) and the vendored metrics-server for kind."""
import hashlib
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
K8S = ROOT / "deploy" / "k8s"
MS = K8S / "overlays" / "kind" / "metrics-server"


def _docs(path):
    return [d for d in yaml.safe_load_all(path.read_text()) if d]


def test_hpa_targets_the_api_with_the_required_limits_and_the_api_has_cpu_requests():
    hpa = next(d for d in _docs(K8S / "base" / "hpa.yaml") if d["kind"] == "HorizontalPodAutoscaler")
    assert hpa["apiVersion"] == "autoscaling/v2" and hpa["metadata"]["name"] == "shopping-api"
    s = hpa["spec"]
    assert s["scaleTargetRef"] == {"apiVersion": "apps/v1", "kind": "Deployment", "name": "shopping-api"}
    assert (s["minReplicas"], s["maxReplicas"]) == (1, 3)
    m = s["metrics"][0]["resource"]
    assert m["name"] == "cpu" and m["target"] == {"type": "Utilization", "averageUtilization": 70}
    api = next(d for d in _docs(K8S / "base" / "api.yaml") if d["kind"] == "Deployment")
    cpu = api["spec"]["template"]["spec"]["containers"][0]["resources"]["requests"]["cpu"]
    assert cpu.endswith("m") and int(cpu[:-1]) > 0                       # utilisation is a share of the request: without it the HPA cannot work
    assert "replicas" not in api["spec"]                                  # the HPA owns the replica count; a fixed value would be reset by every apply
    assert {"key": "energy-role", "operator": "Exists", "effect": "NoExecute"} in api["spec"]["template"]["spec"]["tolerations"]
    assert "hpa.yaml" in yaml.safe_load((K8S / "base" / "kustomization.yaml").read_text())["resources"]


def test_metrics_server_is_vendored_pinned_and_patched_for_kind():
    text = (MS / "components.yaml").read_text()
    head, body = text.split("\n", 4)[:4], text.split("\n", 4)[4]
    assert "releases/download/v0.7.2/components.yaml" in "\n".join(head) and "UNCHANGED" in head[0]
    assert re.search(r"SHA-256: ([0-9a-f]{64})", "\n".join(head)).group(1) == hashlib.sha256(body.encode()).hexdigest()   # the copy is what was downloaded
    dep = next(d for d in yaml.safe_load_all(body) if d and d["kind"] == "Deployment")
    assert dep["metadata"]["namespace"] == "kube-system" and dep["spec"]["template"]["spec"]["containers"][0]["image"].endswith(":v0.7.2")
    kust = yaml.safe_load((MS / "kustomization.yaml").read_text())
    patch = kust["patches"][0]["patch"]
    assert "--kubelet-insecure-tls" in patch and "energy-role" in patch and kust["resources"] == ["components.yaml"] and "namespace" not in kust


def test_kind_overlay_does_not_pull_metrics_server_into_the_shopping_namespace():
    kind = yaml.safe_load((K8S / "overlays" / "kind" / "kustomization.yaml").read_text())
    assert kind["namespace"] == "shopping" and not any("metrics-server" in r for r in kind["resources"])     # a separate kustomization, kube-system


@pytest.mark.skipif(shutil.which("kustomize") is None, reason="kustomize is not installed")
def test_built_metrics_server_has_the_insecure_tls_flag_and_the_toleration():
    out = subprocess.run(["kustomize", "build", str(MS)], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    dep = next(d for d in yaml.safe_load_all(out.stdout) if d and d["kind"] == "Deployment")
    assert "--kubelet-insecure-tls" in dep["spec"]["template"]["spec"]["containers"][0]["args"]
    assert {"key": "energy-role", "operator": "Exists", "effect": "NoExecute"} in dep["spec"]["template"]["spec"]["tolerations"]
    base = subprocess.run(["kustomize", "build", str(K8S / "overlays" / "kind")], capture_output=True, text=True)
    assert base.returncode == 0 and "kind: HorizontalPodAutoscaler" in base.stdout and "metrics-server" not in base.stdout.replace("shopping-metrics", "")


def test_demo_scripts_apply_metrics_server_and_show_the_hpa():
    for name in ("record-demo.sh", "demo-up.sh"):
        text = (ROOT / "scripts" / name).read_text()
        assert "overlays/kind/metrics-server" in text, name
    rec = (ROOT / "scripts" / "record-demo.sh").read_text()
    assert "rollout status deploy/metrics-server" in rec and "get hpa" in rec
