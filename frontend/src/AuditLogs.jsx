import { useEffect, useState } from "react";

const API = "https://military-asset-management-1-sskk.onrender.com";

function AuditLogs() {
  const token = localStorage.getItem("access_token") || "";
  const [logs, setLogs] = useState([]);
  const [filters, setFilters] = useState({ actions: [], entity_types: [] });
  const [search, setSearch] = useState("");
  const [action, setAction] = useState("");
  const [entityType, setEntityType] = useState("");
  const [page, setPage] = useState(1);
  const [refreshKey, setRefreshKey] = useState(0);
  const [pagination, setPagination] = useState({ page: 1, total_pages: 1, total_records: 0, per_page: 20 });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const request = async (url) => {
    const response = await fetch(`${API}${url}`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.message || data.error || `Request failed (${response.status})`);
    return data;
  };

  useEffect(() => {
    let active = true;
    request("/api/audit/filters")
      .then((data) => { if (active) setFilters(data); })
      .catch((err) => { if (active) setError(err.message); });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    let active = true;
    const loadLogs = async () => {
      setLoading(true);
      setError("");
      try {
        const params = new URLSearchParams({ page: String(page), per_page: "20" });
        if (search.trim()) params.set("search", search.trim());
        if (action) params.set("action", action);
        if (entityType) params.set("entity_type", entityType);
        const data = await request(`/api/audit/?${params.toString()}`);
        if (active) {
          setLogs(data.audit_logs || []);
          setPagination(data.pagination || { page: 1, total_pages: 1, total_records: 0, per_page: 20 });
        }
      } catch (err) {
        if (active) setError(err.message);
      } finally {
        if (active) setLoading(false);
      }
    };
    loadLogs();
    return () => { active = false; };
  }, [page, search, action, entityType, refreshKey]);

  const updateFilter = (setter) => (event) => {
    setter(event.target.value);
    setPage(1);
  };

  const formatDate = (value) => value ? new Date(value).toLocaleString() : "—";

  return (
    <div className="audit-page">
      <div className="audit-header">
        <div>
          <h1>Audit Logs</h1>
          <p>Review and trace activities recorded across the system.</p>
        </div>
        <button className="inventory-refresh" onClick={() => setRefreshKey((current) => current + 1)} disabled={loading}>
          ↻ {loading ? "Loading..." : "Refresh"}
        </button>
      </div>

      {error && <div className="inventory-error">{error}</div>}

      <section className="audit-summary-row">
        <div className="audit-stat-card">
          <span>Total matching activities</span>
          <strong>{Number(pagination.total_records || 0).toLocaleString("en-IN")}</strong>
        </div>
        <div className="audit-stat-card">
          <span>Current page</span>
          <strong>{pagination.page || page} / {Math.max(1, pagination.total_pages || 1)}</strong>
        </div>
      </section>

      <section className="inventory-table-card audit-table-card">
        <div className="audit-filters">
          <div className="audit-search-field">
            <label htmlFor="audit-search">Search activities</label>
            <input id="audit-search" type="search" value={search} onChange={updateFilter(setSearch)} placeholder="Search action, entity or details" />
          </div>
          <div>
            <label htmlFor="audit-action">Action</label>
            <select id="audit-action" value={action} onChange={updateFilter(setAction)}>
              <option value="">All actions</option>
              {(filters.actions || []).map((item) => <option key={item} value={item}>{item}</option>)}
            </select>
          </div>
          <div>
            <label htmlFor="audit-entity">Entity type</label>
            <select id="audit-entity" value={entityType} onChange={updateFilter(setEntityType)}>
              <option value="">All entity types</option>
              {(filters.entity_types || []).map((item) => <option key={item} value={item}>{item}</option>)}
            </select>
          </div>
          <button className="audit-clear-button" onClick={() => { setSearch(""); setAction(""); setEntityType(""); setPage(1); }}>Clear filters</button>
        </div>

        <div className="audit-table-heading">
          <div>
            <h2>Activity History</h2>
            <p>Newest activities appear first.</p>
          </div>
        </div>

        {loading ? <div className="empty-message">Loading audit records...</div> : logs.length === 0 ? <div className="inventory-empty">No audit records match your filters.</div> : (
          <div className="table-scroll">
            <table className="asset-table audit-table">
              <thead>
                <tr><th>ID</th><th>User</th><th>Role</th><th>Action</th><th>Entity</th><th>Entity ID</th><th>Details</th><th>Date &amp; Time</th></tr>
              </thead>
              <tbody>
                {logs.map((log) => (
                  <tr key={log.id}>
                    <td>#{log.id}</td>
                    <td><strong>{log.user_name || "System"}</strong><small className="audit-email">{log.user_email || "—"}</small></td>
                    <td>{log.user_role || "—"}</td>
                    <td><span className="audit-action-pill">{log.action}</span></td>
                    <td>{log.entity_type || "—"}</td>
                    <td>{log.entity_id ?? "—"}</td>
                    <td className="audit-details-cell">{log.details || "—"}</td>
                    <td>{formatDate(log.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        <div className="audit-pagination">
          <span>Showing page {pagination.page || page} of {Math.max(1, pagination.total_pages || 1)}</span>
          <div>
            <button className="edit-asset" disabled={!pagination.has_previous || loading} onClick={() => setPage((current) => Math.max(1, current - 1))}>Previous</button>
            <button className="edit-asset" disabled={!pagination.has_next || loading} onClick={() => setPage((current) => current + 1)}>Next</button>
          </div>
        </div>
      </section>
    </div>
  );
}

export default AuditLogs;
