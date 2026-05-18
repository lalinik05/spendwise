"use client";

import { useEffect, useState } from "react";
import ProtectedRoute from "../../components/ProtectedRoute";
import LoadingSkeleton from "../../components/LoadingSkeleton";
import Modal from "../../components/Modal";
import { createBudget, deleteBudget, fetchBudgets } from "../../lib/api";
import type { Budget } from "../../types";
import { formatCurrency } from "../../lib/utils";

export default function BudgetsPage() {
  return (
    <ProtectedRoute>
      <BudgetsContent />
    </ProtectedRoute>
  );
}

function BudgetsContent() {
  const [budgets, setBudgets] = useState<Budget[]>([]);
  const [loading, setLoading] = useState(true);
  const [open, setOpen] = useState(false);
  const [category, setCategory] = useState("Food");
  const [amount, setAmount] = useState("");

  const load = () => {
    fetchBudgets().then(setBudgets).catch(console.error).finally(() => setLoading(false));
  };

  useEffect(() => { load(); }, []);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    await createBudget(category, parseFloat(amount));
    setOpen(false);
    setAmount("");
    load();
  };

  return (
    <div className="page-container">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold">Budgets</h1>
          <p className="text-zinc-500 mt-1">Monthly category limits</p>
        </div>
        <button type="button" className="btn-primary" onClick={() => setOpen(true)}>Add budget</button>
      </div>

      {loading ? <LoadingSkeleton rows={3} /> : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {budgets.map((b) => (
            <div key={b.budget_id} className="glass-card p-5">
              <div className="flex justify-between mb-3">
                <h3 className="font-semibold">{b.category}</h3>
                <button type="button" className="text-xs text-rose-500" onClick={() => deleteBudget(b.budget_id).then(load)}>Remove</button>
              </div>
              <p className="text-sm text-zinc-500">{formatCurrency(b.spent)} / {formatCurrency(b.amount)}</p>
              <div className="mt-3 h-2 rounded-full bg-zinc-200 dark:bg-zinc-800">
                <div className={`h-full rounded-full ${b.pct >= 90 ? "bg-rose-500" : "bg-indigo-500"}`} style={{ width: `${Math.min(b.pct, 100)}%` }} />
              </div>
              <p className="text-xs text-zinc-500 mt-2">{b.pct}% used</p>
            </div>
          ))}
        </div>
      )}

      <Modal open={open} onClose={() => setOpen(false)} title="Set budget">
        <form onSubmit={handleAdd} className="space-y-4">
          <input className="input-field" value={category} onChange={(e) => setCategory(e.target.value)} />
          <input className="input-field" type="number" value={amount} onChange={(e) => setAmount(e.target.value)} required />
          <button type="submit" className="btn-primary w-full">Save</button>
        </form>
      </Modal>
    </div>
  );
}
