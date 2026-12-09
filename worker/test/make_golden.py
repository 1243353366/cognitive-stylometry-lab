"""Regenerate worker/test/golden.json from the Python engine."""
import json
from pathlib import Path

from screenshot.explain import explain, render_text
from screenshot.ingest import parse_record

here = Path(__file__).parent
fixtures = json.loads((here / "fixtures.json").read_text(encoding="utf-8"))
golden = {}
for name, record in fixtures.items():
    ingested = parse_record(record)
    explained = explain(ingested)
    golden[name] = {
        "ingested": ingested,
        "explained": explained,
        "rendered": render_text(explained),
    }
(here / "golden.json").write_text(
    json.dumps(golden, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
)
print("golden written:", ", ".join(golden))
