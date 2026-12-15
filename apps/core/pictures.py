"""Saves the 3D pictures of the project in the database."""
from django.core.files import File


def add_pictures(rows, folder, write):
    """
    rows: [(object with an image field, file name without .webp), ...]
    A row that already has a picture is never changed.
    """
    count = 0
    for row, name in rows:
        if row.image:
            continue
        path = folder / f"{name}.webp"
        if not path.exists():
            write(f"No picture for {row}")
            continue
        with path.open("rb") as file:
            row.image.save(path.name, File(file))
        count += 1
    write(f"{count} pictures added.")
