from __future__ import annotations

from datetime import datetime
from pathlib import Path
import re
from typing import Any

from app.config import BASE_DIR


class WriterTool:
    name = "document_writer"
    description = (
        "Genera y guarda documentos operativos del agente, como reportes, "
        "resumenes, respuestas formales o borradores tecnicos."
    )

    def __init__(self) -> None:
        self.output_dir = BASE_DIR / "output"
        self.output_dir.mkdir(parents=True, exist_ok=True)

    async def run(
        self,
        title: str,
        content: str,
        file_name: str | None = None,
        extension: str = "md",
    ) -> dict[str, Any]:
        safe_extension = self._normalize_extension(extension)
        safe_name = self._slugify(file_name or title or "documento")
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")

        final_name = f"{timestamp}-{safe_name}.{safe_extension}"
        file_path = self.output_dir / final_name

        normalized_title = title.strip() or "Documento"
        normalized_content = content.strip()

        if safe_extension == "md":
            final_text = f"# {normalized_title}\n\n{normalized_content}\n"
        else:
            final_text = f"{normalized_title}\n\n{normalized_content}\n"

        file_path.write_text(final_text, encoding="utf-8")

        return {
            "tool": self.name,
            "title": normalized_title,
            "file_path": str(file_path),
            "file_name": final_name,
            "extension": safe_extension,
            "characters_written": len(final_text),
            "preview": final_text[:500],
        }

    def _normalize_extension(self, extension: str) -> str:
        cleaned = str(extension or "md").strip().lower().lstrip(".")
        return cleaned or "md"

    def _slugify(self, value: str) -> str:
        text = str(value or "").strip().lower()
        text = re.sub(r"[^a-z0-9]+", "-", text)
        text = re.sub(r"-{2,}", "-", text).strip("-")
        return text or "documento"


writer_tool = WriterTool()
