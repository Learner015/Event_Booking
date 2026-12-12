export default function EventCard({ event, onBook }) {
  const started = new Date(event.date_time) <= new Date();
  const soldOut = event.seats_available === 0;
  const disabled = started || soldOut;

  return (
    <div className="bg-white rounded-xl shadow p-5 flex flex-col gap-2">
      <span className="text-xs uppercase bg-indigo-100 text-indigo-700 self-start px-2 py-1 rounded">
        {event.category}
      </span>
      <h3 className="text-lg font-semibold">{event.name}</h3>
      <p className="text-sm text-gray-500">📍 {event.venue}</p>
      <p className="text-sm text-gray-500">🕒 {new Date(event.date_time).toLocaleString()}</p>
      <p className="font-bold">₹{event.price}</p>
      <p className="text-sm">Seats left: {event.seats_available}</p>
      <button
        disabled={disabled}
        onClick={() => onBook(event)}
        className="mt-2 bg-indigo-600 text-white py-2 rounded disabled:bg-gray-300 disabled:cursor-not-allowed"
      >
        {soldOut ? "Sold Out" : started ? "Started" : "Book"}
      </button>
    </div>
  );
}
