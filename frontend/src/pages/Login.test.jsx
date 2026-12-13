import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";
import { AuthProvider } from "../context/AuthContext";

vi.mock("../api/api", () => ({
  default: { post: vi.fn() },
  errMsg: (e) => e.response?.data?.detail ?? "Something went wrong",
}));
import api from "../api/api";
import Login from "./Login";

const setup = () =>
  render(
    <AuthProvider>
      <MemoryRouter><Login /></MemoryRouter>
    </AuthProvider>
  );

test("shows the server's error message when login fails", async () => {
  api.post.mockRejectedValueOnce({ response: { data: { detail: "Invalid email or password" } } });
  setup();
  fireEvent.change(screen.getByPlaceholderText("Email"), { target: { value: "a@b.com" } });
  fireEvent.change(screen.getByPlaceholderText("Password"), { target: { value: "wrong-pass1" } });
  fireEvent.click(screen.getByRole("button", { name: "Login" }));
  await waitFor(() => expect(screen.getByText("Invalid email or password")).toBeInTheDocument());
});

test("stores the token and user after a successful login", async () => {
  api.post.mockResolvedValueOnce({ data: { access_token: "tok123", user: { name: "K", role: "user" } } });
  localStorage.clear();
  setup();
  fireEvent.change(screen.getByPlaceholderText("Email"), { target: { value: "a@b.com" } });
  fireEvent.change(screen.getByPlaceholderText("Password"), { target: { value: "Pass1234" } });
  fireEvent.click(screen.getByRole("button", { name: "Login" }));
  await waitFor(() => expect(localStorage.getItem("token")).toBe("tok123"));
});
