"""Register this MCP server in Claude Desktop's config file.

Run with the SAME Python you installed the requirements into:
    python setup_claude_desktop.py
Then quit Claude Desktop completely and open it again.
"""
import json
import os
import platform
import shutil
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
if platform.system() == "Darwin":
    cfg = Path.home() / "Library/Application Support/Claude/claude_desktop_config.json"
elif platform.system() == "Windows":
    cfg = Path(os.environ["APPDATA"]) / "Claude/claude_desktop_config.json"
else:
    cfg = Path.home() / ".config/Claude/claude_desktop_config.json"

data = json.loads(cfg.read_text()) if cfg.exists() and cfg.read_text().strip() else {}
if cfg.exists():
    shutil.copy(cfg, cfg.with_suffix(".json.bak"))
data.setdefault("mcpServers", {})["license-budget-rag"] = {
    "command": sys.executable,
    "args": [str(here / "mcp_server.py")],
}
cfg.parent.mkdir(parents=True, exist_ok=True)
cfg.write_text(json.dumps(data, indent=2))
print("Updated:", cfg)
print(json.dumps(data["mcpServers"]["license-budget-rag"], indent=2))
print("Now quit Claude Desktop completely (Cmd+Q) and open it again.")
