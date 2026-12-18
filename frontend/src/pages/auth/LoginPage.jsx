import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import {
  CheckCircle2,
  Eye,
  EyeOff,
  KeyRound,
  Lock,
  MailCheck,
  RefreshCw,
  ShieldCheck,
  User,
  X,
} from "lucide-react";
import MindfulPageShell from "../../components/layout/MindfulPageShell";
import PasswordStrengthChecklist from "../../components/common/PasswordStrengthChecklist";
import { validateStrongPassword } from "../../utils/passwordValidation";
import { useAuth } from "../../context/AuthContext";
import {
  requestForgotPasswordOtp,
  resendVerificationOtp,
  resetPasswordWithOtp,
  verifyRegistrationOtp,
} from "../../services/authService";

function LoginPage() {
  const { isAuthenticated, user, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const [loginType, setLoginType] = useState("user");
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [successMessage, setSuccessMessage] = useState("");
  const [error, setError] = useState("");
  const [needsVerifyEmail, setNeedsVerifyEmail] = useState("");

  // Verify unverified email modal
  const [showVerifyModal, setShowVerifyModal] = useState(false);
  const [verifyOtp, setVerifyOtp] = useState("");
  const [verifyMsg, setVerifyMsg] = useState("");
  const [verifyErr, setVerifyErr] = useState("");
  const [verifyLoading, setVerifyLoading] = useState(false);

  // 2-Step Forgot Password via Email OTP modal
  const [showForgotModal, setShowForgotModal] = useState(false);
  const [resetStep, setResetStep] = useState(1);
  const [resetForm, setResetForm] = useState({
    identifier: "",
    otp: "",
    new_password: "",
    confirm_password: "",
  });
  const [resetLoading, setResetLoading] = useState(false);
  const [resetMessage, setResetMessage] = useState("");
  const [resetError, setResetError] = useState("");

  useEffect(() => {
    if (isAuthenticated && user) {
      navigate(user.role === "admin" ? "/admin" : "/dashboard", { replace: true });
    }
  }, [isAuthenticated, user, navigate]);

  useEffect(() => {
    if (location.state?.successMessage || location.state?.email) {
      if (location.state.successMessage) {
        setSuccessMessage(location.state.successMessage);
      }
      if (location.state.email) {
        setIdentifier(location.state.email);
      }
      navigate(location.pathname, { replace: true, state: null });
    }
  }, [location.pathname, location.state, navigate]);

  const switchTab = (mode) => {
    setLoginType(mode);
    setSuccessMessage("");
    setError("");
    setNeedsVerifyEmail("");
    setPassword("");
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSuccessMessage("");
    setError("");
    setNeedsVerifyEmail("");

    if (!identifier.trim() || !password) {
      setError("Please enter both your email/username and password.");
      return;
    }

    try {
      setSubmitting(true);
      const loggedInUser = await login({
        identifier: identifier.trim(),
        password,
        login_type: loginType,
      });
      navigate(loggedInUser.role === "admin" ? "/admin" : "/dashboard", {
        replace: true,
      });
    } catch (err) {
      const detail = err.response?.data?.detail;
      const msg =
        typeof detail === "string"
          ? detail
          : "Login failed. Please check your credentials.";
      setError(msg);
      if (msg.toLowerCase().includes("email not verified")) {
        const match = msg.match(/([^\s]+@[^\s.]+[^\s]*)/);
        setNeedsVerifyEmail(match ? match[1].replace(/\.$/, "") : identifier.trim());
      }
    } finally {
      setSubmitting(false);
    }
  };

  const handleSendResetOtp = async (e) => {
    e.preventDefault();
    setResetMessage("");
    setResetError("");
    try {
      setResetLoading(true);
      const res = await requestForgotPasswordOtp({
        identifier: resetForm.identifier.trim(),
      });
      setResetMessage(res.message);
      setResetStep(2);
    } catch (err) {
      setResetError(err.response?.data?.detail || "Unable to send reset OTP.");
    } finally {
      setResetLoading(false);
    }
  };

  const handleResetSubmit = async (e) => {
    e.preventDefault();
    setResetMessage("");
    setResetError("");

    const passwordError = validateStrongPassword(resetForm.new_password, "New password");
    if (passwordError) {
      setResetError(passwordError);
      return;
    }
    if (resetForm.new_password !== resetForm.confirm_password) {
      setResetError("New password and confirm password do not match.");
      return;
    }

    try {
      setResetLoading(true);
      const resetIdentifier = resetForm.identifier.trim();
      const res = await resetPasswordWithOtp({
        identifier: resetIdentifier,
        otp: resetForm.otp.trim(),
        new_password: resetForm.new_password,
        confirm_password: resetForm.confirm_password,
      });
      const resetSuccessMsg =
        res.message || "Password reset successful. Please log in with your new password.";
      setResetForm({
        identifier: "",
        otp: "",
        new_password: "",
        confirm_password: "",
      });
      setResetStep(1);
      setResetMessage("");
      setResetError("");
      setShowForgotModal(false);
      if (resetIdentifier) {
        setIdentifier(resetIdentifier);
      }
      setPassword("");
      setError("");
      setSuccessMessage(resetSuccessMsg);
      navigate("/login", { replace: true });
    } catch (err) {
      const detail = err.response?.data?.detail;
      setResetError(
        Array.isArray(detail)
          ? detail[0]?.msg || "Unable to reset password."
          : detail || "Unable to reset password."
      );
    } finally {
      setResetLoading(false);
    }
  };

  const handleVerifyPendingEmail = async (e) => {
    e.preventDefault();
    setVerifyErr("");
    setVerifyMsg("");
    try {
      setVerifyLoading(true);
      const res = await verifyRegistrationOtp({
        email: needsVerifyEmail,
        otp: verifyOtp.trim(),
      });
      setVerifyOtp("");
      setNeedsVerifyEmail("");
      setError("");
      setVerifyErr("");
      setVerifyMsg("");
      setShowVerifyModal(false);
      setSuccessMessage(res.message || "Email verified successfully! You can now log in.");
      navigate("/login", { replace: true });
    } catch (err) {
      setVerifyErr(err.response?.data?.detail || "Invalid or expired OTP.");
    } finally {
      setVerifyLoading(false);
    }
  };

  const handleResendPendingOtp = async () => {
    setVerifyErr("");
    setVerifyMsg("");
    try {
      setVerifyLoading(true);
      const res = await resendVerificationOtp({ email: needsVerifyEmail });
      setVerifyMsg(res.message);
    } catch (err) {
      setVerifyErr(err.response?.data?.detail || "Could not resend OTP.");
    } finally {
      setVerifyLoading(false);
    }
  };

  return (
    <MindfulPageShell>
      <main className="auth-shell auth-shell--mindful">
      <section
        className={`auth-card animate-fade-up ${
          loginType === "admin" ? "auth-card--admin" : "auth-card--user"
        }`}
      >
        <div className="auth-header">
          <div className={`auth-icon ${loginType === "admin" ? "auth-icon--admin" : ""}`}>
            {loginType === "admin" ? <ShieldCheck size={24} /> : <Lock size={24} />}
          </div>
          <h1>{loginType === "admin" ? "Admin Login" : "User Login"}</h1>
          <p>
            {loginType === "admin"
              ? "Authorized administrators only. Manage registered users securely."
              : "Sign in to access your NutriWise profile, diet plans, and AI doubt assistant."}
          </p>
          <div className="auth-pill-row">
            <span
              className={`auth-badge ${
                loginType === "admin" ? "auth-badge--violet" : "auth-badge--emerald"
              }`}
            >
              {loginType === "admin" ? "Admin Control Center" : "Personalized Diet Hub"}
            </span>
            <span className="auth-badge auth-badge--sky">Secure JWT Auth</span>
          </div>
        </div>

        <div className="role-tabs" role="tablist" aria-label="Login role selector">
          <button
            type="button"
            role="tab"
            aria-selected={loginType === "user"}
            className={`role-tab ${loginType === "user" ? "active" : ""}`}
            onClick={() => switchTab("user")}
          >
            <User size={16} />
            <span>User Login</span>
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={loginType === "admin"}
            className={`role-tab role-tab--admin ${loginType === "admin" ? "active" : ""}`}
            onClick={() => switchTab("admin")}
          >
            <ShieldCheck size={16} />
            <span>Admin Login</span>
          </button>
        </div>

        {successMessage && (
          <div className="alert alert-success">
            <CheckCircle2 size={18} />
            <span>{successMessage}</span>
          </div>
        )}

        {error && (
          <div className="alert alert-error">
            <div>
              {error}
              {needsVerifyEmail && (
                <div style={{ marginTop: "8px" }}>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={() => {
                      setVerifyErr("");
                      setVerifyMsg("");
                      setShowVerifyModal(true);
                    }}
                  >
                    <MailCheck size={15} />
                    <span>Verify Email with OTP</span>
                  </button>
                </div>
              )}
            </div>
          </div>
        )}

        <form onSubmit={handleSubmit} className="auth-form">
          <label className="field">
            <span>
              {loginType === "admin" ? "Admin Email or Username" : "Email or Username"}
            </span>
            <input
              type="text"
              placeholder={
                loginType === "admin"
                  ? "admin@nutriwise.com or admin"
                  : "Enter your email or username"
              }
              value={identifier}
              onChange={(e) => setIdentifier(e.target.value)}
              required
            />
          </label>

          <label className="field">
            <span>Password</span>
            <div className="password-wrap">
              <input
                type={showPassword ? "text" : "password"}
                placeholder="Enter your password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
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

          <button
            type="submit"
            className={`btn full-width ${
              loginType === "admin" ? "btn-auth-admin" : "btn-auth-user"
            }`}
            disabled={submitting}
          >
            {submitting
              ? "Signing in..."
              : loginType === "admin"
                ? "Login as Admin"
                : "Login"}
          </button>
        </form>

        {loginType === "user" ? (
          <div className="auth-footer-links">
            <button
              type="button"
              className="text-link"
              onClick={() => {
                setResetMessage("");
                setResetError("");
                setResetStep(1);
                setShowForgotModal(true);
              }}
            >
              <KeyRound size={15} />
              <span>Forgot Password?</span>
            </button>

            <p className="muted-center">
              New user?{" "}
              <Link to="/register" className="inline-link">
                Create an account
              </Link>
            </p>
          </div>
        ) : (
          <div className="admin-notice">
            Only accounts with the <strong>admin</strong> role stored in MongoDB
            can access the Admin Dashboard.
          </div>
        )}
      </section>

      {showVerifyModal && (
        <div className="modal-backdrop" role="dialog" aria-modal="true">
          <div className="modal-card animate-fade-up">
            <div className="modal-header">
              <h2>Verify Email Address</h2>
              <button
                type="button"
                className="icon-btn"
                onClick={() => setShowVerifyModal(false)}
              >
                <X size={20} />
              </button>
            </div>
            <p className="modal-subtitle">
              Enter the 6-digit OTP sent to <strong>{needsVerifyEmail}</strong>.
            </p>
            {verifyMsg && <div className="alert alert-success">{verifyMsg}</div>}
            {verifyErr && <div className="alert alert-error">{verifyErr}</div>}

            <form onSubmit={handleVerifyPendingEmail} className="auth-form">
              <label className="field">
                <span>6-Digit OTP</span>
                <input
                  type="text"
                  inputMode="numeric"
                  placeholder="Enter OTP"
                  value={verifyOtp}
                  onChange={(e) => setVerifyOtp(e.target.value)}
                  required
                />
              </label>
              <button type="submit" className="btn btn-primary full-width" disabled={verifyLoading}>
                {verifyLoading ? "Verifying..." : "Verify Email"}
              </button>
              <button
                type="button"
                className="btn btn-secondary full-width"
                disabled={verifyLoading}
                onClick={handleResendPendingOtp}
              >
                <RefreshCw size={15} />
                <span>Resend OTP</span>
              </button>
            </form>
          </div>
        </div>
      )}

      {showForgotModal && (
        <div className="modal-backdrop" role="dialog" aria-modal="true">
          <div className="modal-card animate-fade-up">
            <div className="modal-header">
              <h2>Reset Password via Email OTP</h2>
              <button
                type="button"
                className="icon-btn"
                aria-label="Close modal"
                onClick={() => setShowForgotModal(false)}
              >
                <X size={20} />
              </button>
            </div>
            <p className="modal-subtitle">
              {resetStep === 1
                ? "Enter your registered email or username to receive a 6-digit OTP."
                : "Enter the OTP sent to your email along with your new password."}
            </p>

            {resetMessage && <div className="alert alert-success">{resetMessage}</div>}
            {resetError && <div className="alert alert-error">{resetError}</div>}

            {resetStep === 1 ? (
              <form onSubmit={handleSendResetOtp} className="auth-form">
                <label className="field">
                  <span>Email or Username</span>
                  <input
                    type="text"
                    placeholder="Enter your email or username"
                    value={resetForm.identifier}
                    onChange={(e) =>
                      setResetForm({ ...resetForm, identifier: e.target.value })
                    }
                    required
                  />
                </label>

                <button
                  type="submit"
                  className="btn btn-primary full-width"
                  disabled={resetLoading}
                >
                  {resetLoading ? "Sending OTP..." : "Send OTP to Email"}
                </button>
              </form>
            ) : (
              <form onSubmit={handleResetSubmit} className="auth-form">
                <label className="field">
                  <span>6-Digit Email OTP</span>
                  <input
                    type="text"
                    inputMode="numeric"
                    placeholder="Enter 6-digit OTP"
                    value={resetForm.otp}
                    onChange={(e) =>
                      setResetForm({ ...resetForm, otp: e.target.value })
                    }
                    required
                  />
                </label>

                <label className="field">
                  <span>New Password</span>
                  <input
                    type="password"
                    placeholder="Min 8 chars: A-Z, a-z, 0-9 & symbol"
                    value={resetForm.new_password}
                    onChange={(e) =>
                      setResetForm({ ...resetForm, new_password: e.target.value })
                    }
                    required
                  />
                </label>

                <label className="field">
                  <span>Confirm New Password</span>
                  <input
                    type="password"
                    placeholder="Re-enter new password"
                    value={resetForm.confirm_password}
                    onChange={(e) =>
                      setResetForm({
                        ...resetForm,
                        confirm_password: e.target.value,
                      })
                    }
                    required
                  />
                </label>

                <PasswordStrengthChecklist password={resetForm.new_password} />

                <button
                  type="submit"
                  className="btn btn-primary full-width"
                  disabled={resetLoading}
                >
                  {resetLoading ? "Resetting..." : "Verify OTP & Reset Password"}
                </button>
                <button
                  type="button"
                  className="btn btn-secondary full-width"
                  disabled={resetLoading}
                  onClick={handleSendResetOtp}
                >
                  <RefreshCw size={15} />
                  <span>Resend OTP</span>
                </button>
              </form>
            )}
          </div>
        </div>
      )}
      </main>
    </MindfulPageShell>
  );
}

export default LoginPage;
