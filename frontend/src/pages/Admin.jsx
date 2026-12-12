import { useEffect, useState } from "react";
import api, { errMsg } from "../api/api";
import Dialog from "../components/Dialog";
import { noNegative } from "../utils/inputs";

const blank = { code: "", name: "", venue: "", category: "concert", date_time: "", price: "", seats_available: "" };

// API gives UTC ("...Z"); <input type="datetime-local"> wants local "YYYY-MM-DDTHH:mm".
const toLocalInput = (iso) => {
  const d = new Date(iso);
  const p = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}`;
};

export default function Admin() {
  const [events, setEvents] = useState([]);
  const [form, setForm] = useState(blank);
  const [editId, setEditId] = useState(null);
  const [toast, setToast] = useState(null);
  const [toDelete, setToDelete] = useState(null); // event waiting for delete confirmation
  const [seatsFor, setSeatsFor] = useState(null); // event getting more seats
  const [seats, setSeats] = useState("");
  const [busy, setBusy] = useState(false);

  const load = async () => setEvents((await api.get("/events")).data);
  useEffect(() => { load(); }, []);

  const notify = (type, text) => {
    setToast({ type, text });
    setTimeout(() => setToast(null), 4000);
  };

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    const body = {
      code: form.code,
      name: form.name,
      venue: form.venue,
      category: form.category,
      price: Number(form.price),
      seats_available: Number(form.seats_available),
      date_time: new Date(form.date_time).toISOString(),
    };
    try {
      if (editId) {
        delete body.seats_available; // seats are changed only via "+ Seats", so edits can't overwrite live bookings
        await api.put(`/events/${editId}`, body);
      }
      else await api.post("/events", body);
      notify("success", editId ? "Event updated" : "Event added");
      setForm(blank);
      setEditId(null);
      load();
    } catch (err) {
      notify("error", errMsg(err));
    }
  };

  const edit = (ev) => {
    setEditId(ev.id);
    setForm({ ...ev, date_time: toLocalInput(ev.date_time) });
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const doDelete = async () => {
    setBusy(true);
    try {
      await api.delete(`/events/${toDelete.id}`);
      notify("success", "Event deleted");
      load();
    } catch (err) {
      notify("error", errMsg(err));
    } finally {
      setBusy(false);
      setToDelete(null);
    }
  };

  const doAddSeats = async () => {
    const n = Number(seats);
    if (!Number.isInteger(n) || n < 1) return notify("error", "Enter a whole number of at least 1");
    setBusy(true);
    try {
      await api.post(`/events/${seatsFor.id}/add-seats`, { seats: n });
      notify("success", `Added ${n} seat(s)`);
      setSeatsFor(null);
      setSeats("");
      load();
    } catch (err) {
      notify("error", errMsg(err));
    } finally {
      setBusy(false);
    }
  };

  const input = "border rounded p-2 text-sm";

  return (
    <div className="p-6 max-w-6xl mx-auto">
      {toast && (
        <div className={`animate-pop fixed top-4 right-4 z-[60] rounded-lg px-4 py-3 text-sm font-medium text-white shadow-lg ${toast.type === "error" ? "bg-red-600" : "bg-green-600"}`}>
          {toast.text}
        </div>
      )}

      <h2 className="text-xl font-bold mb-4">Admin Panel</h2>
      <form onSubmit={submit} className="bg-white shadow rounded-xl p-4 grid grid-cols-2 md:grid-cols-4 gap-2 mb-6">
        <input className={input} placeholder="Code" required value={form.code} onChange={set("code")} />
        <input className={input} placeholder="Name" required value={form.name} onChange={set("name")} />
        <input className={input} placeholder="Venue" required value={form.venue} onChange={set("venue")} />
        <select className={input} value={form.category} onChange={set("category")}>
          {["concert", "conference", "sports", "theatre"].map((c) => <option key={c}>{c}</option>)}
        </select>
        <input className={input} type="datetime-local" required value={form.date_time} onChange={set("date_time")} />
        <input className={input} type="number" min="0" step="any" placeholder="Price" required
          value={form.price} onKeyDown={noNegative} onChange={set("price")} />
        <input className={input} type="number" min="0" step="1" placeholder="Seats" required={!editId} disabled={!!editId}
          title={editId ? "Use + Seats to change seats" : ""}
          value={form.seats_available} onKeyDown={noNegative} onChange={set("seats_available")} />
        <button className="bg-indigo-600 text-white rounded">{editId ? "Update" : "Add Event"}</button>
      </form>

      <div className="space-y-2">
        {events.map((ev) => (
          <div key={ev.id} className="bg-white shadow rounded-xl p-3 flex flex-wrap justify-between items-center gap-2">
            <div>
              <p className="font-semibold">{ev.name} <span className="text-xs text-gray-400">({ev.code})</span></p>
              <p className="text-sm text-gray-500">{new Date(ev.date_time).toLocaleString()} • Seats: {ev.seats_available}</p>
            </div>
            <div className="flex gap-2 text-sm">
              <button onClick={() => { setSeatsFor(ev); setSeats(""); }} className="border px-2 py-1 rounded">+ Seats</button>
              <button onClick={() => edit(ev)} className="border px-2 py-1 rounded">Edit</button>
              <button onClick={() => setToDelete(ev)} className="border border-red-500 text-red-600 px-2 py-1 rounded">Delete</button>
            </div>
          </div>
        ))}
      </div>

      {toDelete && (
        <Dialog icon="🗑️" title="Delete this event?" danger confirmText="Yes, delete" busy={busy}
          onConfirm={doDelete} onCancel={() => setToDelete(null)}>
          <b>{toDelete.name}</b> will be removed for good. This can't be undone.
        </Dialog>
      )}

      {seatsFor && (
        <Dialog icon="🎟️" title="Add seats" confirmText="Add seats" busy={busy}
          onConfirm={doAddSeats} onCancel={() => setSeatsFor(null)}>
          <p className="mb-3">{seatsFor.name} has <b>{seatsFor.seats_available}</b> seats now.</p>
          <input autoFocus type="number" min="1" step="1" placeholder="How many to add?"
            value={seats} onKeyDown={(e) => { noNegative(e); if (e.key === "Enter") doAddSeats(); }}
            onChange={(e) => setSeats(e.target.value)}
            className="border rounded-lg p-2 w-full text-center text-gray-900" />
        </Dialog>
      )}
    </div>
  );
}
