"""Export DOCX files to PDF with LibreOffice, used for the acceptance screenshots."""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path


def find_soffice() -> str | None:
    """Locate the LibreOffice executable; SOFFICE_BIN wins, then PATH."""
    env = os.environ.get("SOFFICE_BIN")
    if env and Path(env).is_file():
        return env
    for name in ("soffice", "soffice.com", "soffice.exe", "libreoffice"):
        found = shutil.which(name)
        if found:
            return found
    return None


def convert_to_pdf(docx_path: Path, out_dir: Path, timeout: int = 300) -> Path:
    """Convert one DOCX to PDF in out_dir and return the PDF path."""
    executable = find_soffice()
    if executable is None:
        raise RuntimeError(
            "LibreOffice not found. Install LibreOffice and set SOFFICE_BIN to its soffice executable "
            "to rebuild the DOCX previews; the committed PDF and screenshots stay valid without it."
        )
    out_dir.mkdir(parents=True, exist_ok=True)
    profile = Path(tempfile.mkdtemp(prefix="meridian-lo-profile-"))
    command = [
        executable,
        "--headless",
        "--norestore",
        "--nolockcheck",
        "--nodefault",
        "--nofirststartwizard",
        "-env:UserInstallation=" + profile.as_uri(),
        "--convert-to",
        "pdf:writer_pdf_Export",
        "--outdir",
        str(out_dir),
        str(docx_path),
    ]
    try:
        completed = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
    finally:
        shutil.rmtree(profile, ignore_errors=True)
    pdf_path = out_dir / (docx_path.stem + ".pdf")
    if completed.returncode != 0 or not pdf_path.is_file():
        raise RuntimeError("LibreOffice conversion failed: " + (completed.stderr or completed.stdout))
    return pdf_path


if __name__ == "__main__":
    import sys

    source = Path(sys.argv[1])
    target_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else source.parent
    print(convert_to_pdf(source, target_dir))
