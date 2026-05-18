"use client";

import { useEffect, useState } from "react";
import { Bell, Check } from "lucide-react";
import ProtectedRoute from "../../components/ProtectedRoute";
import LoadingSkeleton from "../../components/LoadingSkeleton";
import Modal from "../../components/Modal";
import { completeReminder, createReminder, fetchReminders } from "../../lib/api";
import type { Reminder } from "../../types";
import { formatDate } from "../../lib/utils";

export default function RemindersPage() {
  return (
    <ProtectedRoute>
      <RemindersContent />
    </ProtectedRoute>
  );
}

function RemindersContent() {
  const [items, setItems] = useState<Reminder[]>([]);
  const [loading, setLoading] = useState(true);
  const [open, setOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [when, setWhen] = useState("");
  const [notes, setNotes] = useState("");

  const load = () => {
    fetchReminders().then(setItems).catch(console.error).finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    await createReminder({ title, reminder_date: when, notes });
    setOpen(false);
    setTitle("");
    setWhen("");
    setNotes("");
    load();
  };

  const pending = items.filter((r) => !r.is_completed);
  const done = items.filter((r) => r.is_completed);

  return (
    <div className="page-container">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold">Reminders</h1>
          <p className="text-zinc-500 mt-1">Bills, payments, and due dates</p>
        </div>
        <button type="button" className="btn-primary" onClick={() => setOpen(true)}>Add reminder</button>
      </div>

      {loading ? (
        <LoadingSkeleton rows={4} />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <section>
            <h2 className="font-semibold mb-3 flex items-center gap-2">
              <Bell size={18} className="text-indigo-500" /> Due
            </h2>
            <div className="space-y-3">
              {pending.map((r) => (
                <div key={r.reminder_id} className="glass-card p-4 flex justify-between gap-3">
                  <div>
                    <p className="font-medium">{r.title}</p>
                    <p className="text-xs text-zinc-500 mt-1">{formatDate(r.reminder_date)}</p>
                    {r.notes && <p className="text-sm text-zinc-400 mt-2">{r.notes}</p>}
                  </div>
                  <button
                    type="button"
                    className="p-2 rounded-lg bg-emerald-500/10 text-emerald-500"
                    onClick={() => completeReminder(r.reminder_id).then(load)}
                    aria-label="Complete"
                  >
                    <Check size={18} />
                  </button>
                </div>
              ))}
              {!pending.length && <p className="text-zinc-500 text-sm">No pending reminders.</p>}
            </div>
          </section>
          <section>
            <h2 className="font-semibold mb-3 text-zinc-500">Completed</h2>
            <div className="space-y-2">
              {done.map((r) => (
                <div key={r.reminder_id} className="p-3 rounded-xl bg-zinc-100 dark:bg-zinc-900/50 opacity-60">
                  <p className="line-through">{r.title}</p>
                </div>
              ))}
            </div>
          </section>
        </div>
      )}

      <Modal open={open} onClose={() => setOpen(false)} title="New reminder">
        <form onSubmit={handleAdd} className="space-y-4">
          <input className="input-field" placeholder="Title" value={title} onChange={(e) => setTitle(e.target.value)} required />
          <input className="input-field" type="datetime-local" value={when} onChange={(e) => setWhen(e.target.value)} required />
          <textarea className="input-field" placeholder="Notes" value={notes} onChange={(e) => setNotes(e.target.value)} rows={3} />
          <button type="submit" className="btn-primary w-full">Save</button>
        </form>
      </Modal>
    </div>
  );
}
