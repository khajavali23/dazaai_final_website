"""Sends private files to the browser."""
import mimetypes
import re

from django.http import FileResponse, HttpResponse, StreamingHttpResponse

CHUNK = 512 * 1024


def send_download(file, filename):
    """The browser saves the file."""
    return FileResponse(file.open("rb"), as_attachment=True, filename=filename)


def send_video(request, file):
    """
    The browser plays the file. It asks for one piece at a time, so the student
    can jump to any minute. Safari does not play a video without this.
    """
    size = file.size
    kind = mimetypes.guess_type(file.name)[0] or "application/octet-stream"
    start, end, status = 0, size - 1, 200

    asked = re.fullmatch(r"bytes=(\d*)-(\d*)", request.headers.get("Range", ""))
    if asked and any(asked.groups()):
        first, last = asked.groups()
        if first:
            start = int(first)
            end = min(int(last), size - 1) if last else size - 1
        else:  # "bytes=-500" means the last 500 bytes
            start = max(size - int(last), 0)
        if start > end:
            return HttpResponse(status=416, headers={"Content-Range": f"bytes */{size}"})
        status = 206

    response = StreamingHttpResponse(
        read_piece(file, start, end - start + 1), status=status, content_type=kind
    )
    response["Accept-Ranges"] = "bytes"
    response["Content-Length"] = end - start + 1
    response["Cache-Control"] = "private, no-store"  # no copy stays on the computer
    if status == 206:
        response["Content-Range"] = f"bytes {start}-{end}/{size}"
    return response


def read_piece(file, start, length):
    with file.storage.open(file.name, "rb") as source:
        source.seek(start)
        while length > 0:
            data = source.read(min(CHUNK, length))
            if not data:
                break
            length -= len(data)
            yield data
