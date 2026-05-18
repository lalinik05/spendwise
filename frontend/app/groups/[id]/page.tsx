"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import {
  ArrowLeft,
  Pencil,
  Trash2,
  UserPlus,
  Receipt,
  Scale,
  Users,
  TrendingUp,
} from "lucide-react";
import ProtectedRoute from "../../../components/ProtectedRoute";
import LoadingSkeleton from "../../../components/LoadingSkeleton";
import Modal from "../../../components/Modal";
import MemberAvatar from "../../../components/MemberAvatar";
import { useAuth } from "../../../hooks/useAuth";
import {
  addGroupExpense,
  addGroupMember,
  deleteGroup,
  deleteGroupExpense,
  fetchGroupDetail,
  removeGroupMember,
  updateGroup,
  updateGroupExpense,
} from "../../../lib/api";
import type { GroupDetail, GroupExpense } from "../../../types";
import { formatCurrency, formatDate } from "../../../lib/utils";

export default function GroupDetailPage() {
  return (
    <ProtectedRoute>
      <GroupDetailContent />
    </ProtectedRoute>
  );
}

function GroupDetailContent() {
  const params = useParams();
  const router = useRouter();
  const { user } = useAuth();
  const groupId = Number(params.id);

  const [data, setData] = useState<GroupDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [editOpen, setEditOpen] = useState(false);
  const [editName, setEditName] = useState("");
  const [memberOpen, setMemberOpen] = useState(false);
  const [memberEmail, setMemberEmail] = useState("");
  const [expenseOpen, setExpenseOpen] = useState(false);
  const [editingExpense, setEditingExpense] = useState<GroupExpense | null>(null);

  const load = useCallback(async () => {
    if (!groupId || Number.isNaN(groupId)) {
      setError("Invalid group");
      setLoading(false);
      return;
    }
    setLoading(true);
    setError("");
    try {
      const detail = await fetchGroupDetail(groupId);
      setData(detail);
      setEditName(detail.group.name);
    } catch {
      setError("Could not load group. It may not exist or you are not a member.");
    } finally {
      setLoading(false);
    }
  }, [groupId]);

  useEffect(() => {
    load();
  }, [load]);

  const isCreator = user?.user_id === data?.group.created_by;

  const analytics = useMemo(() => {
    if (!data) return null;
    const count = data.expenses.length;
    const avg = count ? data.total_spent / count : 0;
    const largest = data.expenses.reduce(
      (max, ex) => (ex.amount > max ? ex.amount : max),
      0
    );
    const yourBalance = data.balances.find((b) => b.user_id === user?.user_id);
    return { count, avg, largest, yourBalance };
  }, [data, user?.user_id]);

  const handleUpdateName = async (e: React.FormEvent) => {
    e.preventDefault();
    await updateGroup(groupId, editName);
    setEditOpen(false);
    load();
  };

  const handleDeleteGroup = async () => {
    if (!confirm("Delete this group and all its expenses?")) return;
    await deleteGroup(groupId);
    router.push("/groups");
  };

  const handleAddMember = async (e: React.FormEvent) => {
    e.preventDefault();
    await addGroupMember(groupId, memberEmail);
    setMemberEmail("");
    setMemberOpen(false);
    load();
  };

  if (loading) {
    return (
      <div className="page-container">
        <LoadingSkeleton rows={6} />
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="page-container text-center py-16">
        <p className="text-rose-500 mb-4">{error || "Group not found"}</p>
        <Link href="/groups" className="btn-primary inline-block">
          Back to groups
        </Link>
      </div>
    );
  }

  return (
    <div className="page-container space-y-8 pb-28">
      <div className="flex flex-col gap-4">
        <Link
          href="/groups"
          className="inline-flex items-center gap-2 text-sm text-zinc-500 hover:text-indigo-500 w-fit"
        >
          <ArrowLeft size={16} /> All groups
        </Link>
        <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4">
          <div>
            <h1 className="text-3xl font-bold">{data.group.name}</h1>
            <p className="text-zinc-500 mt-1">
              {data.members.length} members · {formatCurrency(data.total_spent)} total
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button type="button" className="px-3 py-2 rounded-xl border border-zinc-300 dark:border-zinc-600 text-sm flex items-center gap-2" onClick={() => setEditOpen(true)}>
              <Pencil size={16} /> Edit
            </button>
            <button type="button" className="btn-primary text-sm flex items-center gap-2" onClick={() => { setEditingExpense(null); setExpenseOpen(true); }}>
              <Receipt size={16} /> Add expense
            </button>
            {isCreator && (
              <button type="button" className="px-3 py-2 rounded-xl text-rose-500 border border-rose-500/30 text-sm flex items-center gap-2" onClick={handleDeleteGroup}>
                <Trash2 size={16} /> Delete
              </button>
            )}
          </div>
        </div>
      </div>

      {analytics && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <div className="glass-card p-4">
            <p className="text-xs text-zinc-500">Expenses</p>
            <p className="text-xl font-bold mt-1">{analytics.count}</p>
          </div>
          <div className="glass-card p-4">
            <p className="text-xs text-zinc-500">Avg expense</p>
            <p className="text-xl font-bold mt-1">{formatCurrency(analytics.avg)}</p>
          </div>
          <div className="glass-card p-4">
            <p className="text-xs text-zinc-500">Largest</p>
            <p className="text-xl font-bold mt-1">{formatCurrency(analytics.largest)}</p>
          </div>
          <div className="glass-card p-4">
            <p className="text-xs text-zinc-500 flex items-center gap-1">
              <TrendingUp size={12} /> Your balance
            </p>
            <p className={`text-xl font-bold mt-1 ${(analytics.yourBalance?.net ?? 0) >= 0 ? "text-emerald-500" : "text-rose-500"}`}>
              {analytics.yourBalance?.status === "settled"
                ? "Settled"
                : analytics.yourBalance && analytics.yourBalance.net > 0
                  ? `+${formatCurrency(analytics.yourBalance.net)}`
                  : formatCurrency(Math.abs(analytics.yourBalance?.net ?? 0))}
            </p>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="glass-card p-5 lg:col-span-1">
          <h2 className="font-semibold flex items-center gap-2 mb-4">
            <Scale className="text-indigo-500" size={18} /> Balances
          </h2>
          <ul className="space-y-3">
            {data.balances.map((b) => (
              <li key={b.user_id} className="flex items-center gap-3">
                <MemberAvatar name={b.name} userId={b.user_id} />
                <div className="flex-1 min-w-0">
                  <p className="font-medium truncate">{b.name}</p>
                  <p className={`text-sm ${b.net >= 0 ? "text-emerald-500" : "text-rose-500"}`}>
                    {b.status === "settled"
                      ? "Settled up"
                      : b.net > 0
                        ? `gets ${formatCurrency(b.net)}`
                        : `owes ${formatCurrency(Math.abs(b.net))}`}
                  </p>
                </div>
              </li>
            ))}
          </ul>
        </div>

        <div className="glass-card p-5 lg:col-span-2">
          <h2 className="font-semibold mb-4">Who owes whom</h2>
          {data.settlements.length === 0 ? (
            <p className="text-zinc-500 text-sm">Everyone is settled up.</p>
          ) : (
            <ul className="space-y-3">
              {data.settlements.map((s, i) => (
                <li
                  key={i}
                  className="flex items-center justify-between p-3 rounded-xl bg-indigo-500/10 border border-indigo-500/20"
                >
                  <span className="text-sm">
                    <strong>{s.debtor_name}</strong> owes <strong>{s.creditor_name}</strong>
                  </span>
                  <span className="font-semibold text-indigo-600 dark:text-indigo-400">
                    {formatCurrency(s.amount)}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      <div className="glass-card p-5">
        <div className="flex items-center justify-between mb-4">
          <h2 className="font-semibold flex items-center gap-2">
            <Users size={18} className="text-indigo-500" /> Members
          </h2>
          <button type="button" className="text-sm text-indigo-500 flex items-center gap-1" onClick={() => setMemberOpen(true)}>
            <UserPlus size={16} /> Add
          </button>
        </div>
        <div className="flex flex-wrap gap-3">
          {data.members.map((m) => (
            <div
              key={m.user_id}
              className="flex items-center gap-2 pl-1 pr-3 py-1 rounded-full bg-zinc-100 dark:bg-zinc-800/80 border border-zinc-200 dark:border-zinc-700"
            >
              <MemberAvatar name={m.name} userId={m.user_id} size="sm" />
              <span className="text-sm font-medium">{m.name}</span>
              {m.user_id !== user?.user_id && data.members.length > 1 && (
                <button
                  type="button"
                  className="text-zinc-400 hover:text-rose-500 ml-1"
                  onClick={() => {
                    if (confirm(`Remove ${m.name}?`)) {
                      removeGroupMember(groupId, m.user_id).then(load);
                    }
                  }}
                  aria-label="Remove member"
                >
                  ×
                </button>
              )}
            </div>
          ))}
        </div>
      </div>

      <div className="glass-card p-5">
        <h2 className="font-semibold mb-4">Expense history</h2>
        {data.expenses.length === 0 ? (
          <p className="text-zinc-500 text-sm">No expenses yet. Add one to start splitting.</p>
        ) : (
          <ul className="space-y-3">
            {data.expenses.map((ex) => (
              <li
                key={ex.group_expense_id}
                className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 p-4 rounded-xl border border-zinc-200/80 dark:border-zinc-800 hover:bg-zinc-50 dark:hover:bg-zinc-900/40 transition"
              >
                <div>
                  <p className="font-medium">{ex.description || "Expense"}</p>
                  <p className="text-xs text-zinc-500 mt-1">
                    {formatDate(ex.expense_date)} · Paid by {ex.payer_name}
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  <span className="font-bold text-lg">{formatCurrency(ex.amount)}</span>
                  <button
                    type="button"
                    className="p-2 text-zinc-400 hover:text-indigo-500"
                    onClick={() => { setEditingExpense(ex); setExpenseOpen(true); }}
                  >
                    <Pencil size={16} />
                  </button>
                  <button
                    type="button"
                    className="p-2 text-zinc-400 hover:text-rose-500"
                    onClick={() => {
                      if (confirm("Delete this expense?")) {
                        deleteGroupExpense(groupId, ex.group_expense_id).then(load);
                      }
                    }}
                  >
                    <Trash2 size={16} />
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>

      <Modal open={editOpen} onClose={() => setEditOpen(false)} title="Edit group">
        <form onSubmit={handleUpdateName} className="space-y-4">
          <input className="input-field" value={editName} onChange={(e) => setEditName(e.target.value)} required />
          <button type="submit" className="btn-primary w-full">Save</button>
        </form>
      </Modal>

      <Modal open={memberOpen} onClose={() => setMemberOpen(false)} title="Add member">
        <form onSubmit={handleAddMember} className="space-y-4">
          <input
            type="email"
            className="input-field"
            placeholder="member@email.com"
            value={memberEmail}
            onChange={(e) => setMemberEmail(e.target.value)}
            required
          />
          <button type="submit" className="btn-primary w-full">Add member</button>
        </form>
      </Modal>

      <ExpenseModal
        open={expenseOpen}
        onClose={() => { setExpenseOpen(false); setEditingExpense(null); }}
        groupId={groupId}
        members={data.members}
        currentUserId={user?.user_id}
        expense={editingExpense}
        onSuccess={load}
      />

      <div className="fixed bottom-0 left-0 right-0 p-4 pb-safe border-t border-zinc-200/80 dark:border-zinc-800 bg-white/90 dark:bg-zinc-950/90 backdrop-blur-lg md:hidden z-40">
        <button
          type="button"
          className="btn-primary w-full flex items-center justify-center gap-2"
          onClick={() => { setEditingExpense(null); setExpenseOpen(true); }}
        >
          <Receipt size={18} /> Add expense
        </button>
      </div>
    </div>
  );
}

function ExpenseModal({
  open,
  onClose,
  groupId,
  members,
  currentUserId,
  expense,
  onSuccess,
}: {
  open: boolean;
  onClose: () => void;
  groupId: number;
  members: GroupDetail["members"];
  currentUserId?: number;
  expense: GroupExpense | null;
  onSuccess: () => void;
}) {
  const [amount, setAmount] = useState("");
  const [description, setDescription] = useState("");
  const [expenseDate, setExpenseDate] = useState(new Date().toISOString().slice(0, 10));
  const [paidBy, setPaidBy] = useState<number>(currentUserId || members[0]?.user_id || 0);
  const [splitType, setSplitType] = useState<"equal" | "custom">("equal");
  const [customSplits, setCustomSplits] = useState<Record<number, string>>({});
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (expense) {
      setAmount(String(expense.amount));
      setDescription(expense.description || "");
      setExpenseDate(expense.expense_date.slice(0, 10));
      setPaidBy(expense.paid_by);
      setSplitType("equal");
    } else {
      setAmount("");
      setDescription("");
      setExpenseDate(new Date().toISOString().slice(0, 10));
      setPaidBy(currentUserId || members[0]?.user_id || 0);
      setSplitType("equal");
      setCustomSplits({});
    }
  }, [expense, open, currentUserId, members]);

  const equalShare = useMemo(() => {
    const a = parseFloat(amount);
    if (!a || !members.length) return 0;
    return a / members.length;
  }, [amount, members.length]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const amt = parseFloat(amount);
    if (!amt || amt <= 0) return;
    setSaving(true);
    try {
      const body: Parameters<typeof addGroupExpense>[1] = {
        amount: amt,
        description,
        expense_date: expenseDate,
        paid_by: paidBy,
      };
      if (splitType === "custom") {
        body.splits = members.map((m) => ({
          user_id: m.user_id,
          share_amount: parseFloat(customSplits[m.user_id] || "0"),
        }));
      }
      if (expense) {
        await updateGroupExpense(groupId, expense.group_expense_id, body);
      } else {
        await addGroupExpense(groupId, body);
      }
      onSuccess();
      onClose();
    } catch (err) {
      console.error(err);
      alert("Failed to save expense. Check split amounts match total.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose} title={expense ? "Edit expense" : "Add expense"}>
      <form onSubmit={handleSubmit} className="space-y-4 max-h-[70vh] overflow-y-auto pr-1">
        <input
          className="input-field"
          type="number"
          step="0.01"
          placeholder="Amount"
          value={amount}
          onChange={(e) => setAmount(e.target.value)}
          required
        />
        <input
          className="input-field"
          placeholder="Description"
          value={description}
          onChange={(e) => setDescription(e.target.value)}
        />
        <input
          className="input-field"
          type="date"
          value={expenseDate}
          onChange={(e) => setExpenseDate(e.target.value)}
        />
        <div>
          <label className="text-sm text-zinc-500 mb-1 block">Paid by</label>
          <select className="input-field" value={paidBy} onChange={(e) => setPaidBy(Number(e.target.value))}>
            {members.map((m) => (
              <option key={m.user_id} value={m.user_id}>{m.name}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="text-sm text-zinc-500 mb-2 block">Split</label>
          <div className="flex gap-2 mb-3">
            <button
              type="button"
              className={`flex-1 py-2 rounded-xl text-sm border ${splitType === "equal" ? "bg-indigo-500 text-white border-indigo-500" : "border-zinc-300 dark:border-zinc-600"}`}
              onClick={() => setSplitType("equal")}
            >
              Equal
            </button>
            <button
              type="button"
              className={`flex-1 py-2 rounded-xl text-sm border ${splitType === "custom" ? "bg-indigo-500 text-white border-indigo-500" : "border-zinc-300 dark:border-zinc-600"}`}
              onClick={() => setSplitType("custom")}
            >
              Custom
            </button>
          </div>
          {splitType === "equal" ? (
            <p className="text-xs text-zinc-500">
              {members.length} members · {formatCurrency(equalShare)} each
            </p>
          ) : (
            <ul className="space-y-2">
              {members.map((m) => (
                <li key={m.user_id} className="flex items-center gap-2">
                  <MemberAvatar name={m.name} userId={m.user_id} size="sm" />
                  <input
                    className="input-field flex-1 py-2"
                    type="number"
                    step="0.01"
                    placeholder="Share"
                    value={customSplits[m.user_id] ?? ""}
                    onChange={(e) =>
                      setCustomSplits((prev) => ({ ...prev, [m.user_id]: e.target.value }))
                    }
                  />
                </li>
              ))}
            </ul>
          )}
        </div>
        <button type="submit" disabled={saving} className="btn-primary w-full">
          {saving ? "Saving…" : expense ? "Update" : "Add expense"}
        </button>
      </form>
    </Modal>
  );
}
