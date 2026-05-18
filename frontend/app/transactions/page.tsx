"use client";

import { useEffect, useMemo, useState } from "react";
import { Plus, Search, Trash2 } from "lucide-react";
import ProtectedRoute from "../../components/ProtectedRoute";
import LoadingSkeleton from "../../components/LoadingSkeleton";
import Modal from "../../components/Modal";
import {
  createTransaction,
  deleteTransaction,
  fetchTransactions,
} from "../../lib/api";
import type { Transaction } from "../../types";
import { formatCurrency, formatDate } from "../../lib/utils";
import CategoryBadge from "../../components/CategoryBadge";
import PeriodFilter from "../../components/PeriodFilter";

const CATEGORIES = ["Food", "Transport", "Shopping", "Bills", "Entertainment", "Health", "Other"];

export default function TransactionsPage() {
  return (
    <ProtectedRoute>
      <TransactionsContent />
    </ProtectedRoute>
  );
}

function TransactionsContent() {
  const [items, setItems] = useState<Transaction[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [typeFilter, setTypeFilter] = useState<"" | "income" | "expense">("");
  const [year, setYear] = useState(new Date().getFullYear());
  const [month, setMonth] = useState(new Date().getMonth() + 1);
  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState({
    amount: "",
    transaction_type: "expense" as "income" | "expense",
    category: "Other",
    description: "",
    transaction_date: new Date().toISOString().slice(0, 10),
  });

  const load = () => {
    setLoading(true);
    fetchTransactions({ category: category || undefined, year, month })
      .then(setItems)
      .catch(console.error)
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [category, year, month]);

  const filtered = useMemo(() => {
    const q = search.toLowerCase();
    return items.filter((t) => {
      if (typeFilter && t.transaction_type !== typeFilter) return false;
      if (!q) return true;
      return (
        (t.description || "").toLowerCase().includes(q) ||
        t.category.toLowerCase().includes(q)
      );
    });
  }, [items, search, typeFilter]);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    await createTransaction({
      amount: parseFloat(form.amount),
      transaction_type: form.transaction_type,
      category: form.category,
      description: form.description,
      transaction_date: form.transaction_date,
    });
    setModalOpen(false);
    setForm({ ...form, amount: "", description: "" });
    load();
  };

  const handleDelete = async (id: number) => {
    if (!confirm("Delete this transaction?")) return;
    await deleteTransaction(id);
    load();
  };

  return (
    <div className="page-container">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold">Transactions</h1>
          <p className="text-zinc-500 mt-1">History, filters, and manual entries</p>
        </div>
        <button type="button" className="btn-primary flex items-center gap-2" onClick={() => setModalOpen(true)}>
          <Plus size={18} /> Add transaction
        </button>
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <PeriodFilter year={year} month={month} onChange={(y, m) => { setYear(y); setMonth(m); }} />
        <select className="input-field w-auto text-sm" value={typeFilter} onChange={(e) => setTypeFilter(e.target.value as "" | "income" | "expense")}>
          <option value="">All types</option>
          <option value="expense">Expense</option>
          <option value="income">Income</option>
        </select>
      </div>

      <div className="flex flex-col md:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-3 w-4 h-4 text-zinc-400" />
          <input
            className="input-field pl-10"
            placeholder="Search…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <select className="input-field md:w-48" value={category} onChange={(e) => setCategory(e.target.value)}>
          <option value="">All categories</option>
          {CATEGORIES.map((c) => (
            <option key={c} value={c}>{c}</option>
          ))}
        </select>
      </div>

      {loading ? (
        <LoadingSkeleton rows={5} />
      ) : (
        <div className="space-y-3">
          {filtered.map((t) => (
            <div key={t.expense_id} className="glass-card p-4 flex items-center justify-between gap-4">
              <div>
                <p className="font-medium">{t.description || t.category}</p>
                <p className="text-xs text-zinc-500 mt-1 flex flex-wrap items-center gap-2">
                  {formatDate(t.transaction_date)}
                  <CategoryBadge category={t.category || "Other"} />
                  {t.source === "auto" && (
                    <span className="text-violet-500">SMS</span>
                  )}
                </p>
              </div>
              <div className="flex items-center gap-3">
                <span className={t.transaction_type === "income" ? "text-emerald-500 font-bold" : "text-rose-500 font-bold"}>
                  {t.transaction_type === "income" ? "+" : "-"}
                  {formatCurrency(t.amount)}
                </span>
                <button type="button" onClick={() => handleDelete(t.expense_id)} className="p-2 text-zinc-400 hover:text-rose-500">
                  <Trash2 size={16} />
                </button>
              </div>
            </div>
          ))}
          {!filtered.length && <p className="text-zinc-500 text-center py-8">No transactions found.</p>}
        </div>
      )}

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title="Add transaction">
        <form onSubmit={handleAdd} className="space-y-4">
          <select className="input-field" value={form.transaction_type} onChange={(e) => setForm({ ...form, transaction_type: e.target.value as "income" | "expense" })}>
            <option value="expense">Expense</option>
            <option value="income">Income</option>
          </select>
          <input className="input-field" type="number" step="0.01" placeholder="Amount" required value={form.amount} onChange={(e) => setForm({ ...form, amount: e.target.value })} />
          <select className="input-field" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
            {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
          <input className="input-field" placeholder="Description" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          <input className="input-field" type="date" value={form.transaction_date} onChange={(e) => setForm({ ...form, transaction_date: e.target.value })} />
          <button type="submit" className="btn-primary w-full">Save</button>
        </form>
      </Modal>
    </div>
  );
}
