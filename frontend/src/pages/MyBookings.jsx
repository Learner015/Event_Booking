import { useEffect, useState } from "react";
import api, { errMsg } from "../api/api";

export default function MyBookings() {
  const [bookings, setBookings] = useState([]);
  const [error, setError] = useState("");

  const load = async () => {
    const { data } = await api.get("/bookings/me");
    setBookings(data);
  };
  useEffect(() => { load(); }, []);

  const cancel = async (id) => {
    setError("");
    try {
      await api.post(`/bookings/${id}/cancel`);
      load();
    } catch (e) {
      setError(errMsg(e));
    }
  };

  const canCancel = (b) => b.status === "confirmed" && new Date(b.event_date_time) > new Date();

  return (
    <div className="p-6 max-w-4xl mx-auto">
      <h2 className="text-xl font-bold mb-4">My Bookings</h2>
      {error && <p className="text-red-600 mb-2">{error}</p>}
      <div className="space-y-3">
        {bookings.map((b) => (
          <div key={b.id} className="bg-white shadow rounded-xl p-4 flex flex-wrap justify-between items-center gap-2">
            <div>
              <p className="font-semibold">{b.event_name}</p>
              <p className="text-sm text-gray-500">
                {b.tickets} ticket(s) • ₹{b.total_price} • booked {new Date(b.booked_at).toLocaleString()}
              </p>
              <span className={`text-xs px-2 py-1 rounded ${b.status === "confirmed" ? "bg-green-100 text-green-700" : "bg-red-100 text-red-700"}`}>
                {b.status}
              </span>
            </div>
            {canCancel(b) && (
              <button onClick={() => cancel(b.id)} className="border border-red-500 text-red-600 px-3 py-1 rounded">
                Cancel
              </button>
            )}
          </div>
        ))}
        {bookings.length === 0 && <p className="text-gray-500">No bookings yet.</p>}
      </div>
    </div>
  );
}
