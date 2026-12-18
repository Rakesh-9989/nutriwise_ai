import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  CheckCircle2,
  Eye,
  EyeOff,
  MailCheck,
  RefreshCw,
  UserPlus,
} from "lucide-react";
import MindfulPageShell from "../../components/layout/MindfulPageShell";
import PasswordStrengthChecklist from "../../components/common/PasswordStrengthChecklist";
import { validateStrongPassword } from "../../utils/passwordValidation";
import {
  registerUser,
  resendVerificationOtp,
  verifyRegistrationOtp,
} from "../../services/authService";

function formatApiError(err, fallbackMessage) {
  if (err?.code === "ECONNABORTED") {
    return "Request timed out while contacting the server. Please try again.";
  }
  if (!err?.response) {
    return "Cannot reach the NutriWise backend server. Please make sure the backend is running on port 8000 and try again.";
  }
  const detail = err.response?.data?.detail;
  if (Array.isArray(detail)) {
    return detail[0]?.msg || fallbackMessage;
  }
  if (typeof detail === "string" && detail.trim()) {
    return detail;
  }
  return `${fallbackMessage} (HTTP ${err.response.status})`;
}

const INITIAL_STATE = {
  full_name: "",
  email: "",
  mobile_number: "",
  age: "",
  gender: "",
  username: "",
  password: "",
  confirm_password: "",
};

