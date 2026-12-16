import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Eye, EyeOff, KeyRound, Lock, ShieldCheck, User, X } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { forgotPassword } from "../../services/authService";

function LoginPage() {
  const { isAuthenticated, user, login } = useAuth();
  const navigate = useNavigate();

  const [loginType, setLoginType] = useState("user");
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const [showForgotModal, setShowForgotModal] = useState(false);
  const [resetForm, setResetForm] = useState({
    identifier: "",
    mobile_number: "",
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

  const switchTab = (mode) => {
    setLoginType(mode);
    setError("");
    setPassword("");
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");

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
      setError(
        typeof detail === "string"
          ? detail
          : "Login failed. Please check your credentials."
      );
    } finally {
      setSubmitting(false);
    }
  };

  const handleResetSubmit = async (e) => {
    e.preventDefault();
    setResetMessage("");
    setResetError("");

    if (resetForm.new_password.length < 6) {
      setResetError("New password must be at least 6 characters.");
      return;
    }
    if (resetForm.new_password !== resetForm.confirm_password) {
      setResetError("New password and confirm password do not match.");
      return;
    }

    try {
      setResetLoading(true);
      const res = await forgotPassword({
        identifier: resetForm.identifier.trim(),
        mobile_number: resetForm.mobile_number.trim(),
        new_password: resetForm.new_password,
        confirm_password: resetForm.confirm_password,
      });
      setResetMessage(res.message);
      setResetForm({
        identifier: "",
        mobile_number: "",
        new_password: "",
        confirm_password: "",
      });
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

  return (
    <main className="page-shell auth-shell">
      <section className="auth-card animate-fade-up">
        <div className="auth-header">
          <div className="auth-icon">
            {loginType === "admin" ? <ShieldCheck size={24} /> : <Lock size={24} />}
          </div>
          <h1>{loginType === "admin" ? "Admin Login" : "User Login"}</h1>
          <p>
            {loginType === "admin"
              ? "Authorized administrators only. Manage registered users securely."
              : "Sign in to access your NutriWise profile, food database, and recommendations."}
          </p>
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
            className={`role-tab ${loginType === "admin" ? "active" : ""}`}
            onClick={() => switchTab("admin")}
          >
            <ShieldCheck size={16} />
            <span>Admin Login</span>
          </button>
        </div>

        {error && <div className="alert alert-error">{error}</div>}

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

          <button type="submit" className="btn btn-primary full-width" disabled={submitting}>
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

      {showForgotModal && (
        <div className="modal-backdrop" role="dialog" aria-modal="true">
          <div className="modal-card animate-fade-up">
            <div className="modal-header">
              <h2>Reset Password</h2>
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
              Verify your registered email/username and mobile number to set a new
              password.
            </p>

            {resetMessage && <div className="alert alert-success">{resetMessage}</div>}
            {resetError && <div className="alert alert-error">{resetError}</div>}

            <form onSubmit={handleResetSubmit} className="auth-form">
              <label className="field">
                <span>Email or Username</span>
                <input
                  type="text"
                  placeholder="Enter email or username"
                  value={resetForm.identifier}
                  onChange={(e) =>
                    setResetForm({ ...resetForm, identifier: e.target.value })
                  }
                  required
                />
              </label>

              <label className="field">
                <span>Registered Mobile Number</span>
                <input
                  type="tel"
                  placeholder="Enter your registered mobile number"
                  value={resetForm.mobile_number}
                  onChange={(e) =>
                    setResetForm({ ...resetForm, mobile_number: e.target.value })
                  }
                  required
                />
              </label>

              <label className="field">
                <span>New Password</span>
                <input
                  type="password"
                  placeholder="Minimum 6 characters"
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
                    setResetForm({ ...resetForm, confirm_password: e.target.value })
                  }
                  required
                />
              </label>

              <button type="submit" className="btn btn-primary full-width" disabled={resetLoading}>
                {resetLoading ? "Updating..." : "Reset Password"}
              </button>
            </form>
          </div>
        </div>
      )}
    </main>
  );
}

export default LoginPage;
