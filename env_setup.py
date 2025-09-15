# env_setup.py
# --------------------------------------
# Environment Setup Script
# This script checks whether required Python packages are installed.
# If any package is missing, it will be automatically installed.
# Copy and run this in a new notebook when starting a new project.
# --------------------------------------

import sys, subprocess

pkgs = ["pandas", "numpy", "matplotlib", "seaborn", "scikit-learn"]

print("Current Notebook is using Python:", sys.executable)

for p in pkgs:
    try:
        __import__(p)
        print(f"✓ {p} is already installed")
    except ImportError:
        print(f"⚠ {p} not found, installing now...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", p])
