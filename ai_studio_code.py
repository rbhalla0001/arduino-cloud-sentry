#!/usr/bin/env python3
import base64
import json
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

# --- CONFIGURATION ---
API_ROOT = "https://api2.arduino.cc/create/v2"
KEYCHAIN_SERVICE = "arduino-account-auth"
KEYCHAIN_ACCOUNT = "Arduino"

def safe_name(name: str) -> str:
    keep = []
    for ch in name:
        if ch.isalnum() or ch in "._-":
            keep.append(ch)
        else:
            keep.append("_")
    return "".join(keep).strip("_") or "unnamed_sketch"

def save_tokens(tokens) -> None:
    subprocess.run(["secret-tool", "store", "--label=Arduino", "service", KEYCHAIN_SERVICE, "account", KEYCHAIN_ACCOUNT], input=json.dumps(tokens), text=True, check=True)

def refresh_token(item: dict) -> dict:
    refresh = item.get("refreshToken")
    if not refresh:
        raise RuntimeError("Arduino Cloud refreshToken is missing. Open Arduino IDE and sign in again.")
    payload = json.dumps({"grant_type": "refresh_token", "client_id": "C34Ya6ex77jTNxyKWj01lCe1vAHIaPIo", "refresh_token": refresh}).encode("utf-8")
    req = urllib.request.Request("https://login.arduino.cc/oauth/token", data=payload, headers={"Content-Type": "application/json", "Accept": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=60) as resp:
        result = json.loads(resp.read().decode("utf-8"))
    expires_in = int(result.get("expires_in", 600))
    updated = dict(item)
    updated["accessToken"] = result["access_token"]
    updated["refreshToken"] = result.get("refresh_token", refresh)
    updated["expiresIn"] = expires_in
    updated["expiresAt"] = int(time.time() * 1000) + (expires_in * 1000)
    return updated

def load_token() -> str:
    raw = subprocess.check_output(["secret-tool", "lookup", "service", KEYCHAIN_SERVICE, "account", KEYCHAIN_ACCOUNT], text=True)
    tokens = json.loads(raw)
    item = tokens[0]
    expires_at = int(item.get("expiresAt", 0))
    if expires_at <= int(time.time() * 1000) + 120000:
        item = refresh_token(item)
        tokens[0] = item
        save_tokens(tokens)
    return item["accessToken"]

class ArduinoCloudClient:
    def __init__(self, token: str):
        self.headers = {"Authorization": f"Bearer {token}", "Accept": "application/json", "Content-Type": "application/json"}
    def get_json(self, url: str):
        req = urllib.request.Request(url, headers=self.headers, method="GET")
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))
    def list_sketches(self):
        sketches_all = []
        limit, offset = 50, 0
        while True:
            url = f"{API_ROOT}/sketches?user_id=me&limit={limit}&offset={offset}"
            data = self.get_json(url)
            sketches = data.get("sketches", data if isinstance(data, list) else [])
            sketches_all.extend(sketches)
            if len(sketches) < limit: break
            offset += limit
        return sketches_all
    def sketch_by_id(self, sketch_id: str):
        return self.get_json(f"{API_ROOT}/sketches/byID/{sketch_id}?user_id=me")
    def list_files(self, sketch_name: str):
        url = f"{API_ROOT}/files/d/$HOME/sketches_v2{urllib.parse.quote('/' + sketch_name)}?deep=true"
        return self.get_json(url)
    def read_file(self, sketch_name: str, rel_path: str) -> bytes:
        url = f"{API_ROOT}/files/f/$HOME/sketches_v2{urllib.parse.quote(f'/{sketch_name}/{rel_path}')}"
        data = self.get_json(url)
        return base64.b64decode(data["data"])

def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: backup-arduino-cloud-sketches.py <output_folder>", file=sys.stderr)
        return 2
    run_dir = Path(sys.argv[1])
    run_dir.mkdir(parents=True, exist_ok=True)
    client = ArduinoCloudClient(load_token())
    sketches = client.list_sketches()
    manifest = {"backup_folder": str(run_dir), "sketch_count": len(sketches), "sketches": []}
    for sketch in sketches:
        sketch_name = sketch.get("name") or sketch.get("id") or "unnamed_sketch"
        sketch_dir = run_dir / safe_name(sketch_name)
        sketch_dir.mkdir(parents=True, exist_ok=True)
        full_sketch = client.sketch_by_id(sketch.get("id"))
        secrets = full_sketch.get("secrets") or []
        files_written, main_ino_path = 0, None
        resources = client.list_files(sketch_name)
        for item in resources:
            if item.get("type") != "file": continue
            rel_path = item.get("path", "").split(f"sketches_v2/{sketch_name}/", 1)[1]
            if rel_path == "arduino_secrets.h": continue
            decoded = client.read_file(sketch_name, rel_path)
            out_path = sketch_dir / rel_path
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_bytes(decoded)
            files_written += 1
            if rel_path == f"{sketch_name}.ino": main_ino_path = out_path
        if secrets:
            lines = [f'#define {s.get("name")} "{s.get("value")}"' for s in secrets if s.get("name")]
            (sketch_dir / "arduino_secrets.h").write_text("\r\n".join(lines) + "\r\n", encoding="utf-8")
            if main_ino_path and main_ino_path.exists():
                text = main_ino_path.read_text(encoding="utf-8", errors="replace")
                if '#include "arduino_secrets.h"' not in text:
                    main_ino_path.write_text('#include "arduino_secrets.h"\n' + text, encoding="utf-8")
        manifest["sketches"].append({"name": sketch_name, "files_written": files_written})
    (run_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return 0

if __name__ == "__main__":
    try: raise SystemExit(main())
    except Exception as exc:
        print(f"FATAL: {exc}", file=sys.stderr)
        raise SystemExit(1)