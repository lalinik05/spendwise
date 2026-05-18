"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { register } from "../../services/authService";
import { useAuth } from "../../hooks/useAuth";

export default function RegisterPage() {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const { setAuth } = useAuth();
  const router = useRouter();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const res = await register(name, email, password);
      setAuth(res.user, res.token);
      router.push("/dashboard");
    } catch {
      setError("Registration failed. Email may already exist.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-fintech p-6">
      <div className="w-full max-w-md glass-card border-white/10 p-8">
        <h1 className="text-3xl font-bold text-white text-center mb-6">Create account</h1>
        {error && <p className="text-rose-300 text-sm mb-4 p-3 bg-rose-500/20 rounded-xl">{error}</p>}
        <form onSubmit={handleSubmit} className="space-y-4">
          <input className="input-field bg-zinc-900/80 border-zinc-700 text-white" placeholder="Name" value={name} onChange={(e) => setName(e.target.value)} required />
          <input type="email" className="input-field bg-zinc-900/80 border-zinc-700 text-white" placeholder="Email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          <input type="password" className="input-field bg-zinc-900/80 border-zinc-700 text-white" placeholder="Password (min 6)" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={6} />
          <button type="submit" disabled={loading} className="btn-primary w-full">{loading ? "Creating…" : "Register"}</button>
        </form>
        <p className="text-sm text-zinc-500 text-center mt-6">
          Have an account? <Link href="/login" className="text-indigo-400">Login</Link>
        </p>
      </div>
    </div>
  );
}
