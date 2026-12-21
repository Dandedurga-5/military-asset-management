
import { useEffect, useState } from "react";

const API = "https://military-asset-management-1-sskk.onrender.com/api/assets/";

const emptyForm = {
  name: "",
  category_id: "1",
  base_id: "1",
  quantity: "0",
  unit: "Units",
};

function Inventory() {
  const [assets, setAssets] = useState([]);
  const [form, setForm] = useState(emptyForm);
  const [editingId, setEditingId] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const token = localStorage.getItem("access_token");

  const request = async (url, options = {}) => {
    const response = await fetch(url, {
      ...options,
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
        ...(options.headers || {}),
      },
    });

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
      throw new Error(data.message || data.error || "Request failed");
    }

    return data;
  };

  const loadAssets = async () => {
    setLoading(true);
    setError("");

    try {
      const data = await request(API);
      const list = Array.isArray(data)
        ? data
        : data.assets || data.data || [];

      setAssets(list);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAssets();
  }, []);

  const handleChange = (event) => {
    setForm({
      ...form,
      [event.target.name]: event.target.value,
    });
  };

  const resetForm = () => {
    setForm(emptyForm);
    setEditingId(null);
    setMessage("");
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setSaving(true);
    setMessage("");
    setError("");

    const payload = {
      name: form.name.trim(),
      category_id: Number(form.category_id),
      base_id: Number(form.base_id),
      quantity: Number(form.quantity),
      unit: form.unit.trim(),
    };

    try {
      if (editingId) {
        await request(`${API}${editingId}`, {
          method: "PUT",
          body: JSON.stringify(payload),
        });
        setMessage("Asset updated successfully.");
      } else {
        await request(API, {
          method: "POST",
          body: JSON.stringify(payload),
        });
        setMessage("Asset added successfully.");
      }

      resetForm();
      setMessage(
        editingId
          ? "Asset updated successfully."
          : "Asset added successfully."
      );
      await loadAssets();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  const handleEdit = (asset) => {
    setEditingId(asset.id);
    setForm({
      name: asset.name || "",
      category_id: String(asset.category_id || 1),
      base_id: String(asset.base_id || 1),
      quantity: String(asset.quantity ?? 0),
      unit: asset.unit || "Units",
    });
    setMessage("");
    setError("");
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const handleDelete = async (asset) => {
    const confirmed = window.confirm(
      `Are you sure you want to delete "${asset.name}"?`
    );

    if (!confirmed) return;

    setError("");
    setMessage("");

    try {
      await request(`${API}${asset.id}`, {
        method: "DELETE",
      });
      setMessage("Asset deleted successfully.");
      if (editingId === asset.id) resetForm();
      await loadAssets();
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="inventory-page">
      <div className="inventory-header">
        <div>
          <h1>Inventory Management</h1>
          <p>Manage and monitor registered assets across bases.</p>
        </div>
        <button className="inventory-refresh" onClick={loadAssets}>
          ↻ Refresh
        </button>
      </div>

      {message && <div className="inventory-success">{message}</div>}
      {error && <div className="inventory-error">{error}</div>}

      <section className="inventory-form-card">
        <h2>{editingId ? "Edit Asset" : "Add New Asset"}</h2>
        <p>Enter the asset details below.</p>

        <form className="asset-form" onSubmit={handleSubmit}>
          <div className="asset-form-grid">
            <div>
              <label>Asset Name</label>
              <input
                name="name"
                value={form.name}
                onChange={handleChange}
                placeholder="Example: Transport Vehicle"
                required
              />
            </div>

            <div>
              <label>Category</label>
              <select
                name="category_id"
                value={form.category_id}
                onChange={handleChange}
                required
              >
                <option value="1">Vehicles</option>
                <option value="2">Equipment</option>
                <option value="3">Communication</option>
                <option value="4">Supplies</option>
              </select>
            </div>

            <div>
              <label>Base</label>
              <select
                name="base_id"
                value={form.base_id}
                onChange={handleChange}
                required
              >
                <option value="1">North Base</option>
                <option value="2">South Base</option>
                <option value="3">Central Base</option>
              </select>
            </div>

            <div>
              <label>Quantity</label>
              <input
                type="number"
                name="quantity"
                min="0"
                value={form.quantity}
                onChange={handleChange}
                required
              />
            </div>

            <div>
              <label>Unit</label>
              <input
                name="unit"
                value={form.unit}
                onChange={handleChange}
                placeholder="Units"
                required
              />
            </div>
          </div>

          <div className="asset-form-actions">
            <button type="submit" disabled={saving}>
              {saving
                ? "Saving..."
                : editingId
                  ? "Update Asset"
                  : "Add Asset"}
            </button>

            {editingId && (
              <button
                type="button"
                className="cancel-edit"
                onClick={resetForm}
              >
                Cancel
              </button>
            )}
          </div>
        </form>
      </section>

      <section className="inventory-table-card">
        <div className="inventory-table-heading">
          <div>
            <h2>Asset Records</h2>
            <p>{assets.length} registered asset records</p>
          </div>
        </div>

        {loading ? (
          <p className="inventory-empty">Loading assets...</p>
        ) : assets.length === 0 ? (
          <p className="inventory-empty">
            No assets found. Add your first asset using the form above.
          </p>
        ) : (
          <div className="table-scroll">
            <table className="asset-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Asset Name</th>
                  <th>Category</th>
                  <th>Base</th>
                  <th>Quantity</th>
                  <th>Unit</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {assets.map((asset) => (
                  <tr key={asset.id}>
                    <td>{asset.id}</td>
                    <td><strong>{asset.name}</strong></td>
                    <td>{asset.category_name || asset.category?.name || "-"}</td>
                    <td>{asset.base_name || asset.base?.name || "-"}</td>
                    <td>{asset.quantity}</td>
                    <td>{asset.unit || "Units"}</td>
                    <td>
                      <div className="asset-actions">
                        <button
                          className="edit-asset"
                          onClick={() => handleEdit(asset)}
                        >
                          Edit
                        </button>
                        <button
                          className="delete-asset"
                          onClick={() => handleDelete(asset)}
                        >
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

export default Inventory;
