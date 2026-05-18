from __future__ import annotations

import uuid

import httpx


BASE_URL = "http://127.0.0.1:8011"
DEFAULT_USER_NAME = "Usuario Demo"
DEFAULT_USER_EMAIL = "demo@gmcomponents.cl"


HELP_TEXT = """
Comandos disponibles:
  /faq                Cambia al modo FAQ
  /faq <pregunta>     Envia una pregunta al FAQ
  /rec                Inicia modo recomendaciones por pasos
  /rec <mensaje>      Inicia recomendacion con una necesidad inicial
  /cat                Cambia al modo catalogo
  /cat <mensaje>      Envia una consulta de catalogo
  /doc                Cambia al modo documento
  /doc <mensaje>      Envia una solicitud de documento
  /debug on           Activa modo debug
  /debug off          Activa modo LLM mejorado
  /memoria            Muestra memoria de la sesion actual
  /persistir          Guarda memoria en archivo JSON
  /clear              Limpia memoria de la sesion actual
  /sesion nueva       Crea una sesion nueva
  /estado             Muestra estado actual
  /help               Muestra esta ayuda
  /salir              Cierra la consola
"""


class RecommendationConversation:
    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.step = "need"
        self.need = ""
        self.budget: int | None = None
        self.brand = ""
        self.use_case = ""
        self.priority = ""

    def is_active(self) -> bool:
        return self.step in {"need", "budget", "brand", "use", "priority"}

    def start(self, initial_need: str = "") -> str:
        self.reset()

        if initial_need.strip():
            self.need = initial_need.strip()
            self.step = "budget"
            return "Perfecto. Ahora dime tu presupuesto en CLP."

        return "Modo recomendaciones activado. Primero dime que componente necesitas."

    def consume(self, raw: str) -> tuple[str, str | None, dict]:
        text = raw.strip()

        if self.step == "need":
            if not text:
                return "Primero dime que componente necesitas.", None, {}

            self.need = text
            self.step = "budget"
            return "Perfecto. Ahora dime tu presupuesto en CLP.", None, {}

        if self.step == "budget":
            budget = parse_budget(text)
            if budget is None:
                return "Necesito un presupuesto numerico en CLP. Ejemplo: 450000", None, {}

            self.budget = budget
            self.step = "brand"
            return "Bien. Ahora dime si prefieres alguna marca, o escribe sin preferencia.", None, {}

        if self.step == "brand":
            self.brand = text or "sin preferencia"
            self.step = "use"
            return "Perfecto. Ahora dime el uso principal: gaming, oficina, edicion, diseno grafico o general.", None, {}

        if self.step == "use":
            if not text:
                return "Dime el uso principal para ajustar mejor la recomendacion.", None, {}

            self.use_case = text
            self.step = "priority"
            return "Entendido. Por ultimo, dime tu prioridad: calidad, precio o calidad/precio.", None, {}

        if self.step == "priority":
            if not text:
                return "Dime tu prioridad: calidad, precio o calidad/precio.", None, {}

            self.priority = text
            self.step = "done"
            message = self.build_final_message()
            metadata = {
                "force_intent": "recommendation",
                "budget": self.budget,
            }
            return "Generando recomendacion con los datos entregados...", message, metadata

        return "La recomendacion ya termino. Usa /rec para iniciar otra.", None, {}

    def build_final_message(self) -> str:
        return (
            f"Necesito recomendacion para: {self.need}. "
            f"Presupuesto CLP: {self.budget}. "
            f"Marca preferida: {self.brand or 'sin preferencia'}. "
            f"Uso principal: {self.use_case or 'general'}. "
            f"Prioridad: {self.priority or 'calidad/precio'}."
        )


def parse_budget(value: str) -> int | None:
    digits = "".join(ch for ch in str(value or "") if ch.isdigit())
    if not digits:
        return None

    budget = int(digits)
    return budget if budget > 0 else None


def new_session_id() -> str:
    return f"sesion-{uuid.uuid4().hex[:8]}"


def build_metadata(mode: str) -> dict:
    if mode == "faq":
        return {
            "force_intent": "faq",
            "user_name": DEFAULT_USER_NAME,
            "user_email": DEFAULT_USER_EMAIL,
        }
    if mode == "recommendation":
        return {"force_intent": "recommendation"}
    if mode == "catalog":
        return {"force_intent": "catalog"}
    if mode == "document":
        return {"force_intent": "document"}
    return {}


def check_health(client: httpx.Client) -> None:
    response = client.get(f"{BASE_URL}/health")
    response.raise_for_status()
    data = response.json()
    print("Conectado al servicio de agentes.")
    print(f"- service: {data.get('service')}")
    print(f"- environment: {data.get('environment')}")
    print(f"- groq_enabled: {data.get('groq_enabled')}")
    print("")