function RegisterPage() {
  const navigate = useNavigate();
  const redirectTimerRef = useRef(null);
  const [form, setForm] = useState(INITIAL_STATE);
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [successMessage, setSuccessMessage] = useState("");

  useEffect(() => {
    return () => {
      if (redirectTimerRef.current) {
        clearTimeout(redirectTimerRef.current);
      }
    };
  }, []);

  // OTP verification step state
  const [pendingEmail, setPendingEmail] = useState("");
  const [otpCode, setOtpCode] = useState("");
  const [verifyingOtp, setVerifyingOtp] = useState(false);
  const [resendingOtp, setResendingOtp] = useState(false);

  const handleChange = (field) => (e) => {
    setForm((prev) => ({ ...prev, [field]: e.target.value }));
  };

  const validateForm = () => {
    if (form.full_name.trim().length < 2) {
      return "Full Name must be at least 2 characters.";
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim())) {
      return "Please enter a valid Email Address.";
    }
    const digits = form.mobile_number.replace(/\D/g, "");
    if (digits.length < 10 || digits.length > 15) {
      return "Phone Number must contain 10 to 15 digits.";
    }
    const ageNum = Number(form.age);
    if (!form.age || Number.isNaN(ageNum) || ageNum < 1 || ageNum > 120) {
      return "Please enter a valid Age between 1 and 120.";
    }
    if (!form.gender) {
      return "Please select your Gender.";
    }
    if (form.username.trim() && !/^[a-zA-Z0-9_.]{3,30}$/.test(form.username.trim())) {
      return "Username must be 3-30 characters (letters, numbers, _ or .).";
    }
    const passwordError = validateStrongPassword(form.password, "Password");
    if (passwordError) {
      return passwordError;
    }
    if (form.password !== form.confirm_password) {
      return "Password and Confirm Password must match.";
    }
    return "";
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSuccessMessage("");

    const validationError = validateForm();
    if (validationError) {
      setError(validationError);
      return;
    }

    try {
      setSubmitting(true);
      const data = await registerUser({
        full_name: form.full_name.trim(),
        email: form.email.trim(),
        mobile_number: form.mobile_number.trim(),
        age: Number(form.age),
        gender: form.gender,
        username: form.username.trim() || undefined,
        password: form.password,
        confirm_password: form.confirm_password,
      });

      if (data.requires_verification) {
        setPendingEmail(data.email || form.email.trim());
        setSuccessMessage(data.message);
      } else {
        setSuccessMessage(
          `${data.message || "Registration successful."} (Username: ${data.user?.username})`
        );
        setForm(INITIAL_STATE);
      }
    } catch (err) {
      setError(formatApiError(err, "Registration failed. Please try again."));
    } finally {
      setSubmitting(false);
    }
  };

  const handleVerifyOtp = async (e) => {
    e.preventDefault();
    setError("");
    setSuccessMessage("");
    try {
      setVerifyingOtp(true);
      const verifiedEmail = pendingEmail;
      const res = await verifyRegistrationOtp({
        email: verifiedEmail,
        otp: otpCode.trim(),
      });
      const verifiedMsg = res.message || "Email verified successfully! You can now log in.";
      setSuccessMessage(`${verifiedMsg} Redirecting to Login...`);
      setPendingEmail("");
      setOtpCode("");
      setForm(INITIAL_STATE);
      redirectTimerRef.current = setTimeout(() => {
        navigate("/login", {
          replace: true,
          state: { successMessage: verifiedMsg, email: verifiedEmail },
        });
      }, 1200);
    } catch (err) {
      setError(formatApiError(err, "Invalid or expired OTP code."));
    } finally {
      setVerifyingOtp(false);
    }
  };

  const handleResendOtp = async () => {
    setError("");
    setSuccessMessage("");
    try {
      setResendingOtp(true);
      const res = await resendVerificationOtp({ email: pendingEmail });
      setSuccessMessage(res.message);
    } catch (err) {
      setError(formatApiError(err, "Could not resend OTP."));
    } finally {
      setResendingOtp(false);
    }
  };

  return (
    <MindfulPageShell>
      <main className="auth-shell auth-shell--mindful">
        <section className="auth-card auth-card-wide auth-card--register animate-fade-up">
        <div className="auth-header">
          <div className="auth-icon">
            {pendingEmail ? <MailCheck size={24} /> : <UserPlus size={24} />}
          </div>
          <h1>
            {pendingEmail ? "Verify Your Email (OTP)" : "Create Your NutriWise Account"}
          </h1>
          <p>
            {pendingEmail
              ? `Enter the 6-digit verification code sent to ${pendingEmail}`
              : "Register to save your health profile, upload prescriptions, and generate personalized diet plans."}
          </p>
        </div>

        {successMessage && (
          <div className="alert alert-success">
            <CheckCircle2 size={18} />
            <div>
              <strong>{successMessage}</strong>{" "}
              {!pendingEmail && (
                <Link to="/login" className="inline-link">
                  Proceed to Login
                </Link>
              )}
            </div>
          </div>
        )}

        {error && <div className="alert alert-error">{error}</div>}

        {pendingEmail ? (
          <form onSubmit={handleVerifyOtp} className="auth-form">
            <label className="field">
              <span>6-Digit Email OTP</span>
              <input
                type="text"
                inputMode="numeric"
                maxLength={10}
                placeholder="Enter 6-digit OTP code"
                value={otpCode}
                onChange={(e) => setOtpCode(e.target.value)}
                required
              />
            </label>
            <button
              type="submit"
              className="btn btn-primary full-width"
              disabled={verifyingOtp}
            >
              {verifyingOtp ? "Verifying OTP..." : "Verify Email & Activate Account"}
            </button>
            <button
              type="button"
              className="btn btn-secondary full-width"
              disabled={resendingOtp}
              onClick={handleResendOtp}
            >
              <RefreshCw size={15} />
              <span>{resendingOtp ? "Sending..." : "Resend OTP"}</span>
            </button>
          </form>
        ) : (
          <form onSubmit={handleSubmit} className="auth-form-grid">
            <label className="field">
              <span>Full Name</span>
              <input
                type="text"
                placeholder="e.g., Priya Sharma"
                value={form.full_name}
                onChange={handleChange("full_name")}
                required
              />
            </label>

            <label className="field">
              <span>Email Address</span>
              <input
                type="email"
                placeholder="e.g., priya@example.com"
                value={form.email}
                onChange={handleChange("email")}
                required
              />
            </label>

            <label className="field">
              <span>Phone Number</span>
              <input
                type="tel"
                placeholder="e.g., +91 9876543210"
                value={form.mobile_number}
                onChange={handleChange("mobile_number")}
                required
              />
            </label>

            <label className="field">
              <span>Age</span>
              <input
                type="number"
                min="1"
                max="120"
                placeholder="e.g., 28"
                value={form.age}
                onChange={handleChange("age")}
                required
              />
            </label>

            <label className="field">
              <span>Gender</span>
              <select value={form.gender} onChange={handleChange("gender")} required>
                <option value="" disabled>
                  Select Gender
                </option>
                <option value="female">Female</option>
                <option value="male">Male</option>
                <option value="other">Other</option>
                <option value="prefer_not_to_say">Prefer not to say</option>
              </select>
            </label>

            <label className="field">
              <span>Username (Optional)</span>
              <input
                type="text"
                placeholder="Auto-generated if left blank"
                value={form.username}
                onChange={handleChange("username")}
              />
            </label>

            <label className="field">
              <span>Password</span>
              <div className="password-wrap">
                <input
                  type={showPassword ? "text" : "password"}
                  placeholder="Min 8 chars: A-Z, a-z, 0-9 & symbol"
                  value={form.password}
                  onChange={handleChange("password")}
                  required
                />
                <button
                  type="button"
                  className="icon-btn"
                  aria-label="Toggle password visibility"
                  onClick={() => setShowPassword((prev) => !prev)}
                >
                  {showPassword ? <EyeOff size={17} /> : <Eye size={17} />}
                </button>
              </div>
            </label>

            <label className="field">
              <span>Confirm Password</span>
              <input
                type={showPassword ? "text" : "password"}
                placeholder="Re-enter password"
                value={form.confirm_password}
                onChange={handleChange("confirm_password")}
                required
              />
            </label>

            <PasswordStrengthChecklist password={form.password} className="full-span" />

            <div className="full-span">
              <button
                type="submit"
                className="btn btn-auth-register full-width"
                disabled={submitting}
              >
                {submitting ? "Sending Verification OTP..." : "Register"}
              </button>
            </div>
          </form>
        )}

        <p className="muted-center">
          Already have an account?{" "}
          <Link to="/login" className="inline-link">
            Sign in here
          </Link>
        </p>
      </section>
    </main>
  </MindfulPageShell>
  );
}

export default RegisterPage;
