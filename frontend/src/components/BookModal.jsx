import { useState } from "react";
import api, { errMsg } from "../api/api";
import { noNegative } from "../utils/inputs";

export default function BookModal({ event, onClose, onDone }) {
  const [tickets, setTickets] = useState(1);
  const [error, setError] = useState("");

  const submit = async () => {
    try {
      await api.post(`/events/${event.id}/book`, { tickets: Number(tickets) });
      onDone();
    } catch (e) {
      setError(errMsg(e));
    }
  };

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center p-4">
      <div className="bg-white rounded-xl p-6 w-full max-w-sm">
        <h3 className="text-lg font-semibold mb-2">Book: {event.name}</h3>
        <label className="text-sm">Number of tickets</label>
        <input
          type="number" min="1" max={event.seats_available} value={tickets} onKeyDown={noNegative}
          onChange={(e) => setTickets(e.target.value)}
          className="border w-full rounded p-2 my-2"
        />
        <p className="text-sm mb-2">Total: ₹{event.price * (Number(tickets) || 0)}</p>
        {error && <p className="text-red-600 text-sm mb-2">{error}</p>}
        <div className="flex gap-2">
          <button onClick={submit} className="flex-1 bg-indigo-600 text-white py-2 rounded">Confirm</button>
          <button onClick={onClose} className="flex-1 border py-2 rounded">Cancel</button>
        </div>
      </div>
    </div>
  );
}
