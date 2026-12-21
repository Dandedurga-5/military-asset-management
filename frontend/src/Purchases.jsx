
import { useEffect, useState } from "react";

const API = "https://military-asset-management-1-sskk.onrender.com/api/purchases/";

function Purchases() {
  const [purchases, setPurchases] = useState([]);
  const [assets, setAssets] = useState([]);
  const [form, setForm] = useState({
    asset_id: "",
    quantity: "",
    total_cost: "",
    purchase_date: new Date().toISOString().slice(0, 10),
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
      const [purchaseData, assetData] = await Promise.all([
        request(API),
        request("https://military-asset-management-1-sskk.onrender.com/api/assets/"),
      ]);

      setPurchases(
        Array.isArray(purchaseData)
          ? purchaseData
          : purchaseData.purchases || purchaseData.data || []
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
    setForm({ ...form, [e.target.name]: e.target.value });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    setMessage("");

    try {
      await request(API, {
        method: "POST",
        body: JSON.stringify({
          asset_id: Number(form.asset_id),
          quantity: Number(form.quantity),
          total_cost: Number(form.total_cost),
          purchase_date: form.purchase_date,
        }),
      });

      setMessage("Purchase recorded successfully!");

      setForm({
        asset_id: "",
        quantity: "",
        total_cost: "",
        purchase_date: new Date().toISOString().slice(0, 10),
      });

      await loadData();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (purchase) => {
    if (!window.confirm("Delete this purchase record?")) return;

    setError("");
    setMessage("");

    try {
      await request(`${API}${purchase.id}`, {
        method: "DELETE",
      });

      setMessage("Purchase record deleted successfully.");
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="purchase-page">
      <div className="purchase-header">
        <div>
          <h1>Purchase Management</h1>
          <p>Record and monitor asset purchases.</p>
        </div>
        <button className="inventory-refresh" onClick={loadData}>
          ↻ Refresh
        </button>
      </div>

      {message && <div className="inventory-success">{message}</div>}
      {error && <div className="inventory-error">{error}</div>}

      <section className="inventory-form-card">
        <h2>Record New Purchase</h2>
        <p>Enter the purchase information.</p>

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
              <label>Purchase Quantity</label>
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
              <label>Total Cost (₹)</label>
              <input
                type="number"
                name="total_cost"
                min="0"
                step="0.01"
                value={form.total_cost}
                onChange={handleChange}
                required
              />
            </div>

            <div>
              <label>Purchase Date</label>
              <input
                type="date"
                name="purchase_date"
                value={form.purchase_date}
                onChange={handleChange}
                required
              />
            </div>
          </div>

          <div className="asset-form-actions">
            <button type="submit" disabled={saving || assets.length === 0}>
              {saving ? "Saving..." : "Record Purchase"}
            </button>
          </div>

          {assets.length === 0 && !loading && (
            <p className="empty-message">
              Add an asset in Inventory Management before recording a purchase.
            </p>
          )}
        </form>
      </section>

      <section className="inventory-table-card">
        <div className="inventory-table-heading">
          <div>
            <h2>Purchase Records</h2>
            <p>{purchases.length} purchase records</p>
          </div>
        </div>

        {loading ? (
          <p className="inventory-empty">Loading purchases...</p>
        ) : purchases.length === 0 ? (
          <p className="inventory-empty">No purchase records available.</p>
        ) : (
          <div className="table-scroll">
            <table className="asset-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Asset</th>
                  <th>Quantity</th>
                  <th>Total Cost</th>
                  <th>Purchase Date</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {purchases.map((purchase) => (
                  <tr key={purchase.id}>
                    <td>{purchase.id}</td>
                    <td>
                      {purchase.asset_name || purchase.asset?.name || `Asset #${purchase.asset_id}`}
                    </td>
                    <td>{purchase.quantity}</td>
                    <td>
                      ₹{Number(purchase.total_cost || 0).toLocaleString("en-IN")}
                    </td>
                    <td>{purchase.purchase_date}</td>
                    <td>
                      <button
                        className="delete-asset"
                        onClick={() => handleDelete(purchase)}
                      >
                        Delete
                      </button>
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

export default Purchases;
