import { CheckCircle2, Circle } from "lucide-react";
import { evaluatePasswordStrength } from "../../utils/passwordValidation";

function PasswordStrengthChecklist({ password = "", className = "" }) {
  const { rules, metCount, isValid } = evaluatePasswordStrength(password);
  const hasInput = Boolean(password && password.length > 0);

  return (
    <div className={`pw-rules-box ${className}`.trim()} aria-live="polite">
      <div className="pw-rules-header">
        <span>Password Requirements</span>
        {hasInput && (
          <strong className={isValid ? "pw-badge-ok" : "pw-badge-warn"}>
            {isValid ? "Strong" : `${metCount}/${rules.length} met`}
          </strong>
        )}
      </div>
      <ul className="pw-rules-list">
        {rules.map((rule) => (
          <li
            key={rule.id}
            className={`pw-rule-item ${rule.met ? "pw-rule-ok" : ""}`}
          >
            {rule.met ? <CheckCircle2 size={13} /> : <Circle size={13} />}
            <span>{rule.label}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

export default PasswordStrengthChecklist;

