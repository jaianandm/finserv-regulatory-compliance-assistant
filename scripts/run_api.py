import os
import sys
from pathlib import Path

import uvicorn


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"

if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))


if __name__ == "__main__":
    os.environ["ANONYMIZED_TELEMETRY"] = "False"

    uvicorn.run(
        "compliance_ai.api.main:app",
        host="127.0.0.1",
        port=8000,
        reload=False,
    )