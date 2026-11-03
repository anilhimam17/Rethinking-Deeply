from pathlib import Path
from zipfile import ZipFile

import shutil


def compress_submission(agent_root_path: Path, submission_dir: Path) -> Path:
    """Compresses a directory with root path and returns the path to the compressed file."""
    if agent_root_path.exists():
        archive_path_str = shutil.make_archive(
            base_name=str(submission_dir),
            format="zip",
            root_dir=agent_root_path
        )
        return Path(archive_path_str)
    else:
        raise FileNotFoundError


def traverse_zipfile(zipfile_path: Path) -> None:
    """Traverses a compressed zip file."""
    if zipfile_path.exists() and zipfile_path.is_file():
        with ZipFile(zipfile_path, "r") as zf:
            infos = zf.infolist()
    else:
        raise FileNotFoundError

    total_size = 0
    for file_info in infos:
        total_size += file_info.file_size
        file_name = Path(file_info.filename).stem
        print(f"{file_name} @ {file_info.file_size}")
    print(f"\n\nTotal Size: {total_size}")
