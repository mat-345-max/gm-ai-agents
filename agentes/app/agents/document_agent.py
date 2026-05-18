from __future__ import annotations

from app.models.agent_models import MemorySnapshot, ToolExecution
from app.tools.writer_tool import writer_tool


class DocumentAgent:
    name = "DocumentAgent"

    async def handle(
        self,
        session_id: str,
        user_message: str,
        memory: MemorySnapshot,
        title: str = "",
        file_name: str | None = None,
        extension: str = "md",
        content: str = "",
    ) -> dict:
        final_title = title.strip() or f"Reporte sesion {session_id}"

        if not content.strip():
            lines = [
                "## Objetivo",
                user_message.strip(),
                "",
                "## Resumen de contexto",
                memory.summary.strip() or "No existe un resumen previo de la sesion.",
                "",
                "## Ultimos intercambios",
            ]
            for item in memory.turns[-6:]:
                lines.append(f"- {item.role}: {item.content}")
            final_content = "\n".join(lines).strip()
        else:
            final_content = content.strip()

        result = await writer_tool.run(
            title=final_title,
            content=final_content,
            file_name=file_name,
            extension=extension,
        )

        answer = (
            "Documento generado correctamente.\n\n"
            f"Archivo: {result.get('file_name', 'sin_nombre')}\n"
            f"Ruta: {result.get('file_path', 'sin_ruta')}\n"
            f"Caracteres escritos: {result.get('characters_written', 0)}"
        )

        tool_log = ToolExecution(
            tool_name=writer_tool.name,
            tool_input={
                "title": final_title,
                "file_name": file_name,
                "extension": extension,
            },
            tool_output=str(result)[:4000],
            success=True,
        )

        return {
            "agent": self.name,
            "answer": answer,
            "next_action": "done",
            "tools_used": [tool_log],
            "notes": [
                "Se genero un documento desde DocumentAgent.",
                "La salida fue guardada en la carpeta output.",
            ],
        }


document_agent = DocumentAgent()