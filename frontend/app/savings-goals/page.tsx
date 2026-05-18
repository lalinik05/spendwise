"use client";

import { useEffect, useState } from "react";
import ProtectedRoute from "../../components/ProtectedRoute";
import LoadingSkeleton from "../../components/LoadingSkeleton";
import Modal from "../../components/Modal";
import { contributeToGoal, createSavingsGoal, fetchSavingsGoals } from "../../lib/api";
import type { SavingsGoal } from "../../types";
import { formatCurrency } from "../../lib/utils";

export default function SavingsGoalsPage() {
  return (
    <ProtectedRoute>
      <SavingsContent />
    </ProtectedRoute>
  );
}

function SavingsContent() {
  const [goals, setGoals] = useState<SavingsGoal[]>([]);
  const [loading, setLoading] = useState(true);
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [target, setTarget] = useState("");

  const load = () => {
    fetchSavingsGoals().then(setGoals).catch(console.error).finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    await createSavingsGoal({ name, target_amount: parseFloat(target) });
    setOpen(false);
    setName("");
    setTarget("");
    load();
  };

  const handleContribute = async (id: number) => {
    const amt = prompt("Contribution amount");
    if (!amt) return;
    await contributeToGoal(id, parseFloat(amt));
    load();
  };

  return (
    <div className="page-container">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold">Savings goals</h1>
          <p className="text-zinc-500 mt-1">Track targets and contributions</p>
        </div>
        <button type="button" className="btn-primary" onClick={() => setOpen(true)}>New goal</button>
      </div>

      {loading ? (
        <LoadingSkeleton rows={3} />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {goals.map((g) => {
            const pct = g.target_amount > 0 ? Math.min(100, (g.saved_amount / g.target_amount) * 100) : 0;
            const done = pct >= 100;
            return (
              <div key={g.goal_id} className="glass-card p-5">
                <h3 className="font-semibold text-lg">{g.name}</h3>
                <p className="text-sm text-zinc-500 mt-1">
                  {formatCurrency(g.saved_amount)} of {formatCurrency(g.target_amount)}
                </p>
                <div className="mt-3 h-2 rounded-full bg-zinc-200 dark:bg-zinc-800">
                  <div
                    className={`h-full rounded-full ${done ? "bg-emerald-500" : "bg-indigo-500"}`}
                    style={{ width: `${pct}%` }}
                  />
                </div>
                <p className="text-xs mt-2 text-zinc-500">{pct.toFixed(0)}% complete</p>
                {!done && (
                  <button type="button" className="mt-3 text-sm text-indigo-500" onClick={() => handleContribute(g.goal_id)}>
                    Add contribution
                  </button>
                )}
              </div>
            );
          })}
        </div>
      )}

      <Modal open={open} onClose={() => setOpen(false)} title="New savings goal">
        <form onSubmit={handleCreate} className="space-y-4">
          <input className="input-field" placeholder="Goal name" value={name} onChange={(e) => setName(e.target.value)} required />
          <input className="input-field" type="number" placeholder="Target amount" value={target} onChange={(e) => setTarget(e.target.value)} required />
          <button type="submit" className="btn-primary w-full">Create</button>
        </form>
      </Modal>
    </div>
  );
}
