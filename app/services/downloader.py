import gdown


def download_from_gdrive(url: str, output_path: str) -> str:
    gdown.download(url, output=output_path, quiet=False)
    return output_path
