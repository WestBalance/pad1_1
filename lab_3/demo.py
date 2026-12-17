"""Run against the dedicated local Minikube profile only."""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--recover", action="store_true", help="Scale Gateway and replace one Pod")
args = parser.parse_args()


def kubectl(*command, output=False):
    result = subprocess.run(
        ["kubectl", "--context", "taskflow", "-n", "taskflow", *command],
        check=True, stdout=subprocess.PIPE if output else None, text=True
    )
    if output:
        return result.stdout


def ready_gateways(count, removed=None):
    for _ in range(90):
        pods = json.loads(kubectl("get", "pods", "-l", "app=gateway", "-o", "json", output=True))
        names = {p["metadata"]["name"] for p in pods["items"]
                 if not p["metadata"].get("deletionTimestamp")
                 and any(c["type"] == "Ready" and c["status"] == "True"
                         for c in p["status"].get("conditions", []))}
        if len(names) == count and removed not in names:
            print("Ready:", sorted(names), flush=True)
            return names
        time.sleep(2)
    raise TimeoutError("Gateway replicas are not ready")


def verify():
    forward = subprocess.Popen(["kubectl", "--context", "taskflow", "-n", "taskflow",
                                "port-forward", "service/gateway", "18080:8000"],
                               stdout=subprocess.PIPE, text=True)
    try:
        if not forward.stdout.readline().startswith("Forwarding from"):
            raise RuntimeError("Cannot forward port 18080")
        subprocess.run([sys.executable, str(root / "smoke.py"), "http://127.0.0.1:18080"], check=True)
    finally:
        forward.terminate()
        forward.wait(timeout=10)


kubectl("rollout", "status", "deployment", "--timeout=240s")
kubectl("get", "pods,services,deployments,pvc")
verify()
kubectl("logs", "deployment/gateway", "--tail=10")
if args.recover:
    original = kubectl("get", "deployment/gateway", "-o", "jsonpath={.spec.replicas}", output=True)
    try:
        kubectl("scale", "deployment/gateway", "--replicas=3")
        before = ready_gateways(3)
        victim = sorted(before)[0]
        kubectl("delete", "pod", victim, "--timeout=90s")
        after = ready_gateways(3, victim)
        print("Replacement:", sorted(after - before), flush=True)
        kubectl("get", "pods", "-l", "app=gateway")
        verify()
    finally:
        kubectl("scale", "deployment/gateway", f"--replicas={original}")
