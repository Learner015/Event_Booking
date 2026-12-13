import { render, screen, fireEvent } from "@testing-library/react";
import { vi } from "vitest";
import EventCard from "./EventCard";

const hours = (h) => new Date(Date.now() + h * 3600 * 1000).toISOString();
const make = (over = {}) => ({
  id: 1, name: "Rock Night", venue: "Arena", category: "concert",
  date_time: hours(48), price: 100, seats_available: 10, ...over,
});

test("Book button is enabled for an upcoming event with seats and calls onBook", () => {
  const onBook = vi.fn();
  render(<EventCard event={make()} onBook={onBook} />);
  const button = screen.getByRole("button", { name: "Book" });
  expect(button).toBeEnabled();
  fireEvent.click(button);
  expect(onBook).toHaveBeenCalledWith(expect.objectContaining({ id: 1 }));
});

test("Book button is disabled and says Sold Out when no seats are left", () => {
  render(<EventCard event={make({ seats_available: 0 })} onBook={() => {}} />);
  expect(screen.getByRole("button", { name: "Sold Out" })).toBeDisabled();
});

test("Book button is disabled once the event has started", () => {
  render(<EventCard event={make({ date_time: hours(-1) })} onBook={() => {}} />);
  expect(screen.getByRole("button", { name: "Started" })).toBeDisabled();
});
