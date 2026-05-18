"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Users, Plus, ChevronRight } from "lucide-react";
import ProtectedRoute from "../../components/ProtectedRoute";
import LoadingSkeleton from "../../components/LoadingSkeleton";
import Modal from "../../components/Modal";
import { createGroup, fetchGroups } from "../../lib/api";
import type { GroupSummary } from "../../types";
import { formatCurrency } from "../../lib/utils";

export default function GroupsPage() {
  return (
    <ProtectedRoute>
      <GroupsContent />
    </ProtectedRoute>
  );
}

function GroupsContent() {
  const [groups, setGroups] = useState<GroupSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [name, setName] = useState("");
  const [open, setOpen] = useState(false);

  const load = () => {
    fetchGroups().then(setGroups).catch(console.error).finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    await createGroup(name);
    setName("");
    setOpen(false);
    load();
  };

  return (
    <div className="page-container">
      <div className="flex justify-between items-start gap-4">
        <div>
          <h1 className="text-3xl font-bold">Groups</h1>
          <p className="text-zinc-500 mt-1">Splitwise-style shared expenses</p>
        </div>
        <button type="button" className="btn-primary flex items-center gap-2" onClick={() => setOpen(true)}>
          <Plus size={18} /> New group
        </button>
      </div>

      {loading ? (
        <LoadingSkeleton rows={3} />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {groups.map((g) => (
            <Link
              key={g.group_id}
              href={`/groups/${g.group_id}`}
              className="glass-card p-5 hover:shadow-lg hover:border-indigo-500/30 transition block group"
            >
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-2">
                  <Users className="text-indigo-500" size={20} />
                  <h2 className="font-semibold text-lg">{g.name}</h2>
                </div>
                <ChevronRight className="text-zinc-400 group-hover:text-indigo-500 transition" size={20} />
              </div>
              <p className="text-sm text-zinc-500">{g.member_count} members</p>
              <p className="text-sm text-zinc-500 mt-1">Total spent: {formatCurrency(g.total_spent)}</p>
              <p className={`mt-3 font-semibold ${g.you_owe > 0 ? "text-rose-500" : "text-emerald-500"}`}>
                {g.you_owe > 0 ? `You owe ${formatCurrency(g.you_owe)}` : "You’re settled"}
              </p>
            </Link>
          ))}
          {!groups.length && <p className="text-zinc-500 col-span-full text-center py-8">No groups yet.</p>}
        </div>
      )}

      <Modal open={open} onClose={() => setOpen(false)} title="Create group">
        <form onSubmit={handleCreate} className="space-y-4">
          <input className="input-field" placeholder="Group name" value={name} onChange={(e) => setName(e.target.value)} required />
          <button type="submit" className="btn-primary w-full">Create</button>
        </form>
      </Modal>
    </div>
  );
}
