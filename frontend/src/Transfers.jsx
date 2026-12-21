
import { useEffect, useState } from "react";

const API = "https://military-asset-management-1-sskk.onrender.com/api/transfers/";
const ASSETS_API = "https://military-asset-management-1-sskk.onrender.com/api/assets/";

function Transfers() {
  const [transfers, setTransfers] = useState([]);
  const [assets, setAssets] = useState([]);
  const [form, setForm] = useState({
    asset_id: "",
    source_base_id: "",
    destination_base_id: "",
    quantity: "",
    transfer_date: new Date().toISOString().slice(0, 10),
  });

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const token = localStorage.getItem("access_token");

  const request = async (url, options = {}) => {
    const response = await fetch(url, {
      ...options,
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
        ...options.headers,
      },
    });

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
      throw new Error(data.message || data.error || "Request failed");
    }

    return data;
  };

  const loadData = async () => {
    setLoading(true);
    setError("");

    try {
      const [transferData, assetData] = await Promise.all([
        request(API),
        request(ASSETS_API),
      ]);

      setTransfers(
        Array.isArray(transferData)
          ? transferData
          : transferData.transfers || transferData.data || []
      );

      setAssets(
        Array.isArray(assetData)
          ? assetData
          : assetData.assets || assetData.data || []
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleChange = (e) => {
    setForm({
      ...form,
      [e.target.name]: e.target.value,
    });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setMessage("");

    if (form.source_base_id === form.destination_base_id) {
      setError("Source and destination bases must be different.");
      return;
    }

    setSaving(true);

    try {
      await request(API, {
        method: "POST",
        body: JSON.stringify({
          asset_id: Number(form.asset_id),
          source_base_id: Number(form.source_base_id),
          destination_base_id: Number(form.destination_base_id),
          quantity: Number(form.quantity),
          transfer_date: form.transfer_date,
        }),
      });

      setMessage("Transfer request created successfully!");

      setForm({
        asset_id: "",
        source_base_id: "",
        destination_base_id: "",
        quantity: "",
        transfer_date: new Date().toISOString().slice(0, 10),
      });

      await loadData();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  const updateStatus = async (transfer, status) => {
    const confirmed = window.confirm(
      `Are you sure you want to mark this transfer as ${status}?`
    );

    if (!confirmed) return;

    setError("");
    setMessage("");

    try {
      await request(`${API}${transfer.id}/status`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      });

      setMessage(`Transfer marked as ${status}.`);
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  const getStatusClass = (status) => {
    const value = (status || "").toLowerCase();

    if (value === "completed") return "status-completed";
    if (value === "cancelled") return "status-cancelled";

    return "status-pending";
  };

  return (
    <div className="transfer-page">
      <div className="transfer-header">
        <div>
          <h1>Transfer Management</h1>
          <p>Manage asset transfers between bases.</p>
        </div>

        <button className="inventory-refresh" onClick={loadData}>
          ↻ Refresh
        </button>
      </div>

      {message && <div className="inventory-success">{message}</div>}
      {error && <div className="inventory-error">{error}</div>}

      <section className="inventory-form-card">
        <h2>Create New Transfer</h2>
        <p>Enter the asset transfer information.</p>

        <form onSubmit={handleSubmit}>
          <div className="asset-form-grid">
            <div>
              <label>Select Asset</label>
              <select
                name="asset_id"
                value={form.asset_id}
                onChange={handleChange}
                required
              >
                <option value="">Choose an asset</option>
                {assets.map((asset) => (
                  <option key={asset.id} value={asset.id}>
                    {asset.name} (ID: {asset.id})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label>Transfer Quantity</label>
              <input
                type="number"
                name="quantity"
                min="1"
                value={form.quantity}
                onChange={handleChange}
                required
              />
            </div>

            <div>
              <label>Source Base</label>
              <select
                name="source_base_id"
                value={form.source_base_id}
                onChange={handleChange}
                required
              >
                <option value="">Select source base</option>
                <option value="1">North Base</option>
                <option value="2">South Base</option>
                <option value="3">Central Base</option>
              </select>
            </div>

            <div>
              <label>Destination Base</label>
              <select
                name="destination_base_id"
                value={form.destination_base_id}
                onChange={handleChange}
                required
              >
                <option value="">Select destination base</option>
                <option value="1">North Base</option>
                <option value="2">South Base</option>
                <option value="3">Central Base</option>
              </select>
            </div>

            <div>
              <label>Transfer Date</label>
              <input
                type="date"
                name="transfer_date"
                value={form.transfer_date}
                onChange={handleChange}
                required
              />
            </div>
          </div>

          <div className="asset-form-actions">
            <button
              type="submit"
              disabled={saving || assets.length === 0}
            >
              {saving ? "Creating..." : "Create Transfer"}
            </button>
          </div>

          {assets.length === 0 && !loading && (
            <p className="empty-message">
              Add an asset in Inventory Management before creating a transfer.
            </p>
          )}
        </form>
      </section>

      <section className="inventory-table-card">
        <div className="inventory-table-heading">
          <div>
            <h2>Transfer Records</h2>
            <p>{transfers.length} transfer records</p>
          </div>
        </div>

        {loading ? (
          <p className="inventory-empty">Loading transfers...</p>
        ) : transfers.length === 0 ? (
          <p className="inventory-empty">No transfer records available.</p>
        ) : (
          <div className="table-scroll">
            <table className="asset-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Asset</th>
                  <th>Source Base</th>
                  <th>Destination Base</th>
                  <th>Quantity</th>
                  <th>Date</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>

              <tbody>
                {transfers.map((transfer) => {
                  const status = transfer.status || "Pending";

                  return (
                    <tr key={transfer.id}>
                      <td>{transfer.id}</td>

                      <td>
                        {transfer.asset_name ||
                          transfer.asset?.name ||
                          `Asset #${transfer.asset_id}`}
                      </td>

                      <td>
                        {transfer.source_base_name ||
                          transfer.source_base?.name ||
                          `Base #${transfer.source_base_id}`}
                      </td>

                      <td>
                        {transfer.destination_base_name ||
                          transfer.destination_base?.name ||
                          `Base #${transfer.destination_base_id}`}
                      </td>

                      <td>{transfer.quantity}</td>

                      <td>{transfer.transfer_date}</td>

                      <td>
                        <span className={`transfer-status ${getStatusClass(status)}`}>
                          {status}
                        </span>
                      </td>

                      <td>
                        {status.toLowerCase() === "pending" ? (
                          <div className="transfer-actions">
                            <button
                              className="complete-transfer"
                              onClick={() =>
                                updateStatus(transfer, "Completed")
                              }
                            >
                              Complete
                            </button>

                            <button
                              className="delete-asset"
                              onClick={() =>
                                updateStatus(transfer, "Cancelled")
                              }
                            >
                              Cancel
                            </button>
                          </div>
                        ) : (
                          <span className="action-finished">No action</span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}

export default Transfers;
