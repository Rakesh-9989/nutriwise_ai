import { Fragment, useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  ArrowRight,
  Plus,
  Sparkles,
  User,
  X,
} from "lucide-react";
import {
  askNutritionDoubt,
  clearChatHistory,
  fetchChatHistory,
} from "../../services/dietService";

const QUICK_QUESTIONS = [
  "Can I eat oats with my health profile?",
  "Which foods should I avoid with my prescription?",
  "How much water should I drink daily?",
  "Suggest high-protein meal options for me",
];

function renderInlineBold(text) {
  const parts = text.split(/(\*\*[^*]+\*\*)/g);
  return parts.map((part, idx) => {
    if (part.startsWith("**") && part.endsWith("**")) {
      return <strong key={idx}>{part.slice(2, -2)}</strong>;
    }
    return <Fragment key={idx}>{part}</Fragment>;
  });
}

function FormattedMessage({ content }) {
  const blocks = (content || "").split(/\n\n+/);
  return (
    <div className="agy-rich-content">
      {blocks.map((block, bIdx) => {
        const lines = block.split("\n").filter((l) => l.trim() !== "");
        const hasBullets = lines.some((l) => l.trim().startsWith("- "));
        if (!hasBullets) {
          return (
            <p key={bIdx} className="agy-para">
              {lines.map((line, lIdx) => (
                <Fragment key={lIdx}>
                  {renderInlineBold(line)}
                  {lIdx < lines.length - 1 && <br />}
                </Fragment>
              ))}
            </p>
          );
        }

        const headingLines = [];
        const bulletLines = [];
        for (const line of lines) {
          if (line.trim().startsWith("- ")) {
            bulletLines.push(line.trim().slice(2));
          } else {
            headingLines.push(line);
          }
        }
        return (
          <div key={bIdx} className="agy-section">
            {headingLines.map((h, hIdx) => (
              <div key={hIdx} className="agy-section-title">
                {renderInlineBold(h)}
              </div>
            ))}
            {bulletLines.length > 0 && (
              <ul className="agy-list">
                {bulletLines.map((item, iIdx) => (
                  <li key={iIdx}>{renderInlineBold(item)}</li>
                ))}
              </ul>
            )}
          </div>
        );
      })}
    </div>
  );
}

function NutritionChatBox({ compact = false, onClose = null }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [showPrompts, setShowPrompts] = useState(false);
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
    setShowPrompts(false);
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

  const handleNewChat = async () => {
    setError("");
    try {
      await clearChatHistory();
      setMessages([]);
    } catch {
      setError("Failed to start a new conversation.");
    }
  };

  return (
    <div className={`agy-pane ${compact ? "agy-pane-side" : ""}`}>
      <div className="agy-pane-topbar">
        <div className="agy-pane-title">
          <Sparkles size={16} className="agy-accent-icon" />
          <span>May I Help You · NutriWise</span>
        </div>
        <div className="agy-pane-actions">
          <button
            type="button"
            className="agy-topbar-btn"
            title="New conversation"
            onClick={handleNewChat}
          >
            <Plus size={16} />
          </button>
          {onClose && (
            <button
              type="button"
              className="agy-topbar-btn"
              title="Close May I Help You"
              onClick={onClose}
            >
              <X size={16} />
            </button>
          )}
        </div>
      </div>

      <div className="agy-pane-body">
        {loading ? (
          <p className="agy-pane-muted">Loading May I Help You...</p>
        ) : messages.length === 0 ? (
          <div className="agy-pane-empty">
            <div className="agy-pane-orb">
              <Sparkles size={20} />
            </div>
            <h4>May I Help You?</h4>
            <p>
              Ask doubts about your diet plan, food nutrition, allergies, or
              confirmed doctor prescription.
            </p>
            <div className="agy-pane-prompts">
              {QUICK_QUESTIONS.map((q) => (
                <button
                  key={q}
                  type="button"
                  className="agy-pane-prompt-btn"
                  onClick={() => sendQuestion(q)}
                  disabled={sending}
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <>
            {messages.map((msg) => (
              <div
                key={msg.id}
                className={`agy-entry ${
                  msg.role === "user" ? "agy-entry-user" : "agy-entry-assistant"
                }`}
              >
                <div className="agy-entry-meta">
                  {msg.role === "user" ? (
                    <>
                      <User size={13} />
                      <span>You</span>
                    </>
                  ) : (
                    <>
                      <Sparkles size={13} className="agy-accent-icon" />
                      <span>May I Help You</span>
                    </>
                  )}
                </div>

                {msg.safety_flags?.length > 0 && (
                  <div className="agy-pane-safety">
                    <AlertTriangle size={14} />
                    <span>{msg.safety_flags.join(" · ")}</span>
                  </div>
                )}

                {msg.role === "user" ? (
                  <p className="agy-entry-user-text">{msg.message}</p>
                ) : (
                  <FormattedMessage content={msg.message} />
                )}
              </div>
            ))}

            {sending && (
              <div className="agy-entry agy-entry-assistant">
                <div className="agy-entry-meta">
                  <Sparkles size={13} className="agy-accent-icon" />
                  <span>May I Help You</span>
                </div>
                <div className="agy-pane-thinking">
                  <span className="agy-dot-light" />
                  <span className="agy-dot-light" />
                  <span className="agy-dot-light" />
                  <span>Analyzing your health profile...</span>
                </div>
              </div>
            )}
          </>
        )}
        <div ref={bottomRef} />
      </div>

      <div className="agy-pane-footer">
        {showPrompts && (
          <div className="agy-popover-prompts">
            {QUICK_QUESTIONS.map((q) => (
              <button
                key={q}
                type="button"
                className="agy-pane-prompt-btn"
                onClick={() => sendQuestion(q)}
                disabled={sending}
              >
                {q}
              </button>
            ))}
          </div>
        )}

        {error && <div className="alert alert-error">{error}</div>}

        <form onSubmit={handleSubmit} className="agy-composer-box">
          <input
            type="text"
            placeholder="May I help you with your diet, allergies, or prescription?"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={sending}
            required
          />
          <div className="agy-composer-bar">
            <div className="agy-composer-left">
              <button
                type="button"
                className="agy-plus-btn"
                title="Suggested doubts"
                onClick={() => setShowPrompts((prev) => !prev)}
              >
                <Plus size={15} />
              </button>
              <span className="agy-model-badge">
                <Sparkles size={13} className="agy-accent-icon" />
                <span>NutriWise Health AI</span>
              </span>
            </div>
            <button
              type="submit"
              className="agy-circle-send"
              aria-label="Send question"
              disabled={sending || !input.trim()}
            >
              <ArrowRight size={15} />
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

export default NutritionChatBox;
