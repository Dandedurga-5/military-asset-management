import { useEffect, useState } from "react";

const API = "https://military-asset-management-1-sskk.onrender.com";

function Assignments() {
  const token = localStorage.getItem("access_token") || "";
  const [assignments, setAssignments] = useState([]);
  const [assets, setAssets] = useState([]);
  const [form, setForm] = useState({
    asset_id: "",
    personnel_name: "",
    assigned_quantity: "",
    expended_quantity: "0",
    assignment_date: new Date().toISOString().slice(0, 10),
  });
  const [editingId, setEditingId] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const request = async (url, options = {}) => {
    const response = await fetch(`${API}${url}`, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
        ...options.headers,
      },
    });

    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(data.message || data.error || `Request failed (${response.status})`);
    }
    return data;
  };

  const loadData = async () => {
    setLoading(true);
    setError("");
    try {
      const [assignmentData, assetData] = await Promise.all([
        request("/api/assignments/"),
        request("/api/assets/"),
      ]);
      setAssignments(
        assignmentData.assignments ||
        assignmentData.data?.assignments ||
        assignmentData.data ||
        []
      );
      setAssets(assetData.assets || assetData.data?.assets || assetData.data || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const resetForm = () => {
    setForm({
      asset_id: "",
      personnel_name: "",
      assigned_quantity: "",
      expended_quantity: "0",
      assignment_date: new Date().toISOString().slice(0, 10),
    });
    setEditingId(null);
  };

  const handleChange = (event) => {
    const { name, value } = event.target;
    setForm((current) => ({ ...current, [name]: value }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setSaving(true);
    setError("");
    setSuccess("");

    const payload = {
      personnel_name: form.personnel_name.trim(),
      assigned_quantity: Number(form.assigned_quantity),
      expended_quantity: Number(form.expended_quantity),
      assignment_date: form.assignment_date,
    };

    if (!editingId) payload.asset_id = Number(form.asset_id);

    try {
      await request(
        editingId
          ? `/api/assignments/${editingId}`
          : "/api/assignments/",
        {
          method: editingId ? "PUT" : "POST",
          body: JSON.stringify(payload),
        }
      );

      setSuccess(editingId ? "Assignment updated successfully." : "Assignment created successfully.");
      resetForm();
      await loadData();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  const startEdit = (item) => {
    setEditingId(item.id);
    setForm({
      asset_id: String(item.asset_id),
      personnel_name: item.personnel_name || "",
      assigned_quantity: String(item.assigned_quantity),
      expended_quantity: String(item.expended_quantity),
      assignment_date: item.assignment_date || new Date().toISOString().slice(0, 10),
    });
    setError("");
    setSuccess("");
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const handleDelete = async (item) => {
    if (!window.confirm(`Delete the assignment for ${item.personnel_name}?`)) return;

    setError("");
    setSuccess("");
    try {
      const result = await request(`/api/assignments/${item.id}`, {
        method: "DELETE",
      });
      setSuccess(
        `${result.message || "Assignment deleted successfully."} Returned quantity: ${result.returned_quantity ?? 0}.`
      );
      if (editingId === item.id) resetForm();
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  const selectedAsset = assets.find((asset) => String(asset.id) === String(form.asset_id));
  const getAssetName = (item) =>
    item.asset_name || item.asset?.name ||
    assets.find((asset) => asset.id === item.asset_id)?.name ||
    `Asset #${item.asset_id}`;

  return (
    <div className="assignment-page">
      <div className="assignment-header">
        <div>
          <h1>Assignment Management</h1>
          <p>Assign available inventory to personnel and track usage.</p>
        </div>
        <button className="inventory-refresh" onClick={loadData} disabled={loading}>
          ↻ {loading ? "Refreshing..." : "Refresh"}
        </button>
      </div>

      {error && <div className="inventory-error">{error}</div>}
      {success && <div className="inventory-success">{success}</div>}

      <section className="inventory-form-card">
        <h2>{editingId ? "Update Assignment" : "Create New Assignment"}</h2>
        <p>
          {editingId
            ? "Update personnel details and assignment quantities."
            : "Select an asset and enter the assignment details."}
        </p>

        <form onSubmit={handleSubmit}>
          <div className="asset-form-grid">
            <div>
              <label htmlFor="assignment-asset">Asset</label>
              <select
                id="assignment-asset"
                name="asset_id"
                value={form.asset_id}
                onChange={handleChange}
                required
                disabled={Boolean(editingId)}
              >
                <option value="">Select an asset</option>
                {assets.map((asset) => (
                  <option key={asset.id} value={asset.id}>
                    {asset.name} — Available: {asset.quantity ?? 0}
                    {asset.base_name ? ` — ${asset.base_name}` : ""}
                  </option>
                ))}
              </select>
              {selectedAsset && !editingId && (
                <small className="assignment-help">
                  Available quantity: {selectedAsset.quantity ?? 0} {selectedAsset.unit || "Units"}
                </small>
              )}
            </div>

            <div>
              <label htmlFor="personnel-name">Personnel Name</label>
              <input
                id="personnel-name"
                name="personnel_name"
                value={form.personnel_name}
                onChange={handleChange}
                placeholder="Enter personnel name"
                maxLength="150"
                required
              />
            </div>

            <div>
              <label htmlFor="assigned-quantity">Assigned Quantity</label>
              <input
                id="assigned-quantity"
                name="assigned_quantity"
                type="number"
                min="1"
                step="1"
                value={form.assigned_quantity}
                onChange={handleChange}
                placeholder="Enter assigned quantity"
                required
              />
            </div>

            <div>
              <label htmlFor="expended-quantity">Expended Quantity</label>
              <input
                id="expended-quantity"
                name="expended_quantity"
                type="number"
                min="0"
                step="1"
                value={form.expended_quantity}
                onChange={handleChange}
                required
              />
            </div>

            <div>
              <label htmlFor="assignment-date">Assignment Date</label>
              <input
                id="assignment-date"
                name="assignment_date"
                type="date"
                value={form.assignment_date}
                onChange={handleChange}
                required
              />
            </div>
          </div>

          <div className="asset-form-actions assignment-form-actions">
            {editingId && (
              <button
                type="button"
                className="assignment-cancel"
                onClick={resetForm}
              >
                Cancel Edit
              </button>
            )}
            <button type="submit" disabled={saving}>
              {saving
                ? "Saving..."
                : editingId
                ? "Update Assignment"
                : "Create Assignment"}
            </button>
          </div>
        </form>
      </section>

      <section className="inventory-table-card">
        <div className="inventory-table-heading">
          <div>
            <h2>Assignment Records</h2>
            <p>{assignments.length} assignment record(s)</p>
          </div>
        </div>

        {loading ? (
          <div className="empty-message">Loading assignments...</div>
        ) : assignments.length === 0 ? (
          <div className="inventory-empty">No assignment records found.</div>
        ) : (
          <div className="table-scroll">
            <table className="asset-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Asset</th>
                  <th>Personnel</th>
                  <th>Base</th>
                  <th>Assigned</th>
                  <th>Expended</th>
                  <th>Remaining</th>
                  <th>Date</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {assignments.map((item) => (
                  <tr key={item.id}>
                    <td>#{item.id}</td>
                    <td>{getAssetName(item)}</td>
                    <td>{item.personnel_name}</td>
                    <td>{item.base_name || "—"}</td>
                    <td>{item.assigned_quantity}</td>
                    <td>{item.expended_quantity}</td>
                    <td>
                      <span className="assignment-remaining">
                        {item.remaining_quantity ??
                          Number(item.assigned_quantity || 0) - Number(item.expended_quantity || 0)}
                      </span>
                    </td>
                    <td>{item.assignment_date || "—"}</td>
                    <td>
                      <div className="assignment-actions">
                        <button className="edit-asset" onClick={() => startEdit(item)}>
                          Edit
                        </button>
                        <button className="delete-asset" onClick={() => handleDelete(item)}>
                          Delete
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
    </div>
  );
}

export default Assignments;
