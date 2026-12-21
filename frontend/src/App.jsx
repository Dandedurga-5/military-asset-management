import { useEffect, useState } from "react";
import Inventory from "./Inventory";
import Purchases from "./Purchases";
import Transfers from "./Transfers";
import Assignments from "./Assignments";
import AuditLogs from "./AuditLogs";
import "./App.css";

const API = "https://military-asset-management-1-sskk.onrender.com";

function App() {
  const [token, setToken] = useState(
    localStorage.getItem("access_token") || ""
  );

  const [user, setUser] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem("user")) || null;
    } catch {
      return null;
    }
  });

  const [view, setView] = useState("dashboard");
  const [dashboard, setDashboard] = useState(null);
  const [email, setEmail] = useState("admin@example.com");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [dashboardLoading, setDashboardLoading] = useState(false);
  const [error, setError] = useState("");

  const request = async (url, options = {}) => {
    const response = await fetch(`${API}${url}`, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...options.headers,
      },
    });

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
      throw new Error(
        data.message || data.error || `Request failed (${response.status})`
      );
    }

    return data;
  };

  const handleLogout = () => {
    localStorage.removeItem("access_token");
    localStorage.removeItem("user");
    setToken("");
    setUser(null);
    setDashboard(null);
    setView("dashboard");
    setPassword("");
    setError("");
  };

  const loadDashboard = async () => {
    if (!token) return;

    setDashboardLoading(true);
    setError("");

    try {
      const data = await request("/api/dashboard/");
      setDashboard(data.dashboard || data.data || data);
    } catch (err) {
      setError(err.message);

      if (
        err.message.toLowerCase().includes("token") ||
        err.message.toLowerCase().includes("authorization")
      ) {
        handleLogout();
      }
    } finally {
      setDashboardLoading(false);
    }
  };

  useEffect(() => {
    if (token) {
      loadDashboard();
    }
  }, [token]);

  const handleLogin = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");

    try {
      const response = await fetch(`${API}/api/auth/login`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ email, password }),
      });

      const data = await response.json().catch(() => ({}));

      if (!response.ok) {
        throw new Error(data.message || data.error || "Login failed");
      }

      const accessToken = data.access_token || data.token;
      const loggedInUser = data.user || data.data?.user || null;

      if (!accessToken) {
        throw new Error("Login response did not contain an access token.");
      }

      localStorage.setItem("access_token", accessToken);

      if (loggedInUser) {
        localStorage.setItem("user", JSON.stringify(loggedInUser));
      }

      setToken(accessToken);
      setUser(loggedInUser);
      setView("dashboard");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const inventory = dashboard?.inventory || {};
  const purchases = dashboard?.purchases || {};
  const assignments = dashboard?.assignments || {};
  const transfers = dashboard?.transfers || {};

  const baseSummary = dashboard?.base_summary || [];
  const transferSummary = transfers?.status_summary || [];
  const recentActivity = dashboard?.recent_activity || [];

  const formatNumber = (value) =>
    Number(value || 0).toLocaleString("en-IN");

  const pageTitles = {
    dashboard: "Overview",
    inventory: "Inventory Management",
    purchases: "Purchase Management",
    transfers: "Transfer Management",
    assignments: "Assignment Management",
    audit: "Audit Logs",
  };

  if (!token) {
    return (
      <div className="login-page">
        <div className="login-card">
          <div className="login-logo">M</div>

          <h1>Military Asset Management</h1>
          <p className="login-subtitle">
            Sign in to manage and monitor assets.
          </p>

          {error && <div className="login-error">{error}</div>}

          <form onSubmit={handleLogin}>
            <label>Email Address</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="Enter your email"
              required
            />

            <label>Password</label>

            <div className="password-wrapper">
              <input
                type={showPassword ? "text" : "password"}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter your password"
                required
              />

              <button
                type="button"
                className="password-toggle"
                onClick={() => setShowPassword(!showPassword)}
              >
                {showPassword ? "Hide" : "Show"}
              </button>
            </div>

            <button
              className="login-button"
              type="submit"
              disabled={loading}
            >
              {loading ? "Signing in..." : "Sign In"}
            </button>
          </form>

          <p className="login-footer">
            Military Asset Management System
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="app-layout">
      <aside className="sidebar">
        <div className="sidebar-brand">
          <div className="brand-icon">M</div>

          <div>
            <h2>Military Assets</h2>
            <span>Management System</span>
          </div>
        </div>

        <div className="sidebar-section-title">MAIN MENU</div>

        <nav className="sidebar-nav">
          <button
            className={view === "dashboard" ? "nav-item active" : "nav-item"}
            onClick={() => setView("dashboard")}
          >
            <span className="nav-icon">▦</span>
            Overview
          </button>

          <button
            className={view === "inventory" ? "nav-item active" : "nav-item"}
            onClick={() => setView("inventory")}
          >
            <span className="nav-icon">▤</span>
            Inventory Management
          </button>

          <button
            className={view === "purchases" ? "nav-item active" : "nav-item"}
            onClick={() => setView("purchases")}
          >
            <span className="nav-icon">＋</span>
            Purchase Management
          </button>

          <button
            className={view === "transfers" ? "nav-item active" : "nav-item"}
            onClick={() => setView("transfers")}
          >
            <span className="nav-icon">⇄</span>
            Transfer Management
          </button>

          <button
            className={view === "assignments" ? "nav-item active" : "nav-item"}
            onClick={() => setView("assignments")}
          >
            <span className="nav-icon">♙</span>
            Assignment Management
          </button>

          <button
            className={view === "audit" ? "nav-item active" : "nav-item"}
            onClick={() => setView("audit")}
          >
            <span className="nav-icon">▣</span>
            Audit Logs
          </button>
        </nav>

        <div className="sidebar-bottom">
          <div className="user-profile">
            <div className="user-avatar">
              {(user?.name || user?.email || "A")
                .charAt(0)
                .toUpperCase()}
            </div>

            <div className="user-details">
              <strong>{user?.name || "Administrator"}</strong>
              <span>{user?.role || "Admin"}</span>
            </div>
          </div>

          <button className="logout-button" onClick={handleLogout}>
            ↪ Sign Out
          </button>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div>
            <h2>{pageTitles[view] || "Overview"}</h2>
            <p>Military Asset Management System</p>
          </div>

          <div className="topbar-user">
            <span className="status-dot"></span>
            <span>{user?.name || user?.email || "Administrator"}</span>
          </div>
        </header>

        <div className="page-content">
          {error && <div className="dashboard-error">{error}</div>}

          {view === "inventory" ? (
            <Inventory />
          ) : view === "purchases" ? (
            <Purchases />
          ) : view === "transfers" ? (
            <Transfers />
          ) : view === "assignments" ? (
            <Assignments />
          ) : view === "audit" ? (
            <AuditLogs />
          ) : (
            <>
              <div className="dashboard-heading">
                <div>
                  <h1>Dashboard Overview</h1>
                  <p>
                    Monitor asset inventory and management activities.
                  </p>
                </div>

                <button
                  className="refresh-button"
                  onClick={loadDashboard}
                  disabled={dashboardLoading}
                >
                  ↻ {dashboardLoading ? "Refreshing..." : "Refresh"}
                </button>
              </div>

              {dashboardLoading && !dashboard ? (
                <div className="loading-card">
                  Loading dashboard information...
                </div>
              ) : (
                <>
                  <div className="summary-grid">
                    <div className="summary-card">
                      <div className="summary-card-top">
                        <span className="summary-icon blue">▤</span>
                        <span className="summary-label">Asset Types</span>
                      </div>
                      <h2>{formatNumber(inventory.total_asset_types)}</h2>
                      <p>Registered inventory records</p>
                    </div>

                    <div className="summary-card">
                      <div className="summary-card-top">
                        <span className="summary-icon green">▣</span>
                        <span className="summary-label">
                          Total Inventory
                        </span>
                      </div>
                      <h2>{formatNumber(inventory.total_quantity)}</h2>
                      <p>Total available asset quantity</p>
                    </div>

                    <div className="summary-card">
                      <div className="summary-card-top">
                        <span className="summary-icon orange">₹</span>
                        <span className="summary-label">
                          Purchase Records
                        </span>
                      </div>
                      <h2>{formatNumber(purchases.total_records)}</h2>
                      <p>Recorded purchases</p>
                    </div>

                    <div className="summary-card">
                      <div className="summary-card-top">
                        <span className="summary-icon purple">⇄</span>
                        <span className="summary-label">
                          Total Transfers
                        </span>
                      </div>
                      <h2>{formatNumber(transfers.total_records)}</h2>
                      <p>Recorded asset transfers</p>
                    </div>
                  </div>

                  <div className="dashboard-grid">
                    <section className="dashboard-card">
                      <div className="card-heading">
                        <div>
                          <h3>Purchase Summary</h3>
                          <p>Overview of recorded purchases</p>
                        </div>
                        <span className="card-heading-icon">₹</span>
                      </div>

                      <div className="metric-row">
                        <span>Total Purchase Quantity</span>
                        <strong>
                          {formatNumber(purchases.total_quantity)}
                        </strong>
                      </div>

                      <div className="metric-row">
                        <span>Total Purchase Cost</span>
                        <strong>
                          ₹{formatNumber(purchases.total_cost)}
                        </strong>
                      </div>

                      <div className="metric-row">
                        <span>Number of Records</span>
                        <strong>
                          {formatNumber(purchases.total_records)}
                        </strong>
                      </div>
                    </section>

                    <section className="dashboard-card">
                      <div className="card-heading">
                        <div>
                          <h3>Assignment Summary</h3>
                          <p>Asset assignment information</p>
                        </div>
                        <span className="card-heading-icon">♙</span>
                      </div>

                      <div className="metric-row">
                        <span>Total Assignments</span>
                        <strong>
                          {formatNumber(assignments.total_records)}
                        </strong>
                      </div>

                      <div className="metric-row">
                        <span>Assigned Quantity</span>
                        <strong>
                          {formatNumber(assignments.total_assigned)}
                        </strong>
                      </div>

                      <div className="metric-row">
                        <span>Expended Quantity</span>
                        <strong>
                          {formatNumber(assignments.total_expended)}
                        </strong>
                      </div>
                    </section>
                  </div>

                  <div className="dashboard-grid">
                    <section className="dashboard-card">
                      <div className="card-heading">
                        <div>
                          <h3>Base-wise Inventory</h3>
                          <p>Inventory quantity by base</p>
                        </div>
                      </div>

                      {baseSummary.length === 0 ? (
                        <p className="empty-dashboard">
                          No base inventory information available.
                        </p>
                      ) : (
                        <div className="base-list">
                          {baseSummary.map((base, index) => (
                            <div
                              className="base-row"
                              key={base.base_id || index}
                            >
                              <div>
                                <span className="base-name">
                                  {base.base_name || base.name || "Base"}
                                </span>
                                <span className="base-description">
                                  Inventory quantity
                                </span>
                              </div>

                              <strong>
                                {formatNumber(base.total_quantity)}
                              </strong>
                            </div>
                          ))}
                        </div>
                      )}
                    </section>

                    <section className="dashboard-card">
                      <div className="card-heading">
                        <div>
                          <h3>Transfer Status</h3>
                          <p>Transfer activity overview</p>
                        </div>
                      </div>

                      {transferSummary.length === 0 ? (
                        <p className="empty-dashboard">
                          No transfer status information available.
                        </p>
                      ) : (
                        <div className="base-list">
                          {transferSummary.map((item, index) => (
                            <div
                              className="base-row"
                              key={item.status || index}
                            >
                              <span className="base-name">
                                {item.status || "Unknown"}
                              </span>
                              <strong>{formatNumber(item.count)}</strong>
                            </div>
                          ))}
                        </div>
                      )}

                      <div className="metric-row">
                        <span>Total Transfers</span>
                        <strong>
                          {formatNumber(transfers.total_records)}
                        </strong>
                      </div>
                    </section>
                  </div>

                  <section className="dashboard-card activity-card">
                    <div className="card-heading">
                      <div>
                        <h3>Recent Activity</h3>
                        <p>Latest system activities</p>
                      </div>
                    </div>

                    {recentActivity.length === 0 ? (
                      <p className="empty-dashboard">
                        No recent activity available.
                      </p>
                    ) : (
                      <div className="activity-list">
                        {recentActivity.map((activity, index) => (
                          <div
                            className="activity-row"
                            key={activity.id || index}
                          >
                            <div className="activity-dot"></div>

                            <div className="activity-information">
                              <strong>
                                {activity.action || "System activity"}
                              </strong>
                              <span>
                                {activity.details ||
                                  activity.entity_type ||
                                  "Activity recorded"}
                              </span>
                            </div>

                            <span className="activity-date">
                              {activity.created_at
                                ? new Date(
                                    activity.created_at
                                  ).toLocaleString()
                                : ""}
                            </span>
                          </div>
                        ))}
                      </div>
                    )}
                  </section>
                </>
              )}
            </>
          )}
        </div>
      </main>
    </div>
  );
}

export default App;
