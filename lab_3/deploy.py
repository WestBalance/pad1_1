"""Load locally built images into the dedicated Minikube profile and deploy."""
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parent
images = subprocess.check_output(
    ["docker", "compose", "config", "--images"], cwd=root, text=True
).splitlines()
for image in images:
    print(f"Loading {image}", flush=True)
    subprocess.run(["docker", "image", "inspect", image], check=True, stdout=subprocess.DEVNULL)
    subprocess.run(["minikube", "-p", "taskflow", "image", "load", "--daemon", "--overwrite", image], check=True)

kubectl = ["kubectl", "--context", "taskflow"]
subprocess.run([*kubectl, "apply", "-k", "."], cwd=root, check=True)
# Development tags stay constant. Recreate only application Pods on repeated deployments.
apps = [image.removeprefix("taskflow-lab3-").split(":")[0]
        for image in images if image.startswith("taskflow-lab3-")]
subprocess.run([*kubectl, "-n", "taskflow", "rollout", "restart",
                *["deployment/" + name for name in apps]], check=True)
subprocess.run([*kubectl, "-n", "taskflow", "rollout", "status",
                "deployment", "--timeout=240s"], check=True)
