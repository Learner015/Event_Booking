import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { AuthProvider } from "../context/AuthContext";
import ProtectedRoute from "./ProtectedRoute";
import AdminRoute from "./AdminRoute";

function renderAt(path, user) {
  localStorage.clear();
  if (user) localStorage.setItem("user", JSON.stringify(user));
  return render(
    <AuthProvider>
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/login" element={<p>login page</p>} />
          <Route path="/" element={<p>home page</p>} />
          <Route path="/secret" element={<ProtectedRoute><p>secret content</p></ProtectedRoute>} />
          <Route path="/admin" element={<AdminRoute><p>admin content</p></AdminRoute>} />
        </Routes>
      </MemoryRouter>
    </AuthProvider>
  );
}

test("logged-out visitors are sent to the login page", () => {
  renderAt("/secret", null);
  expect(screen.getByText("login page")).toBeInTheDocument();
});

test("logged-in users can open protected pages", () => {
  renderAt("/secret", { name: "U", role: "user" });
  expect(screen.getByText("secret content")).toBeInTheDocument();
});

test("normal users cannot open the admin page", () => {
  renderAt("/admin", { name: "U", role: "user" });
  expect(screen.queryByText("admin content")).not.toBeInTheDocument();
  expect(screen.getByText("home page")).toBeInTheDocument();
});

test("admins can open the admin page", () => {
  renderAt("/admin", { name: "A", role: "admin" });
  expect(screen.getByText("admin content")).toBeInTheDocument();
});
