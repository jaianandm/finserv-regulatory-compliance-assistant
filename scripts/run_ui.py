import os
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

STREAMLIT_APP = (
    PROJECT_ROOT
    / "src"
    / "compliance_ai"
    / "ui"
    / "streamlit_app.py"
)


if __name__ == "__main__":
    os.environ["ANONYMIZED_TELEMETRY"] = "False"

    subprocess.run(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            str(STREAMLIT_APP),
            "--server.port",
            "8501",
        ],
        check=True,
    )