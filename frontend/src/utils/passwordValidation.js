export const PASSWORD_RULES = [
  {
    id: "length",
    label: "At least 8 characters",
    missingText: "at least 8 characters",
    test: (value) => value.length >= 8,
  },
  {
    id: "uppercase",
    label: "1 uppercase letter (A-Z)",
    missingText: "one uppercase letter",
    test: (value) => /[A-Z]/.test(value),
  },
  {
    id: "lowercase",
    label: "1 lowercase letter (a-z)",
    missingText: "one lowercase letter",
    test: (value) => /[a-z]/.test(value),
  },
  {
    id: "number",
    label: "1 number (0-9)",
    missingText: "one number",
    test: (value) => /[0-9]/.test(value),
  },
  {
    id: "special",
    label: "1 special symbol (!@#$...)",
    missingText: "one special symbol",
    test: (value) => /[^A-Za-z0-9\s]/.test(value),
  },
];

export function evaluatePasswordStrength(password = "") {
  const value = String(password || "");
  const rules = PASSWORD_RULES.map((rule) => ({
    ...rule,
    met: rule.test(value),
  }));
  const missing = rules.filter((r) => !r.met).map((r) => r.missingText);
  return {
    isValid: missing.length === 0,
    rules,
    missing,
    metCount: rules.filter((r) => r.met).length,
  };
}

export function validateStrongPassword(password, fieldLabel = "Password") {
  const { isValid, missing } = evaluatePasswordStrength(password);
  if (!isValid) {
    return `${fieldLabel} must include ${missing.join(", ")}.`;
  }
  return "";
}

