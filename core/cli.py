"""Interfaz de línea de comandos para probar el chatbot RAG en terminal."""

import logging
import os

from core.chatbot import responder
from core.config import HISTORY_TURNS


def main() -> None:
    """Ejecuta un bucle interactivo de chat en terminal."""
    log_level = os.getenv("LOG_LEVEL", "WARNING").upper()
    logging.basicConfig(
        level=getattr(logging, log_level, logging.WARNING),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    historial: list[dict] = []
    max_messages = HISTORY_TURNS * 2

    print("Asistente del Taller Mecánico (CLI)")
    print("Comandos: /reset para limpiar historial, /salir para terminar.\n")

    while True:
        try:
            entrada = input("Tú: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nHasta luego.")
            break

        if not entrada:
            continue

        comando = entrada.lower()
        if comando in {"/salir", "/exit", "salir"}:
            print("Hasta luego.")
            break

        if comando == "/reset":
            historial.clear()
            print("Bot: Historial reiniciado.\n")
            continue

        respuesta = responder(entrada, historial)
        print(f"Bot: {respuesta}\n")

        historial.append({"role": "user", "content": entrada})
        historial.append({"role": "assistant", "content": respuesta})
        if len(historial) > max_messages:
            historial = historial[-max_messages:]


if __name__ == "__main__":
    main()
