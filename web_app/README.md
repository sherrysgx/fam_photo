# Family Photo Calendar Web App

This Flask app provides one folder for each month of the year. Upload one photo
at a time directly into a month's folder. Images are converted to JPEG,
visually similar duplicates are rejected, and the complete library can be
downloaded as a ZIP with all 12 month folders.

## Run locally

From the repository root:

```bash
python3 -m pip install -r requirements.txt
cd web_app
python3 app.py
```

Open `http://127.0.0.1:5000`.

## Using the library

- Choose **Choose one photo** on the month folder where it belongs. The photo
  uploads as soon as it is selected.
- The library is stored in `web_app/photos/` and persists between app runs.
- **Download all photos** creates a ZIP containing one folder for each month.
- Supported formats include JPEG, PNG, HEIC, TIFF, WebP, GIF, and BMP.
