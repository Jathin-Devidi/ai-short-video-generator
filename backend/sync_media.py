"""Upload existing local outputs/ and temp/visuals/ files to MongoDB GridFS."""
from pathlib import Path

from assets import VISUAL_DIR
from compiler import OUTPUT_DIR
from history import store_media


def sync_folder(kind: str, folder: Path) -> int:
    if not folder.is_dir():
        return 0
    count = 0
    for path in sorted(folder.iterdir()):
        if path.is_file() and not path.name.endswith(".part"):
            store_media(kind, path)
            count += 1
    return count


if __name__ == "__main__":
    outputs = sync_folder("outputs", OUTPUT_DIR)
    visuals = sync_folder("visuals", VISUAL_DIR)
    print(f"Synced {outputs} video(s) and {visuals} visual(s) to MongoDB GridFS.")
