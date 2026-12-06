from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import shutil

from PIL import Image, ImageOps
import imagehash

# Optional: lets Pillow open iPhone .heic photos
try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
except ImportError:
    print("pillow-heif not installed: .heic photos will be skipped")

JPEG_SUFFIXES = {".jpg", ".jpeg"}

extracted_folder = Path("extracted_files")
combined_folder = Path("combined_files")
zip_output_path = Path("combined_photos.zip")

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTH_NUMBERS = {name.lower(): i for i, name in enumerate(MONTHS, start=1)}

HASH_DISTANCE = 4  # 0 = identical look; raise to catch more, lower to be stricter


def perceptual_hash(path: Path):
    try:
        with Image.open(path) as img:
            img = ImageOps.exif_transpose(img)
            return imagehash.phash(img)
    except Exception:
        return None


def save_as_jpeg(src_file: Path, target: Path) -> None:
    if src_file.suffix.lower() in JPEG_SUFFIXES:
        shutil.copy2(src_file, target)  # already JPEG: copy as-is
        return
    with Image.open(src_file) as img:
        img = ImageOps.exif_transpose(img)  # keep the correct rotation
        if img.mode in ("RGBA", "LA", "P"):
            img = img.convert("RGBA")
            background = Image.new("RGB", img.size, (255, 255, 255))
            background.paste(img, mask=img.split()[-1])  # flatten transparency onto white
            img = background
        else:
            img = img.convert("RGB")
        img.save(target, "JPEG", quality=95)


def unzip(zip_path: str, dest_dir: str) -> None:
    zip_path = Path(zip_path)
    dest = Path(dest_dir)
    dest.mkdir(parents=True, exist_ok=True)
    with ZipFile(zip_path, 'r') as zip_ref:
        zip_ref.extractall(dest)


def collect_monthly_files(source_dir: str, dest_dir: str) -> None:
    src = Path(source_dir)
    dest = Path(dest_dir)
    dest.mkdir(parents=True, exist_ok=True)

    # If the extracted archive has a single top-level folder (common for zips), dive into it.
    entries = list(src.iterdir())
    subdirs = [p for p in entries if p.is_dir()]
    files = [p for p in entries if p.is_file()]
    if len(subdirs) == 1 and not files:
        src = subdirs[0]

    copied = []
    seen = []  # list of (perceptual_hash, destination_file)
    duplicates = 0

    for month_dir in sorted(p for p in src.iterdir() if p.is_dir()):
        month = MONTH_NUMBERS.get(month_dir.name.strip().lower())
        if month is None:
            print(f"Skipping folder with unrecognized month name: {month_dir.name}")
            continue
        prefix = f"{month:03d}"  # Jan -> 001, Feb -> 002, ... Dec -> 012

        for file_path in sorted(month_dir.iterdir()):
            if not file_path.is_file():
                continue

            ph = perceptual_hash(file_path)
            if ph is None:
                print(f"Skipping {file_path.name}: not a readable image")
                continue

            match = next((t for h, t in seen if h - ph <= HASH_DISTANCE), None)
            if match is not None:
                duplicates += 1
                print(f"Duplicate: {month_dir.name}/{file_path.name} "
                      f"looks like {match.name}, skipping")
                continue

            target = dest / f"{prefix}-{file_path.stem}.jpeg"
            if target.exists():
                continue  # Name collision
            try:
                save_as_jpeg(file_path, target)
                seen.append((ph, target))
                copied.append(target)
            except Exception as e:
                print(f"Skipping {file_path.name}: {e}")

    print(f"Copied {len(copied)} files, skipped {duplicates} duplicates.")


def zip_folder(source_dir: str, zip_path: str) -> None:
    src = Path(source_dir)
    if not src.is_dir():
        raise NotADirectoryError(f"{source_dir} is not a directory")

    zip_path = Path(zip_path)
    zip_path.parent.mkdir(parents=True, exist_ok=True)

    with ZipFile(zip_path, 'w', compression=ZIP_DEFLATED) as zf:
        for file_path in sorted(src.rglob('*')):
            if file_path.is_file():
                zf.write(file_path, file_path.relative_to(src))


if __name__ == "__main__":
    # Start clean: remove old output from any earlier run
    shutil.rmtree(combined_folder, ignore_errors=True)
    shutil.rmtree(extracted_folder, ignore_errors=True)
    zip_output_path.unlink(missing_ok=True)

    unzip("2027_Family_Calendar-20261206T025452Z-1-001.zip", extracted_folder)
    collect_monthly_files(extracted_folder, combined_folder)
    zip_folder(combined_folder, zip_output_path)
