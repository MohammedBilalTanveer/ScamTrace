"""Static secret / config hygiene scan (stdlib only). Never prints secret values.

Checks:
  1. Secret-looking tokens in source and built frontend assets (frontend/dist).
  2. VITE_* variables whose names suggest secrets (they are bundled into the browser).
  3. Real .env files present / ignored by .gitignore; .env.example values blank.
  4. Frontend source referencing server-only variable names.
  5. render.yaml / vercel.json containing literal secret values.

Usage: python scan_secrets.py [--root PATH]   (default: project root = ../..)
Exit 1 on any FAIL.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

SKIP_DIRS = {"node_modules", ".venv", "venv", "__pycache__", ".git", ".pytest_cache", ".ruff_cache",
             "playwright-report", "test-results", "reports"}
TEXT_EXT = {".py", ".ts", ".tsx", ".js", ".jsx", ".json", ".yaml", ".yml", ".toml", ".md", ".html", ".css",
            ".env", ".txt", ".cfg", ".ini", ".mjs", ".cjs", ".map", ""}
PATTERNS = {
    "google_api_key": re.compile(r"AIza[0-9A-Za-z_\-]{35}"),
    "generic_sk_key": re.compile(r"\bsk-[A-Za-z0-9]{20,}\b"),
    "aws_access_key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "private_key_block": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "bearer_token": re.compile(r"Bearer\s+[A-Za-z0-9\-_.]{30,}"),
    "assigned_secret": re.compile(
        r"(?i)\b(?:gemini_api_key|google_safe_browsing_api_key|api_key|secret|token|password)\b\s*[:=]\s*['\"]?([A-Za-z0-9_\-]{24,})['\"]?"),
}
SERVER_ONLY_NAMES = ("GEMINI_API_KEY", "GOOGLE_SAFE_BROWSING_API_KEY", "DATABASE_URL")
SECRET_VITE = re.compile(r"VITE_[A-Z0-9_]*(?:KEY|SECRET|TOKEN|PASSWORD|GEMINI|SAFE_BROWSING)[A-Z0-9_]*")


def iter_files(root: Path):
    for p in root.rglob("*"):
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        if p.is_file() and p.suffix.lower() in TEXT_EXT and p.stat().st_size < 5_000_000:
            yield p


def red(s: str) -> str:
    return s[:4] + "…[redacted]"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[2]))
    root = Path(ap.parse_args().root)
    fails: list[str] = []
    warns: list[str] = []
    scanned = 0

    for p in iter_files(root):
        if p.name.startswith(".env") and p.name != ".env.example":
            continue  # handled below; content never printed
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        scanned += 1
        rel = p.relative_to(root)
        for name, pat in PATTERNS.items():
            for m in pat.finditer(text):
                token = m.group(1) if m.groups() else m.group(0)
                if name == "assigned_secret" and (token.lower() in {"changeme", "placeholder"} or "example" in token.lower()
                                                  or token.startswith("test") or "x" * 8 in token.lower()):
                    continue
                if "qa/security" in str(rel).replace("\\", "/") and p.name in {"scan_secrets.py", "run_security.py"}:
                    continue
                fails.append(f"{rel}: {name} match ({red(token)})")
        if "frontend" in rel.parts:
            for sec in SERVER_ONLY_NAMES:
                if sec in text and "src" in rel.parts:
                    fails.append(f"{rel}: frontend source references server-only variable name {sec}")
            for m in SECRET_VITE.finditer(text):
                fails.append(f"{rel}: secret-like VITE variable name {m.group(0)} (bundled into browser)")

    # .env hygiene
    gitignore = root / ".gitignore"
    ignore_text = "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in [gitignore, root / "backend" / ".gitignore",
                                                                                   root / "frontend" / ".gitignore"] if p.exists())
    env_ignored = bool(re.search(r"^\s*\.env(\*|\b)", ignore_text, re.M))
    for envfile in list(root.rglob(".env")) + list(root.rglob(".env.local")) + list(root.rglob(".env.production")):
        if any(part in SKIP_DIRS for part in envfile.parts):
            continue
        rel = envfile.relative_to(root)
        status = "ignored by .gitignore" if env_ignored else "NOT covered by any .gitignore"
        (warns if env_ignored else fails).append(f"{rel}: real env file present ({status}); contents not read")
    for ex in root.rglob(".env.example"):
        if any(part in SKIP_DIRS for part in ex.parts):
            continue
        for line in ex.read_text(encoding="utf-8", errors="ignore").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                if re.search(r"KEY|SECRET|TOKEN|PASSWORD|DATABASE_URL", k) and v.strip():
                    fails.append(f"{ex.relative_to(root)}: {k} has a non-blank value (placeholders must be blank)")
    if not env_ignored:
        fails.append("no .gitignore rule covering .env files found (project root, backend/, frontend/)")

    print(f"scanned {scanned} files under {root}")
    for w in warns:
        print("WARN:", w)
    for f in fails:
        print("FAIL:", f)
    print(f"RESULT: {len(fails)} failure(s), {len(warns)} warning(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