def send_message(
    client: httpx.Client,
    session_id: str,
    mode: str,
    debug_mode: bool,
    message: str,
    metadata_override: dict | None = None,
) -> None:
    metadata = metadata_override if metadata_override is not None else build_metadata(mode)
    payload = {
        "session_id": session_id,
        "user_message": message,
        "debug": debug_mode,
        "metadata": metadata,
    }

    response = client.post(f"{BASE_URL}/agent/run", json=payload)
    response.raise_for_status()
    data = response.json()

    print("\nIA:")
    print(data.get("answer", "(sin respuesta)"))

    trace = data.get("trace") or {}
    participants = trace.get("participants") or []
    if participants:
        print("\nAgentes participantes:")
        for item in participants:
            print(f"- {item}")

    if trace.get("intent"):
        print(f"\nIntent detectado: {trace.get('intent')}")

    tool_names = trace.get("tool_names") or []
    if tool_names:
        print("Herramientas usadas:")
        for item in tool_names:
            print(f"- {item}")

    print(f"Memoria usada: {'si' if trace.get('memory_used') else 'no'}")

    notes = trace.get("notes") or []
    if notes:
        print("\nFlujo:")
        for note in notes:
            print(f"- {note}")

    next_action = data.get("next_action")
    if next_action:
        print(f"\nSiguiente accion: {next_action}")

    print("")


def show_memory(client: httpx.Client, session_id: str) -> None:
    response = client.get(f"{BASE_URL}/agent/memory/{session_id}")
    response.raise_for_status()
    data = response.json()

    print("\nMemoria actual:")
    print(f"- session_id: {data.get('session_id')}")
    print(f"- summary: {data.get('summary') or '(sin resumen)'}")

    turns = data.get("turns") or []
    if turns:
        print("- ultimos mensajes:")
        for item in turns[-8:]:
            print(f"  [{item.get('role', '?')}] {item.get('content', '')}")
    else:
        print("- sin mensajes guardados")
    print("")


def persist_memory(client: httpx.Client, session_id: str) -> None:
    response = client.post(f"{BASE_URL}/agent/memory/{session_id}/persist")
    response.raise_for_status()
    data = response.json()

    print("\nMemoria persistida:")
    print(f"- session_id: {data.get('session_id')}")
    print(f"- path: {data.get('path')}")
    print("")


def clear_memory(client: httpx.Client, session_id: str) -> None:
    response = client.delete(f"{BASE_URL}/agent/memory/{session_id}")
    response.raise_for_status()
    print("\nMemoria limpiada.\n")


def main() -> None:
    session_id = new_session_id()
    current_mode = "faq"
    debug_mode = True
    recommendation_flow = RecommendationConversation()

    print("GM Agentes Console")
    print("Escribe /help para ver comandos.\n")

    with httpx.Client(timeout=30.0) as client:
        try:
            check_health(client)
        except Exception as error:
            print("No fue posible conectar con el backend de agentes.")
            print(f"Detalle: {error}")
            return

        while True:
            prompt = f"[{current_mode} | {'debug' if debug_mode else 'llm'} | {session_id}] > "
            raw = input(prompt).strip()

            if not raw:
                continue
            if raw == "/salir":
                print("Cerrando consola.")
                break
            if raw == "/help":
                print(HELP_TEXT)
                continue
            if raw == "/estado":
                print("")
                print(f"Modo actual: {current_mode}")
                print(f"Debug: {debug_mode}")
                print(f"Sesion: {session_id}")
                if current_mode == "recommendation":
                    print(f"Paso recomendacion: {recommendation_flow.step}")
                print("")
                continue
            if raw == "/memoria":
                show_memory(client, session_id)
                continue
            if raw == "/persistir":
                persist_memory(client, session_id)
                continue
            if raw == "/clear":
                clear_memory(client, session_id)
                continue
            if raw == "/sesion nueva":
                session_id = new_session_id()
                recommendation_flow.reset()
                print(f"\nSesion nueva creada: {session_id}\n")
                continue
            if raw == "/debug on":
                debug_mode = True
                print("\nModo debug activado.\n")
                continue
            if raw == "/debug off":
                debug_mode = False
                print("\nModo LLM activado.\n")
                continue

            if raw.startswith("/faq"):
                current_mode = "faq"
                recommendation_flow.reset()
                content = raw[4:].strip()
                if not content:
                    print("\nModo FAQ activado.\n")
                    continue
                send_message(client, session_id, current_mode, debug_mode, content)
                continue

            if raw.startswith("/rec"):
                current_mode = "recommendation"
                content = raw[4:].strip()
                print(f"\nIA:\n{recommendation_flow.start(content)}\n")
                continue

            if raw.startswith("/cat"):
                current_mode = "catalog"
                recommendation_flow.reset()
                content = raw[4:].strip()
                if not content:
                    print("\nModo catalogo activado.\n")
                    continue
                send_message(client, session_id, current_mode, debug_mode, content)
                continue

            if raw.startswith("/doc"):
                current_mode = "document"
                recommendation_flow.reset()
                content = raw[4:].strip()
                if not content:
                    print("\nModo documento activado.\n")
                    continue
                send_message(client, session_id, current_mode, debug_mode, content)
                continue

            if current_mode == "recommendation" and recommendation_flow.is_active():
                assistant_message, final_message, metadata = recommendation_flow.consume(raw)
                print(f"\nIA:\n{assistant_message}\n")
                if final_message:
                    send_message(
                        client=client,
                        session_id=session_id,
                        mode="recommendation",
                        debug_mode=debug_mode,
                        message=final_message,
                        metadata_override=metadata,
                    )
                    recommendation_flow.reset()
                continue

            send_message(client, session_id, current_mode, debug_mode, raw)


if __name__ == "__main__":
    main()
