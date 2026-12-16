import { useState } from "react";
import { Link } from "react-router-dom";
import { CheckCircle2, Eye, EyeOff, UserPlus } from "lucide-react";
import { registerUser } from "../../services/authService";

const INITIAL_STATE = {
  full_name: "",
  email: "",
  mobile_number: "",
  age: "",
  gender: "female",
  username: "",
  password: "",
  confirm_password: "",
};

function RegisterPage() {
  const [form, setForm] = useState(INITIAL_STATE);
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [successMessage, setSuccessMessage] = useState("");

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
    if (form.username.trim() && !/^[a-zA-Z0-9_.]{3,30}$/.test(form.username.trim())) {
      return "Username must be 3-30 characters (letters, numbers, _ or .).";
    }
    if (form.password.length < 6) {
      return "Password must be at least 6 characters long.";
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
      setSuccessMessage(
        `${data.message || "Registration successful."} (Username: ${data.user?.username})`
      );
      setForm(INITIAL_STATE);
    } catch (err) {
      const detail = err.response?.data?.detail;
      if (Array.isArray(detail)) {
        setError(detail[0]?.msg || "Please check your registration details.");
      } else {
        setError(detail || "Registration failed. Please try again.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <main className="page-shell auth-shell">
      <section className="auth-card auth-card-wide animate-fade-up">
        <div className="auth-header">
          <div className="auth-icon">
            <UserPlus size={24} />
          </div>
          <h1>Create Your NutriWise Account</h1>
          <p>
            Register to save your health profile, upload prescriptions, and
            generate personalized diet plans.
          </p>
        </div>

        {successMessage && (
          <div className="alert alert-success">
            <CheckCircle2 size={18} />
            <div>
              <strong>{successMessage}</strong>{" "}
              <Link to="/login" className="inline-link">
                Proceed to Login
              </Link>
            </div>
          </div>
        )}

        {error && <div className="alert alert-error">{error}</div>}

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
            <select value={form.gender} onChange={handleChange("gender")}>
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
                placeholder="Minimum 6 characters"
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

          <div className="full-span">
            <button type="submit" className="btn btn-primary full-width" disabled={submitting}>
              {submitting ? "Creating Account..." : "Register"}
            </button>
          </div>
        </form>

        <p className="muted-center">
          Already have an account?{" "}
          <Link to="/login" className="inline-link">
            Sign in here
          </Link>
        </p>
      </section>
    </main>
  );
}

export default RegisterPage;
