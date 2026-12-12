import { useEffect, useState } from "react";
import api, { errMsg } from "../api/api";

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
  const [error, setError] = useState("");

  const load = async () => setEvents((await api.get("/events")).data);
  useEffect(() => { load(); }, []);

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setError("");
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
      if (editId) await api.put(`/events/${editId}`, body);
      else await api.post("/events", body);
      setForm(blank);
      setEditId(null);
      load();
    } catch (err) {
      setError(errMsg(err));
    }
  };

  const edit = (ev) => {
    setEditId(ev.id);
    setForm({ ...ev, date_time: toLocalInput(ev.date_time) });
  };

  const remove = async (id) => {
    if (!window.confirm("Delete this event?")) return;
    try {
      await api.delete(`/events/${id}`);
      load();
    } catch (err) {
      setError(errMsg(err));
    }
  };

  const addSeats = async (id) => {
    const seats = Number(window.prompt("How many seats to add?"));
    if (!seats) return;
    try {
      await api.post(`/events/${id}/add-seats`, { seats });
      load();
    } catch (err) {
      setError(errMsg(err));
    }
  };

  const input = "border rounded p-2 text-sm";

  return (
    <div className="p-6 max-w-6xl mx-auto">
      <h2 className="text-xl font-bold mb-4">Admin Panel</h2>
      <form onSubmit={submit} className="bg-white shadow rounded-xl p-4 grid grid-cols-2 md:grid-cols-4 gap-2 mb-6">
        <input className={input} placeholder="Code" required value={form.code} onChange={set("code")} />
        <input className={input} placeholder="Name" required value={form.name} onChange={set("name")} />
        <input className={input} placeholder="Venue" required value={form.venue} onChange={set("venue")} />
        <select className={input} value={form.category} onChange={set("category")}>
          {["concert", "conference", "sports", "theatre"].map((c) => <option key={c}>{c}</option>)}
        </select>
        <input className={input} type="datetime-local" required value={form.date_time} onChange={set("date_time")} />
        <input className={input} type="number" min="0" placeholder="Price" required value={form.price} onChange={set("price")} />
        <input className={input} type="number" min="0" placeholder="Seats" required value={form.seats_available} onChange={set("seats_available")} />
        <button className="bg-indigo-600 text-white rounded">{editId ? "Update" : "Add Event"}</button>
        {error && <p className="text-red-600 text-sm col-span-full">{error}</p>}
      </form>

      <div className="space-y-2">
        {events.map((ev) => (
          <div key={ev.id} className="bg-white shadow rounded-xl p-3 flex flex-wrap justify-between items-center gap-2">
            <div>
              <p className="font-semibold">{ev.name} <span className="text-xs text-gray-400">({ev.code})</span></p>
              <p className="text-sm text-gray-500">{new Date(ev.date_time).toLocaleString()} • Seats: {ev.seats_available}</p>
            </div>
            <div className="flex gap-2 text-sm">
              <button onClick={() => addSeats(ev.id)} className="border px-2 py-1 rounded">+ Seats</button>
              <button onClick={() => edit(ev)} className="border px-2 py-1 rounded">Edit</button>
              <button onClick={() => remove(ev.id)} className="border border-red-500 text-red-600 px-2 py-1 rounded">Delete</button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
