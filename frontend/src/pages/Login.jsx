import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import api, { errMsg } from "../api/api";
import { useAuth } from "../context/AuthContext";

export default function Login() {
  const [form, setForm] = useState({ email: "", password: "" });
  const [error, setError] = useState("");
  const { login } = useAuth();
  const nav = useNavigate();

  const submit = async (e) => {
    e.preventDefault();
    try {
      const { data } = await api.post("/auth/login", form);
      login(data.access_token, data.user);
      nav("/");
    } catch (err) {
      setError(errMsg(err));
    }
  };

  return (
    <div className="min-h-[80vh] flex items-center justify-center p-4">
      <form onSubmit={submit} className="bg-white shadow rounded-xl p-6 w-full max-w-sm space-y-3">
        <h2 className="text-xl font-bold">Login</h2>
        {error && <p className="text-red-600 text-sm">{error}</p>}
        <input className="border w-full rounded p-2" placeholder="Email" type="email" required
          onChange={(e) => setForm({ ...form, email: e.target.value })} />
        <input className="border w-full rounded p-2" placeholder="Password" type="password" required
          onChange={(e) => setForm({ ...form, password: e.target.value })} />
        <button className="bg-indigo-600 text-white w-full py-2 rounded">Login</button>
        <p className="text-sm">New here? <Link to="/register" className="text-indigo-600">Register</Link></p>
      </form>
    </div>
  );
}