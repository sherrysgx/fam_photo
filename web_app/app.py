from pathlib import Path
from secrets import token_hex
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

from flask import (
    Flask,
    abort,
    flash,
    redirect,
    render_template,
    send_file,
    send_from_directory,
    url_for,
)
from flask import request
from werkzeug.utils import secure_filename
from PIL import Image, ImageOps, UnidentifiedImageError
import imagehash

try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
except ImportError:
    pass


app = Flask(__name__)
app.secret_key = token_hex(32)
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024
app.config["PHOTO_ROOT"] = Path(__file__).parent / "photos"

MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]
MONTH_MAP = {month.lower(): month for month in MONTHS}
IMAGE_SUFFIXES = {
    ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tif", ".tiff",
    ".webp", ".heic", ".heif",
}


def ensure_month_folders() -> None:
    for month in MONTHS:
        (app.config["PHOTO_ROOT"] / month).mkdir(parents=True, exist_ok=True)


def normalized_image(image: Image.Image) -> Image.Image:
    image = ImageOps.exif_transpose(image)
    if image.mode in ("RGBA", "LA", "P"):
        image = image.convert("RGBA")
        background = Image.new("RGB", image.size, (255, 255, 255))
        background.paste(image, mask=image.getchannel("A"))
        return background
    return image.convert("RGB")


def find_duplicate(image_hash):
    root = app.config["PHOTO_ROOT"]
    for month in MONTHS:
        for path in (root / month).glob("*.jpeg"):
            try:
                with Image.open(path) as image:
                    if imagehash.phash(image) - image_hash <= 4:
                        return path
            except (OSError, ValueError):
                app.logger.warning("Could not read existing photo %s", path)
    return None


def unique_photo_path(month_folder: Path, filename: str) -> Path:
    safe_name = secure_filename(Path(filename).stem) or "photo"
    target = month_folder / f"{safe_name}.jpeg"
    suffix = 2
    while target.exists():
        target = month_folder / f"{safe_name}-{suffix}.jpeg"
        suffix += 1
    return target


@app.route("/")
def index():
    ensure_month_folders()
    photos_by_month = {
        month: sorted((app.config["PHOTO_ROOT"] / month).glob("*.jpeg"))
        for month in MONTHS
    }
    return render_template(
        "index.html",
        months=MONTHS,
        photos_by_month=photos_by_month,
        total=sum(map(len, photos_by_month.values())),
    )


@app.route("/upload/<month>", methods=["POST"])
def upload(month: str):
    month = MONTH_MAP.get(month.lower())
    if month is None:
        abort(404)

    photo = request.files.get("photo")
    if photo is None or not photo.filename:
        flash("Choose one photo to add to the month.")
        return redirect(url_for("index"))
    if Path(photo.filename).suffix.lower() not in IMAGE_SUFFIXES:
        flash("Choose a supported image file.")
        return redirect(url_for("index"))

    ensure_month_folders()
    try:
        with Image.open(photo.stream) as source:
            image = normalized_image(source)
            image_hash = imagehash.phash(image)
            duplicate = find_duplicate(image_hash)
            if duplicate:
                flash(f"This photo looks like an existing one: {duplicate.name}")
                return redirect(url_for("index"))

            target = unique_photo_path(
                app.config["PHOTO_ROOT"] / month,
                photo.filename,
            )
            image.save(target, "JPEG", quality=95)
    except (UnidentifiedImageError, OSError, ValueError):
        app.logger.warning("Rejected unreadable uploaded image %r", photo.filename)
        flash("That file could not be opened as an image.")
        return redirect(url_for("index"))

    flash(f"Added {target.name} to {month}.")
    return redirect(url_for("index"))


@app.route("/photos/<month>/<path:filename>")
def photo_file(month: str, filename: str):
    month = MONTH_MAP.get(month.lower())
    if month is None:
        abort(404)
    return send_from_directory(app.config["PHOTO_ROOT"] / month, filename)


@app.route("/download")
def download():
    ensure_month_folders()
    download_dir = TemporaryDirectory(prefix="family_calendar_")
    zip_path = Path(download_dir.name) / "family_calendar_photos.zip"
    with ZipFile(zip_path, "w", compression=ZIP_DEFLATED) as archive:
        for month in MONTHS:
            month_folder = app.config["PHOTO_ROOT"] / month
            archive.writestr(f"{month}/", "")
            for photo in sorted(month_folder.glob("*.jpeg")):
                archive.write(photo, f"{month}/{photo.name}")
    response = send_file(
        zip_path,
        as_attachment=True,
        download_name="family_calendar_photos.zip",
    )
    response.call_on_close(download_dir.cleanup)
    return response


if __name__ == "__main__":
    ensure_month_folders()
    app.run()
