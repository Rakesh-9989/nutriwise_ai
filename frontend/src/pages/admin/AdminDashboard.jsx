import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  AlertOctagon,
  Apple,
  CalendarDays,
  Eye,
  FileEdit,
  LogOut,
  Pencil,
  PlusCircle,
  RefreshCw,
  Save,
  Search,
  ShieldCheck,
  Trash2,
  UserCheck,
  Users,
  X,
} from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import {
  createAdminFood,
  deleteAdminFood,
  deleteAdminUser,
  fetchAdminDietPlans,
  fetchAdminFoods,
  fetchAdminPrescriptionErrors,
  fetchAllUsers,
  fetchUserDetail,
  updateAdminFood,
  updateAdminSiteContent,
  updateAdminUser,
} from "../../services/authService";
import { fetchSiteContent } from "../../services/dietService";

const INITIAL_FOOD_FORM = {
  food_name: "",
  food_category: "",
  calories: "",
  protein: "",
  carbohydrates: "",
  fats: "",
  fiber: "",
  allergens_text: "",
};

function AdminDashboard() {
  const { user, logout, updateUserState } = useAuth();
  const navigate = useNavigate();

  const [activeTab, setActiveTab] = useState("users");

  // Users state
  const [users, setUsers] = useState([]);
  const [stats, setStats] = useState({ total_users: 0, admin_count: 0, user_count: 0 });
  const [filterText, setFilterText] = useState("");
  const [loading, setLoading] = useState(true);
  const [actionMsg, setActionMsg] = useState("");
  const [actionErr, setActionErr] = useState("");
  const [selectedUser, setSelectedUser] = useState(null);
  const [editingUser, setEditingUser] = useState(null);
  const [editForm, setEditForm] = useState({
    full_name: "",
    email: "",
    mobile_number: "",
    username: "",
    age: "",
    gender: "prefer_not_to_say",
    role: "user",
  });
  const [savingEdit, setSavingEdit] = useState(false);

  // Diet plans oversight state
  const [dietPlans, setDietPlans] = useState([]);

  // Prescription errors state
  const [rxErrors, setRxErrors] = useState([]);

  // Foods CRUD state
  const [foods, setFoods] = useState([]);
  const [foodForm, setFoodForm] = useState(INITIAL_FOOD_FORM);
  const [editingFoodId, setEditingFoodId] = useState(null);
  const [savingFood, setSavingFood] = useState(false);

  // Website content state
  const [contentForm, setContentForm] = useState({
    hero_badge: "",
    hero_title: "",
    hero_subtitle: "",
    about_summary: "",
    health_tip: "",
  });
  const [savingContent, setSavingContent] = useState(false);

  const loadUsers = async () => {
    try {
      setLoading(true);
      const data = await fetchAllUsers();
      setUsers(data.users || []);
      setStats({
        total_users: data.total_users ?? 0,
        admin_count: data.admin_count ?? 0,
        user_count: data.user_count ?? 0,
      });
    } catch (err) {
      setActionErr(err.response?.data?.detail || "Unable to load users from MongoDB.");
    } finally {
      setLoading(false);
    }
  };

  const loadAdminData = async () => {
    await loadUsers();
    try {
      const [plansRes, errRes, foodsRes, contentRes] = await Promise.all([
        fetchAdminDietPlans(),
        fetchAdminPrescriptionErrors(),
        fetchAdminFoods(),
        fetchSiteContent(),
      ]);
      setDietPlans(plansRes?.plans || []);
      setRxErrors(errRes?.errors || []);
      setFoods(foodsRes?.foods || []);
      if (contentRes?.content) {
        setContentForm(contentRes.content);
      }
    } catch {
      // Handled per-tab if needed
    }
  };

  useEffect(() => {
    loadAdminData();
  }, []);

  const filteredUsers = useMemo(() => {
    const q = filterText.trim().toLowerCase();
    if (!q) return users;
    return users.filter(
      (u) =>
        u.full_name?.toLowerCase().includes(q) ||
        u.username?.toLowerCase().includes(q) ||
        u.email?.toLowerCase().includes(q) ||
        u.role?.toLowerCase().includes(q)
    );
  }, [users, filterText]);

  const handleViewUser = async (targetUser) => {
    setActionErr("");
    try {
      const data = await fetchUserDetail(targetUser.id);
      setSelectedUser(data.user);
    } catch {
      setSelectedUser(targetUser);
    }
  };

  const openEditModal = (targetUser) => {
    setActionMsg("");
    setActionErr("");
    setEditingUser(targetUser);
    setEditForm({
      full_name: targetUser.full_name || "",
      email: targetUser.email || "",
      mobile_number: targetUser.mobile_number || "",
      username: targetUser.username || "",
      age: targetUser.age ?? "",
      gender: targetUser.gender || "prefer_not_to_say",
      role: targetUser.role || "user",
    });
  };

  const handleSaveEdit = async (e) => {
    e.preventDefault();
    if (!editingUser) return;
    setActionErr("");
    setActionMsg("");
    try {
      setSavingEdit(true);
      const res = await updateAdminUser(editingUser.id, {
        ...editForm,
        full_name: editForm.full_name.trim(),
        email: editForm.email.trim(),
        mobile_number: editForm.mobile_number.trim(),
        username: editForm.username.trim(),
        age: editForm.age ? Number(editForm.age) : null,
      });
      if (editingUser.id === user?.id) {
        updateUserState(res.user);
      }
      setActionMsg(res.message || "User updated successfully.");
      setEditingUser(null);
      await loadUsers();
    } catch (err) {
      const detail = err.response?.data?.detail;
      setActionErr(
        Array.isArray(detail)
          ? detail[0]?.msg || "Failed to update user."
          : detail || "Failed to update user."
      );
    } finally {
      setSavingEdit(false);
    }
  };

  const handleDeleteUser = async (targetUser) => {
    const confirmed = window.confirm(
      `Delete user "${targetUser.full_name}" (${targetUser.email})? This cannot be undone.`
    );
    if (!confirmed) return;
    setActionErr("");
    setActionMsg("");
    try {
      const res = await deleteAdminUser(targetUser.id);
      setActionMsg(res.message || "User deleted successfully.");
      await loadUsers();
    } catch (err) {
      setActionErr(err.response?.data?.detail || "Failed to delete user.");
    }
  };

  const handleSaveFood = async (e) => {
    e.preventDefault();
    setActionErr("");
    setActionMsg("");
    try {
      setSavingFood(true);
      const payload = {
        food_name: foodForm.food_name.trim(),
        food_category: foodForm.food_category.trim(),
        nutrition_per_100g: {
          calories: Number(foodForm.calories),
          protein: Number(foodForm.protein || 0),
          carbohydrates: Number(foodForm.carbohydrates || 0),
          fats: Number(foodForm.fats || 0),
          fiber: Number(foodForm.fiber || 0),
        },
        allergens: foodForm.allergens_text
          .split(",")
          .map((a) => a.trim())
          .filter(Boolean),
        data_source: "Admin nutrition entry",
      };
      if (editingFoodId) {
        const res = await updateAdminFood(editingFoodId, payload);
        setActionMsg(res.message || "Food updated.");
      } else {
        const res = await createAdminFood(payload);
        setActionMsg(res.message || "Food added.");
      }
      setFoodForm(INITIAL_FOOD_FORM);
      setEditingFoodId(null);
      const foodsRes = await fetchAdminFoods();
      setFoods(foodsRes?.foods || []);
    } catch (err) {
      setActionErr(err.response?.data?.detail || "Failed to save food record.");
    } finally {
      setSavingFood(false);
    }
  };

  const handleDeleteFood = async (foodId, foodName) => {
    if (!window.confirm(`Delete "${foodName}" from the food database?`)) return;
    setActionErr("");
    setActionMsg("");
    try {
      const res = await deleteAdminFood(foodId);
      setActionMsg(res.message || "Food deleted.");
      const foodsRes = await fetchAdminFoods();
      setFoods(foodsRes?.foods || []);
    } catch (err) {
      setActionErr(err.response?.data?.detail || "Failed to delete food.");
    }
  };

  const handleSaveContent = async (e) => {
    e.preventDefault();
    setActionErr("");
    setActionMsg("");
    try {
      setSavingContent(true);
      const res = await updateAdminSiteContent(contentForm);
      setActionMsg(res.message || "Website content updated.");
    } catch (err) {
      setActionErr(err.response?.data?.detail || "Failed to update website content.");
    } finally {
      setSavingContent(false);
    }
  };

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  return (
    <main className="page-shell animate-fade-up">
      <section className="dashboard-banner admin-banner">
        <div>
          <span className="role-pill">Admin Dashboard</span>
          <h1>Welcome, {user?.full_name || "Administrator"}</h1>
          <p>
            Manage users, inspect diet plan records, maintain nutrition foods,
            monitor prescription errors, and update website content.
          </p>
        </div>
        <button type="button" className="btn btn-outline-light" onClick={handleLogout}>
          <LogOut size={16} />
          <span>Logout</span>
        </button>
      </section>

      <section className="stats-grid">
        <div className="stat-card">
          <Users size={22} />
          <div>
            <span>Total Registered Users</span>
            <strong>{stats.total_users}</strong>
          </div>
        </div>
        <div className="stat-card">
          <UserCheck size={22} />
          <div>
            <span>Diet Plans Generated</span>
            <strong>{dietPlans.length}</strong>
          </div>
        </div>
        <div className="stat-card">
          <Apple size={22} />
          <div>
            <span>Food Records</span>
            <strong>{foods.length}</strong>
          </div>
        </div>
        <div className="stat-card">
          <AlertOctagon size={22} />
          <div>
            <span>Prescription Errors</span>
            <strong>{rxErrors.length}</strong>
          </div>
        </div>
      </section>

      <div className="dashboard-tabs">
        <button
          type="button"
          className={`dash-tab ${activeTab === "users" ? "active" : ""}`}
          onClick={() => setActiveTab("users")}
        >
          <Users size={16} />
          <span>Users</span>
        </button>
        <button
          type="button"
          className={`dash-tab ${activeTab === "plans" ? "active" : ""}`}
          onClick={() => setActiveTab("plans")}
        >
          <CalendarDays size={16} />
          <span>Diet Plans</span>
        </button>
        <button
          type="button"
          className={`dash-tab ${activeTab === "foods" ? "active" : ""}`}
          onClick={() => setActiveTab("foods")}
        >
          <Apple size={16} />
          <span>Food &amp; Nutrition</span>
        </button>
        <button
          type="button"
          className={`dash-tab ${activeTab === "errors" ? "active" : ""}`}
          onClick={() => setActiveTab("errors")}
        >
          <AlertOctagon size={16} />
          <span>Prescription Errors</span>
        </button>
        <button
          type="button"
          className={`dash-tab ${activeTab === "content" ? "active" : ""}`}
          onClick={() => setActiveTab("content")}
        >
          <FileEdit size={16} />
          <span>Website Content</span>
        </button>
      </div>

      {actionMsg && <div className="alert alert-success">{actionMsg}</div>}
      {actionErr && <div className="alert alert-error">{actionErr}</div>}

      {activeTab === "users" && (
        <section className="panel-card">
          <div className="panel-header">
            <h2>Registered Users</h2>
            <div className="admin-toolbar">
              <div className="search-input-wrap">
                <Search size={16} />
                <input
                  type="text"
                  placeholder="Filter by name, email, username, role..."
                  value={filterText}
                  onChange={(e) => setFilterText(e.target.value)}
                />
              </div>
              <button type="button" className="btn btn-secondary" onClick={loadAdminData}>
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
            </div>
          </div>

          {loading ? (
            <p className="muted">Loading registered users...</p>
          ) : filteredUsers.length === 0 ? (
            <p className="muted">No matching users found.</p>
          ) : (
            <div className="table-scroll">
              <table className="users-table">
                <thead>
                  <tr>
                    <th>Full Name</th>
                    <th>Username</th>
                    <th>Email</th>
                    <th>Mobile</th>
                    <th>Age / Gender</th>
                    <th>Role</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredUsers.map((u) => (
                    <tr key={u.id}>
                      <td>{u.full_name}</td>
                      <td>@{u.username}</td>
                      <td>{u.email}</td>
                      <td>{u.mobile_number}</td>
                      <td>
                        {u.age ?? "-"} / {u.gender || "-"}
                      </td>
                      <td>
                        <span className={`badge badge-${u.role}`}>{u.role}</span>
                      </td>
                      <td>
                        <div className="row-actions">
                          <button
                            type="button"
                            className="btn-icon"
                            title="View Details"
                            onClick={() => handleViewUser(u)}
                          >
                            <Eye size={15} />
                          </button>
                          <button
                            type="button"
                            className="btn-icon"
                            title="Update User"
                            onClick={() => openEditModal(u)}
                          >
                            <Pencil size={15} />
                          </button>
                          <button
                            type="button"
                            className="btn-icon btn-danger"
                            title="Delete User"
                            disabled={u.id === user?.id}
                            onClick={() => handleDeleteUser(u)}
                          >
                            <Trash2 size={15} />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}

      {activeTab === "plans" && (
        <section className="panel-card">
          <h2>Generated Diet-Plan Records</h2>
          {dietPlans.length === 0 ? (
            <p className="muted">No diet plans have been generated yet.</p>
          ) : (
            <div className="table-scroll">
              <table className="users-table">
                <thead>
                  <tr>
                    <th>User</th>
                    <th>Duration</th>
                    <th>Preference</th>
                    <th>Risk Flags</th>
                    <th>Review Needed</th>
                    <th>Created</th>
                  </tr>
                </thead>
                <tbody>
                  {dietPlans.map((p) => (
                    <tr key={p.id}>
                      <td>{p.user_name}</td>
                      <td>{p.duration_days} Days</td>
                      <td>{p.dietary_preference}</td>
                      <td>{p.risk_count}</td>
                      <td>
                        <span
                          className={`badge ${
                            p.requires_professional_review ? "badge-admin" : "badge-user"
                          }`}
                        >
                          {p.requires_professional_review ? "Yes" : "No"}
                        </span>
                      </td>
                      <td>
                        {p.created_at
                          ? new Date(p.created_at).toLocaleString()
                          : "-"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}

      {activeTab === "foods" && (
        <>
          <section className="panel-card">
            <h2>{editingFoodId ? "Update Food Record" : "Add Food & Nutrition Record"}</h2>
            <form onSubmit={handleSaveFood} className="food-entry-form">
              <input
                type="text"
                placeholder="Food Name"
                value={foodForm.food_name}
                onChange={(e) => setFoodForm({ ...foodForm, food_name: e.target.value })}
                required
              />
              <input
                type="text"
                placeholder="Category"
                value={foodForm.food_category}
                onChange={(e) =>
                  setFoodForm({ ...foodForm, food_category: e.target.value })
                }
                required
              />
              <input
                type="number"
                placeholder="Calories / 100g"
                min="0"
                step="any"
                value={foodForm.calories}
                onChange={(e) => setFoodForm({ ...foodForm, calories: e.target.value })}
                required
              />
              <input
                type="number"
                placeholder="Protein (g)"
                min="0"
                step="any"
                value={foodForm.protein}
                onChange={(e) => setFoodForm({ ...foodForm, protein: e.target.value })}
              />
              <input
                type="number"
                placeholder="Carbs (g)"
                min="0"
                step="any"
                value={foodForm.carbohydrates}
                onChange={(e) =>
                  setFoodForm({ ...foodForm, carbohydrates: e.target.value })
                }
              />
              <input
                type="number"
                placeholder="Fats (g)"
                min="0"
                step="any"
                value={foodForm.fats}
                onChange={(e) => setFoodForm({ ...foodForm, fats: e.target.value })}
              />
              <input
                type="number"
                placeholder="Fiber (g)"
                min="0"
                step="any"
                value={foodForm.fiber}
                onChange={(e) => setFoodForm({ ...foodForm, fiber: e.target.value })}
              />
              <input
                type="text"
                placeholder="Allergens (comma-separated)"
                value={foodForm.allergens_text}
                onChange={(e) =>
                  setFoodForm({ ...foodForm, allergens_text: e.target.value })
                }
              />
              <button type="submit" className="btn btn-primary" disabled={savingFood}>
                <PlusCircle size={16} />
                <span>
                  {savingFood
                    ? "Saving..."
                    : editingFoodId
                      ? "Update Food"
                      : "Add Food"}
                </span>
              </button>
              {editingFoodId && (
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => {
                    setEditingFoodId(null);
                    setFoodForm(INITIAL_FOOD_FORM);
                  }}
                >
                  Cancel
                </button>
              )}
            </form>
          </section>

          <section className="panel-card">
            <h2>Nutrition Database ({foods.length})</h2>
            <div className="table-scroll">
              <table className="users-table">
                <thead>
                  <tr>
                    <th>Food Name</th>
                    <th>Category</th>
                    <th>Calories</th>
                    <th>Protein</th>
                    <th>Carbs</th>
                    <th>Fiber</th>
                    <th>Allergens</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {foods.map((f) => (
                    <tr key={f._id}>
                      <td>{f.food_name}</td>
                      <td>{f.food_category}</td>
                      <td>{f.nutrition_per_100g?.calories ?? "-"}</td>
                      <td>{f.nutrition_per_100g?.protein ?? "-"}g</td>
                      <td>{f.nutrition_per_100g?.carbohydrates ?? "-"}g</td>
                      <td>{f.nutrition_per_100g?.fiber ?? "-"}g</td>
                      <td>{(f.allergens || []).join(", ") || "None"}</td>
                      <td>
                        <div className="row-actions">
                          <button
                            type="button"
                            className="btn-icon"
                            title="Edit Food"
                            onClick={() => {
                              setEditingFoodId(f._id);
                              setFoodForm({
                                food_name: f.food_name || "",
                                food_category: f.food_category || "",
                                calories: f.nutrition_per_100g?.calories ?? "",
                                protein: f.nutrition_per_100g?.protein ?? "",
                                carbohydrates: f.nutrition_per_100g?.carbohydrates ?? "",
                                fats: f.nutrition_per_100g?.fats ?? "",
                                fiber: f.nutrition_per_100g?.fiber ?? "",
                                allergens_text: (f.allergens || []).join(", "),
                              });
                            }}
                          >
                            <Pencil size={15} />
                          </button>
                          <button
                            type="button"
                            className="btn-icon btn-danger"
                            title="Delete Food"
                            onClick={() => handleDeleteFood(f._id, f.food_name)}
                          >
                            <Trash2 size={15} />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}

      {activeTab === "errors" && (
        <section className="panel-card">
          <h2>Prescription-Processing Error Logs</h2>
          {rxErrors.length === 0 ? (
            <p className="muted">No prescription-processing errors recorded.</p>
          ) : (
            <div className="table-scroll">
              <table className="users-table">
                <thead>
                  <tr>
                    <th>File Name</th>
                    <th>User ID</th>
                    <th>Error Message</th>
                    <th>Logged At</th>
                  </tr>
                </thead>
                <tbody>
                  {rxErrors.map((err) => (
                    <tr key={err.id}>
                      <td>{err.file_name}</td>
                      <td>{err.user_id}</td>
                      <td>{err.error_message}</td>
                      <td>
                        {err.created_at
                          ? new Date(err.created_at).toLocaleString()
                          : "-"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}

      {activeTab === "content" && (
        <section className="panel-card">
          <h2>Manage Website Content</h2>
          <form onSubmit={handleSaveContent} className="auth-form">
            <label className="field">
              <span>Hero Badge</span>
              <input
                type="text"
                value={contentForm.hero_badge}
                onChange={(e) =>
                  setContentForm({ ...contentForm, hero_badge: e.target.value })
                }
                required
              />
            </label>
            <label className="field">
              <span>Hero Title</span>
              <input
                type="text"
                value={contentForm.hero_title}
                onChange={(e) =>
                  setContentForm({ ...contentForm, hero_title: e.target.value })
                }
                required
              />
            </label>
            <label className="field">
              <span>Hero Subtitle</span>
              <input
                type="text"
                value={contentForm.hero_subtitle}
                onChange={(e) =>
                  setContentForm({ ...contentForm, hero_subtitle: e.target.value })
                }
                required
              />
            </label>
            <label className="field">
              <span>About Summary</span>
              <input
                type="text"
                value={contentForm.about_summary}
                onChange={(e) =>
                  setContentForm({ ...contentForm, about_summary: e.target.value })
                }
                required
              />
            </label>
            <label className="field">
              <span>Healthcare Tip Banner</span>
              <input
                type="text"
                value={contentForm.health_tip}
                onChange={(e) =>
                  setContentForm({ ...contentForm, health_tip: e.target.value })
                }
              />
            </label>
            <button type="submit" className="btn btn-primary" disabled={savingContent}>
              <Save size={16} />
              <span>{savingContent ? "Saving..." : "Save Website Content"}</span>
            </button>
          </form>
        </section>
      )}

      {selectedUser && (
        <div className="modal-backdrop" role="dialog" aria-modal="true">
          <div className="modal-card animate-fade-up">
            <div className="modal-header">
              <h2>User Details</h2>
              <button
                type="button"
                className="icon-btn"
                onClick={() => setSelectedUser(null)}
              >
                <X size={20} />
              </button>
            </div>
            <div className="detail-list">
              <p><strong>User ID:</strong> {selectedUser.id}</p>
              <p><strong>Full Name:</strong> {selectedUser.full_name}</p>
              <p><strong>Username:</strong> @{selectedUser.username}</p>
              <p><strong>Email:</strong> {selectedUser.email}</p>
              <p><strong>Mobile:</strong> {selectedUser.mobile_number}</p>
              <p><strong>Age / Gender:</strong> {selectedUser.age ?? "-"} / {selectedUser.gender || "-"}</p>
              <p><strong>Role:</strong> {selectedUser.role}</p>
              <p>
                <strong>Created Date:</strong>{" "}
                {selectedUser.created_at
                  ? new Date(selectedUser.created_at).toLocaleString()
                  : "-"}
              </p>
            </div>
          </div>
        </div>
      )}

      {editingUser && (
        <div className="modal-backdrop" role="dialog" aria-modal="true">
          <div className="modal-card animate-fade-up">
            <div className="modal-header">
              <h2>Update User Record</h2>
              <button
                type="button"
                className="icon-btn"
                onClick={() => setEditingUser(null)}
              >
                <X size={20} />
              </button>
            </div>

            <form onSubmit={handleSaveEdit} className="auth-form">
              <label className="field">
                <span>Full Name</span>
                <input
                  type="text"
                  value={editForm.full_name}
                  onChange={(e) =>
                    setEditForm({ ...editForm, full_name: e.target.value })
                  }
                  required
                />
              </label>

              <label className="field">
                <span>Email Address</span>
                <input
                  type="email"
                  value={editForm.email}
                  onChange={(e) =>
                    setEditForm({ ...editForm, email: e.target.value })
                  }
                  required
                />
              </label>

              <label className="field">
                <span>Mobile Number</span>
                <input
                  type="tel"
                  value={editForm.mobile_number}
                  onChange={(e) =>
                    setEditForm({ ...editForm, mobile_number: e.target.value })
                  }
                  required
                />
              </label>

              <label className="field">
                <span>Username</span>
                <input
                  type="text"
                  value={editForm.username}
                  onChange={(e) =>
                    setEditForm({ ...editForm, username: e.target.value })
                  }
                  required
                />
              </label>

              <label className="field">
                <span>Role</span>
                <select
                  value={editForm.role}
                  onChange={(e) =>
                    setEditForm({ ...editForm, role: e.target.value })
                  }
                >
                  <option value="user">user</option>
                  <option value="admin">admin</option>
                </select>
              </label>

              <button type="submit" className="btn btn-primary full-width" disabled={savingEdit}>
                {savingEdit ? "Updating..." : "Save Changes"}
              </button>
            </form>
          </div>
        </div>
      )}
    </main>
  );
}

export default AdminDashboard;
