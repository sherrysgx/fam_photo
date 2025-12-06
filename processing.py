from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import shutil

extracted_folder = Path("extracted_files")
combined_folder = Path("combined_files")
zip_output_path = Path("combined_photos.zip")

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
    for month_dir in sorted(p for p in src.iterdir() if p.is_dir()):
        for file_path in month_dir.iterdir():
            if file_path.is_file():
                target = dest / file_path.name
                if target.exists():
                    continue  # Skip duplicates
                shutil.copy2(file_path, target)
                copied.append(target)

def zip_folder(source_dir: str, zip_path: str) -> None:
    src = Path(source_dir)
    if not src.is_dir():
        raise NotADirectoryError(f"{source_dir} is not a directory")
    
    zip_path = Path(zip_path)
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    
    with ZipFile(zip_path, 'w', compression=ZIP_DEFLATED) as zf:
        for file_path in src.rglob('*'):
            if file_path.is_file():
                zf.write(file_path, file_path.relative_to(src))
                
if __name__ == "__main__":
    unzip("2026_Family_Calendar-20251206T142550Z-3-001.zip", extracted_folder)
    collect_monthly_files(extracted_folder, combined_folder)
    zip_folder(combined_folder, zip_output_path)
