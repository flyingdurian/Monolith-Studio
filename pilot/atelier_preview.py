"""Pinned ART-F static diagnostic: independent layers, no active scene or actor."""
import hashlib, zipfile, struct
from pathlib import Path

PROJECT = "flyingdurian/Monolith-Studio"
ROLE = "pixel-art"
SIZE = [620, 340]
ARCHIVE_SHA = "6972977fb9607d2e9aa7c4b0cf4ee1434fc1d70b5308adfddd30194ec5855bbf"
ARCHIVE_BYTES = 28428805
LAYERS = {
    "floor": (387755, "387dda265647fc959739e2da7457dd1a98f1337e01bda9c835b7f06ee6fb782c"),
    "trim": (3405, "d4fc2c646572f2b14b88e42fc960342d448d83f54912799a9c67e2f8e6b74da3"),
    "workbench-shadow": (7960, "e314dbebc2801350a0e24a0ae1fb39b2bafd7a2bc3ee5e948d075356be6c026e"),
    "workbench": (54053, "2d7be6cddcddb1b130cd9221807b65a98c1deb57f74a6a26772fa19057133180"),
    "equipment": (48745, "008c05212e269d6f68cb9d975baed18a39f03fe2e02e6081c898c3b4533c50b5"),
    "south-cap": (1237, "1dc3b2be9b379b18b7606f99ca2b1bf70d18e908e27392c0a5cd10a9c6662ff6"),
}

def verify_layer(name, data):
    n, digest = LAYERS[name]
    if len(data) != n or hashlib.sha256(data).hexdigest() != digest or data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR" or list(struct.unpack(">II", data[16:24])) != SIZE:
        raise ValueError("ART-F exact layer mismatch: " + name)
    return data

class AtelierPreview:
    def __init__(self, root):
        root = Path(root)
        expected = {name + ".png" for name in LAYERS}
        if root.is_symlink() or not root.is_dir() or {p.name for p in root.iterdir()} != expected:
            raise ValueError("ART-F exact six-layer directory required")
        self.files = {}
        for name in LAYERS:
            p = root / (name + ".png")
            if p.is_symlink() or not p.is_file() or p.stat().st_size != LAYERS[name][0]:
                raise ValueError("ART-F invalid layer: " + name)
            self.files[name] = verify_layer(name, p.read_bytes())

    def view(self, project):
        if project.get("repo") != PROJECT or ROLE not in project.get("roles", {}):
            return None
        return {"id": "art-f-b07-r6-atelier", "project": PROJECT, "role": ROLE,
                "size": SIZE.copy(), "hotspot": [53, 20, 295, 213], "layers": list(LAYERS),
                "creative_status": "review-only", "production_navigation": False}

    def asset(self, project, name):
        return self.files.get(name) if self.view(project) else None

def extract(archive, root):
    """Extract only the six pinned display textures; never execute artist source."""
    archive, root = Path(archive), Path(root)
    if archive.stat().st_size != ARCHIVE_BYTES or hashlib.sha256(archive.read_bytes()).hexdigest() != ARCHIVE_SHA:
        raise ValueError("ART-F exact source archive required")
    with zipfile.ZipFile(archive) as z:
        data = {name: verify_layer(name, z.read("exports/atelier-" + name + ".png")) for name in LAYERS}
    root.mkdir(parents=True, exist_ok=False)
    for name, content in data.items():
        (root / (name + ".png")).write_bytes(content)
    return AtelierPreview(root)
