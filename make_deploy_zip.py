import os, zipfile

SKIP_DIRS = {"__pycache__", "venv", ".git"}
SKIP_FILES = {"convergence.png", "convergence.py", "test_room.py", "reset_f1.py"}

with zipfile.ZipFile("deploy.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for root, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in files:
            if f.endswith(".zip") or f in SKIP_FILES or f.startswith("experiment"):
                continue
            z.write(os.path.join(root, f))
print("Created deploy.zip")