import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import api, { errMsg } from "../api/api";

export default function Register() {
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [error, setError] = useState("");
  const nav = useNavigate();

  const submit = async (e) => {
    e.preventDefault();
    try {
      await api.post("/auth/register", form);
      nav("/login");
    } catch (err) {
      setError(errMsg(err));
    }
  };

  return (
    <div className="min-h-[80vh] flex items-center justify-center p-4">
      <form onSubmit={submit} className="bg-white shadow rounded-xl p-6 w-full max-w-sm space-y-3">
        <h2 className="text-xl font-bold">Register</h2>
        {error && <p className="text-red-600 text-sm">{error}</p>}
        <input className="border w-full rounded p-2" placeholder="Name" required
          onChange={(e) => setForm({ ...form, name: e.target.value })} />
        <input className="border w-full rounded p-2" placeholder="Email" type="email" required
          onChange={(e) => setForm({ ...form, email: e.target.value })} />
        <input className="border w-full rounded p-2" placeholder="Password (8+ chars, letter + number)" type="password" required
          onChange={(e) => setForm({ ...form, password: e.target.value })} />
        <button className="bg-indigo-600 text-white w-full py-2 rounded">Create account</button>
        <p className="text-sm">Have an account? <Link to="/login" className="text-indigo-600">Login</Link></p>
      </form>
    </div>
  );
}
