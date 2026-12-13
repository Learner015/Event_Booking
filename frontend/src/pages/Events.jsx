import { useEffect, useState } from "react";
import api from "../api/api";
import EventCard from "../components/EventCard";
import BookModal from "../components/BookModal";
import { noNegative, stripMinus } from "../utils/inputs";

const empty = { name: "", venue: "", category: "", date_from: "", date_to: "", min_price: "", max_price: "" };

// Send the user's *local* day boundaries (as UTC instants) so the date filter
// matches the dates shown on the cards, whatever time zone the user is in.
const startOfLocalDay = (d) => new Date(`${d}T00:00:00`).toISOString();
const endOfLocalDay = (d) => new Date(`${d}T23:59:59.999`).toISOString();

export default function Events() {
  const [events, setEvents] = useState([]);
  const [filters, setFilters] = useState(empty);
  const [selected, setSelected] = useState(null);

  const load = async (f = filters) => {
    const params = Object.fromEntries(Object.entries(f).filter(([, v]) => v !== ""));
    if (params.date_from) params.date_from = startOfLocalDay(params.date_from);
    if (params.date_to) params.date_to = endOfLocalDay(params.date_to);
    const url = Object.keys(params).length ? "/events/search" : "/events";
    const { data } = await api.get(url, { params });
    setEvents(data);
  };

  useEffect(() => { load(empty); }, []);

  const set = (k) => (e) => setFilters({ ...filters, [k]: e.target.value });
  // Dates and category apply instantly; text/price fields apply on Search / Enter.
  const setAndSearch = (k) => (e) => {
    const next = { ...filters, [k]: e.target.value };
    setFilters(next);
    load(next);
  };
  const input = "border rounded p-2 text-sm";

  return (
    <div className="p-6 max-w-6xl mx-auto">
      <form
        onSubmit={(e) => { e.preventDefault(); load(); }}
        className="bg-white shadow rounded-xl p-4 mb-6 grid grid-cols-2 md:grid-cols-4 gap-2"
      >
        <input className={input} placeholder="Name" value={filters.name} onChange={set("name")} />
        <input className={input} placeholder="Venue" value={filters.venue} onChange={set("venue")} />
        <select className={input} value={filters.category} onChange={setAndSearch("category")}>
          <option value="">All categories</option>
          {["concert", "conference", "sports", "theatre"].map((c) => <option key={c}>{c}</option>)}
        </select>
        <label className="text-xs text-gray-500 flex flex-col">From date
          <input className={input} type="date" value={filters.date_from} max={filters.date_to || undefined}
            onChange={setAndSearch("date_from")} />
        </label>
        <label className="text-xs text-gray-500 flex flex-col">To date
          <input className={input} type="date" value={filters.date_to} min={filters.date_from || undefined}
            onChange={setAndSearch("date_to")} />
        </label>
        <input className={input} type="number" min="0" placeholder="Min price" value={filters.min_price} onKeyDown={noNegative}
          onChange={(e) => setFilters({ ...filters, min_price: stripMinus(e.target.value) })} />
        <input className={input} type="number" min="0" placeholder="Max price" value={filters.max_price} onKeyDown={noNegative}
          onChange={(e) => setFilters({ ...filters, max_price: stripMinus(e.target.value) })} />
        <div className="flex gap-2">
          <button className="flex-1 bg-indigo-600 text-white rounded">Search</button>
          <button type="button" onClick={() => { setFilters(empty); load(empty); }} className="flex-1 border rounded">Reset</button>
        </div>
      </form>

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
