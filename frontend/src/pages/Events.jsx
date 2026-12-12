import { useEffect, useState } from "react";
import api from "../api/api";
import EventCard from "../components/EventCard";
import { noNegative, stripMinus } from "../utils/inputs";
import BookModal from "../components/BookModal";

const empty = { name: "", venue: "", category: "", date_from: "", date_to: "", min_price: "", max_price: "" };

export default function Events() {
  const [events, setEvents] = useState([]);
  const [filters, setFilters] = useState(empty);
  const [selected, setSelected] = useState(null);

  const load = async (f = filters) => {
    const params = Object.fromEntries(Object.entries(f).filter(([, v]) => v !== ""));
    const url = Object.keys(params).length ? "/events/search" : "/events";
    const { data } = await api.get(url, { params });
    setEvents(data);
  };

  useEffect(() => { load(empty); }, []);

  const set = (k) => (e) => setFilters({ ...filters, [k]: e.target.value });
  const input = "border rounded p-2 text-sm";

  return (
    <div className="p-6 max-w-6xl mx-auto">
      <div className="bg-white shadow rounded-xl p-4 mb-6 grid grid-cols-2 md:grid-cols-4 gap-2">
        <input className={input} placeholder="Name" value={filters.name} onChange={set("name")} />
        <input className={input} placeholder="Venue" value={filters.venue} onChange={set("venue")} />
        <select className={input} value={filters.category} onChange={set("category")}>
          <option value="">All categories</option>
          {["concert", "conference", "sports", "theatre"].map((c) => <option key={c}>{c}</option>)}
        </select>
        <input className={input} type="date" title="From date" value={filters.date_from} onChange={set("date_from")} />
        <input className={input} type="date" title="To date" value={filters.date_to} onChange={set("date_to")} />
        <input className={input} type="number" min="0" placeholder="Min price" value={filters.min_price} onKeyDown={noNegative}
          onChange={(e) => setFilters({ ...filters, min_price: stripMinus(e.target.value) })} />
        <input className={input} type="number" min="0" placeholder="Max price" value={filters.max_price} onKeyDown={noNegative}
          onChange={(e) => setFilters({ ...filters, max_price: stripMinus(e.target.value) })} />
        <div className="flex gap-2">
          <button onClick={() => load()} className="flex-1 bg-indigo-600 text-white rounded">Search</button>
          <button onClick={() => { setFilters(empty); load(empty); }} className="flex-1 border rounded">Reset</button>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {events.map((e) => <EventCard key={e.id} event={e} onBook={setSelected} />)}
      </div>
      {events.length === 0 && <p className="text-center text-gray-500">No events found.</p>}

      {selected && (
        <BookModal event={selected} onClose={() => setSelected(null)}
          onDone={() => { setSelected(null); load(); }} />
      )}
    </div>
  );
}
