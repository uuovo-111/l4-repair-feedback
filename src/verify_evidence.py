"""Verify saved evidence integrity without API access."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
manifest=json.loads((ROOT/'evidence/hashes.json').read_text())
for name,digest in manifest.items():
 actual=hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
 if actual!=digest:raise ValueError('Hash mismatch: '+name)
print('Verified',len(manifest),'evidence files')
