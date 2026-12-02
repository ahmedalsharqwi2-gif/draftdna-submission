import json, sys
from pathlib import Path
from .main import app

out = Path(sys.argv[1] if len(sys.argv) > 1 else "apps/api/openapi.json")
out.write_text(json.dumps(app.openapi(), indent=2, sort_keys=True) + "\n")
print(f"wrote {out}")
