import { useEffect, useRef, useState } from "react";
import { AlertTriangle, Bot, Send, Trash2, User } from "lucide-react";
import {
  askNutritionDoubt,
  clearChatHistory,
  fetchChatHistory,
} from "../../services/dietService";

const QUICK_QUESTIONS = [
  "Can I eat oats with my health profile?",
  "Which foods should I avoid with my prescription?",
  "How much water should I drink daily?",
  "Suggest a healthy evening snack for me",
];

function NutritionChatBox({ compact = false }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const bottomRef = useRef(null);

  useEffect(() => {
    let active = true;
    fetchChatHistory()
      .then((res) => {
        if (active) setMessages(res?.messages || []);
      })
      .catch(() => {
        if (active) setError("Could not load chat history.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sending]);

  const sendQuestion = async (text) => {
    const trimmed = text.trim();
    if (!trimmed || sending) return;
    setError("");
    setSending(true);
    try {
      const res = await askNutritionDoubt(trimmed);
      setMessages((prev) => [
        ...prev,
        res.user_message,
        res.assistant_message,
      ]);
      setInput("");
    } catch (err) {
      setError(
        err.response?.data?.detail || "Unable to get a reply right now."
      );
    } finally {
      setSending(false);
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    sendQuestion(input);
  };

  const handleClear = async () => {
    setError("");
    try {
      await clearChatHistory();
      setMessages([]);
    } catch {
      setError("Failed to clear chat history.");
    }
  };

  return (
    <div className={`chat-board ${compact ? "chat-board-compact" : ""}`}>
      <div className="chat-board-header">
        <div className="inline-icon">
          <Bot size={20} />
          <div>
            <h3>NutriWise AI Doubt Assistant</h3>
            <p>Ask doubts about foods, allergies, meals, or your prescription</p>
          </div>
        </div>
        {messages.length > 0 && (
          <button
            type="button"
            className="btn-icon"
            title="Clear chat history"
            onClick={handleClear}
          >
            <Trash2 size={15} />
          </button>
        )}
      </div>

      <div className="quick-chips">
        {QUICK_QUESTIONS.map((q) => (
          <button
            key={q}
            type="button"
            className="chip-btn"
            onClick={() => sendQuestion(q)}
            disabled={sending}
          >
            {q}
          </button>
        ))}
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      <div className="chat-messages">
        {loading ? (
          <p className="muted">Loading conversation...</p>
        ) : messages.length === 0 ? (
          <div className="chat-empty">
            <Bot size={26} />
            <p>
              Ask any nutrition or diet doubt below! I will answer using your
              saved health profile, confirmed prescription, and meal plan.
            </p>
          </div>
        ) : (
          messages.map((msg) => (
            <div
              key={msg.id}
              className={`chat-bubble ${
                msg.role === "user" ? "chat-user" : "chat-assistant"
              }`}
            >
              <div className="chat-bubble-meta">
                {msg.role === "user" ? <User size={14} /> : <Bot size={14} />}
                <span>{msg.role === "user" ? "You" : "NutriWise AI"}</span>
              </div>

              {msg.safety_flags?.length > 0 && (
                <div className="chat-safety-flags">
                  <AlertTriangle size={14} />
                  <span>{msg.safety_flags.join(" · ")}</span>
                </div>
              )}

              <p className="chat-text">{msg.message}</p>
            </div>
          ))
        )}
        {sending && (
          <div className="chat-bubble chat-assistant">
            <div className="chat-bubble-meta">
              <Bot size={14} />
              <span>NutriWise AI</span>
            </div>
            <p className="chat-text">Thinking based on your profile...</p>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      <form onSubmit={handleSubmit} className="chat-input-row">
        <input
          type="text"
          placeholder="Ask your diet or nutrition doubt..."
          value={input}
          onChange={(e) => setInput(e.target.value)}
          disabled={sending}
          required
        />
        <button type="submit" className="btn btn-primary" disabled={sending}>
          <Send size={16} />
          <span>{sending ? "Sending" : "Ask"}</span>
        </button>
      </form>
    </div>
  );
}

export default NutritionChatBox;
