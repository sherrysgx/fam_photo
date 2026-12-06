# Family Photo Organizer

A small Python utility that extracts a photo archive, organizes images by month,
removes visually similar duplicates, converts supported images to JPEG, and
creates a combined ZIP archive.

## Requirements

- Python 3.10 or newer
- pip

Install the Python dependencies:

```bash
python3 -m pip install -r requirements.txt
```

## Prepare the archive

Place the source ZIP in the project directory and update the ZIP filename in
`processing.py` if it differs from the default:

```python
unzip("2027_Family_Calendar-20261206T025452Z-1-001.zip",
      extracted_folder)
```

The ZIP should contain folders named after the months, such as `Jan`, `Feb`,
`Mar`, and through `Dec`.

## Run

From the project directory:

```bash
python3 processing.py
```

The script creates or replaces:

- `extracted_files/` - extracted source files
- `combined_files/` - organized, converted image files
- `combined_photos.zip` - ZIP containing the combined images

Output filenames begin with a month number (`001` through `012`) so the photos
sort chronologically.

## Image handling

- JPEG, PNG, HEIC, and other Pillow-supported images are processed
- HEIC support requires `pillow-heif`
- Existing JPEG files are copied without re-encoding
- Image rotation in EXIF metadata is preserved
- Visually similar images are detected with perceptual hashes and skipped
- `HASH_DISTANCE` in `processing.py` controls duplicate sensitivity

## HTML demos

The repository also contains two standalone browser demos:

- `index.html` - a simple page and calculator
- `app.html` - a quarterly performance tracker that stores entries in browser
  local storage

Open either HTML file directly in a web browser.
