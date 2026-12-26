"""Rebuild the offline HTML dashboard with links relative to the project root."""
from pathlib import Path

def render():
    base = Path(__file__).resolve().parents[1]
    template = (base / "dashboard/instant.template").read_text(encoding="utf-8")
    data = (base / "dashboard/metrics.json").read_text(encoding="utf-8")
    page = template.replace("__DATA__",data)
    (base / "Dashboard.html").write_text(page,encoding="utf-8")

if __name__ == "__main__":
    render()
