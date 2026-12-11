"""Upload size guard: Lambda accepts 6 MB per invocation and API Gateway sends files in base64."""

from typing import Final

from fastapi import UploadFile

MAX_FILE_BYTES: Final = 4 * 1024 * 1024


class FileTooLarge(Exception):
    pass


def read_upload(file: UploadFile) -> bytes:
    content = file.file.read(MAX_FILE_BYTES + 1)
    if len(content) > MAX_FILE_BYTES:
        raise FileTooLarge(f"the file exceeds the {MAX_FILE_BYTES // (1024 * 1024)} MB limit")
    return content
