import os

import gdown


def download_from_gdrive(url: str, output_path: str) -> str:
    result = gdown.download(url, output=output_path, quiet=False)
    if not result or not os.path.exists(output_path) \
            or os.path.getsize(output_path) == 0:
        raise RuntimeError("Не удалось скачать файл с Google Drive")
    return output_path
