import { useEffect, useRef, useState } from "react";

const INITIAL_ASSISTANT_MSG = {
  id: "welcome",
  role: "assistant",
  content:
    "¡Hola! Soy el Agente Técnico de Andes Motor. Puedo consultar manuales de fabricante, revisar el historial por placa, verificar precios de combustible o agendar una cita con confirmación a tu correo.",
};

const SUGGESTION_CHIPS = [
  "¿Cada cuánto cambio el aceite?",
  "Precio gasolina hoy",
  "Agendar cita",
];

export default function AgentDrawer({
  isOpen,
  onToggle,
  onResetSignal,
  pendingPrompt,
  onConsumePendingPrompt,
  onAgentReply,
}) {
  const [messages, setMessages] = useState([INITIAL_ASSISTANT_MSG]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [sessionId] = useState(() => {
    const existing = sessionStorage.getItem("autotaller_session_id");
    if (existing) return existing;
    const generated = crypto.randomUUID();
    sessionStorage.setItem("autotaller_session_id", generated);
    return generated;
  });

  const endRef = useRef(null);
  const inputRef = useRef(null);

  useEffect(() => {
    if (isOpen) {
      endRef.current?.scrollIntoView({ behavior: "smooth" });
      inputRef.current?.focus();
    }
  }, [messages, loading, isOpen]);

  useEffect(() => {
    if (onResetSignal > 0) {
      setMessages([INITIAL_ASSISTANT_MSG]);
      setInput("");
      fetch("/reset", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: sessionId }),
      }).catch(() => {});
    }
  }, [onResetSignal, sessionId]);

  const sendMessage = async (rawText) => {
    const text = rawText.trim();
    if (!text || loading) return;

    const userMsg = {
      id: `${Date.now()}-user`,
      role: "user",
      content: text,
    };

    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setLoading(true);

    try {
      const response = await fetch("/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          session_id: sessionId,
          message: text,
        }),
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || "No se pudo procesar tu consulta.");
      }

      setMessages((prev) => [
        ...prev,
        {
          id: `${Date.now()}-assistant`,
          role: "assistant",
          content: data.reply || "No recibí respuesta del agente.",
        },
      ]);

      onAgentReply?.();
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          id: `${Date.now()}-error`,
          role: "assistant",
          content:
            err.message ||
            "Ocurrió un problema de conexión con el servidor. Intenta nuevamente en unos segundos.",
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (pendingPrompt && isOpen) {
      if (pendingPrompt.autoSend) {
        sendMessage(pendingPrompt.text);
      } else {
        setInput(pendingPrompt.text);
        inputRef.current?.focus();
      }
      onConsumePendingPrompt();
    }
  }, [pendingPrompt, isOpen]);

  const handleResetClick = async () => {
    setMessages([INITIAL_ASSISTANT_MSG]);
    setInput("");
    try {
      await fetch("/reset", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: sessionId }),
      });
    } catch {
      // Ignora error de red al limpiar sesión local
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    sendMessage(input);
  };

  return (
    <>
      {isOpen && (
        <aside
          id="assistant-drawer"
          className="fixed right-4 sm:right-6 bottom-24 w-[370px] max-w-[calc(100vw-2rem)] h-[500px] max-h-[calc(100vh-120px)] bg-white z-50 shadow-2xl rounded-2xl border border-stone-200/80 flex flex-col overflow-hidden transition-all duration-200"
        >
          {/* Header */}
          <div className="px-6 py-4 border-b border-[#E7E5E4] flex items-center justify-between flex-shrink-0">
            <div className="flex items-center gap-2.5">
              <span className="relative flex h-2.5 w-2.5">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75" />
                <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-emerald-500" />
              </span>
              <h2 className="font-display font-semibold text-sm text-stone-900">
                Agente Técnico Andes Motor
              </h2>
            </div>

            <div className="flex items-center gap-1">
              <button
                type="button"
                onClick={handleResetClick}
                title="Reiniciar conversación"
                className="p-1.5 rounded-lg text-stone-400 hover:text-stone-700 hover:bg-stone-100 transition-colors cursor-pointer"
              >
                <span className="material-symbols-outlined text-[18px]">
                  refresh
                </span>
              </button>
              <button
                type="button"
                onClick={onToggle}
                title="Cerrar panel"
                className="p-1.5 rounded-lg text-stone-400 hover:text-stone-700 hover:bg-stone-100 transition-colors cursor-pointer"
              >
                <span className="material-symbols-outlined text-[20px]">
                  close
                </span>
              </button>
            </div>
          </div>

          {/* Messages */}
          <div
            id="chat-messages"
            className="flex-1 p-5 space-y-4 overflow-y-auto bg-[#FAFAF9]/50"
          >
            {messages.map((msg, idx) => (
              <div key={msg.id} className="space-y-3">
                {msg.role === "assistant" ? (
                  <div className="flex items-start gap-3">
                    <div className="w-8 h-8 rounded-full bg-stone-900 text-white flex items-center justify-center flex-shrink-0">
                      <span className="material-symbols-outlined text-[16px]">
                        smart_toy
                      </span>
                    </div>
                    <div className="bg-white border border-[#E7E5E4] rounded-2xl rounded-tl-sm p-3.5 text-sm text-stone-700 leading-relaxed shadow-xs whitespace-pre-wrap break-words">
                      {msg.content}
                    </div>
                  </div>
                ) : (
                  <div className="flex justify-end">
                    <div className="bg-[#EA580C] text-white rounded-2xl rounded-tr-sm px-4 py-2.5 text-sm leading-relaxed max-w-[85%] whitespace-pre-wrap break-words shadow-xs">
                      {msg.content}
                    </div>
                  </div>
                )}

                {idx === 0 && messages.length === 1 && (
                  <div className="flex flex-wrap gap-2 pl-11">
                    {SUGGESTION_CHIPS.map((chip) => (
                      <button
                        key={chip}
                        type="button"
                        onClick={() => sendMessage(chip)}
                        className="px-3 py-1.5 rounded-full bg-white border border-[#E7E5E4] hover:border-[#EA580C] hover:text-[#EA580C] text-xs font-medium text-stone-700 transition-colors cursor-pointer"
                      >
                        {chip}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            ))}

            {loading && (
              <div className="flex items-start gap-3">
                <div className="w-8 h-8 rounded-full bg-stone-900 text-white flex items-center justify-center flex-shrink-0">
                  <span className="material-symbols-outlined text-[16px]">
                    smart_toy
                  </span>
                </div>
                <div className="bg-white border border-[#E7E5E4] rounded-2xl rounded-tl-sm px-4 py-3 text-xs text-stone-500 italic">
                  escribiendo…
                </div>
              </div>
            )}
            <div ref={endRef} />
          </div>

          {/* Input */}
          <div className="p-4 border-t border-[#E7E5E4] bg-white flex-shrink-0">
            <form onSubmit={handleSubmit} className="flex items-center gap-2">
              <input
                ref={inputRef}
                type="text"
                autoComplete="off"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                disabled={loading}
                placeholder="Escribe tu consulta o agenda una cita por correo..."
                className="flex-1 rounded-xl border border-[#E7E5E4] bg-[#FAFAF9] px-4 py-2.5 text-sm text-stone-900 placeholder-stone-400 focus:border-[#EA580C] focus:bg-white focus:outline-none transition-colors disabled:opacity-60"
              />
              <button
                type="submit"
                disabled={loading || !input.trim()}
                className="w-10 h-10 rounded-xl bg-[#EA580C] hover:bg-[#C2410C] disabled:opacity-50 text-white flex items-center justify-center transition-colors flex-shrink-0 cursor-pointer"
              >
                <span className="material-symbols-outlined text-[18px]">
                  send
                </span>
              </button>
            </form>
          </div>
        </aside>
      )}

      {/* Floating Launcher Button */}
      <button
        id="assistant-floating-btn"
        type="button"
        onClick={onToggle}
        title={isOpen ? "Cerrar Agente Técnico" : "Abrir Agente Técnico"}
        className="fixed bottom-6 right-6 w-14 h-14 rounded-full bg-[#EA580C] hover:bg-[#C2410C] shadow-lg flex items-center justify-center text-white transition-all duration-200 z-50 cursor-pointer focus:outline-none"
      >
        <span className="material-symbols-outlined text-[24px]">
          {isOpen ? "close" : "chat"}
        </span>
      </button>
    </>
  );
}
