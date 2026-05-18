"use client";

import ProtectedRoute from "../../components/ProtectedRoute";
import { useAuth } from "../../hooks/useAuth";
import { downloadExport } from "../../lib/api";

export default function ProfilePage() {
  return (
    <ProtectedRoute>
      <ProfileContent />
    </ProtectedRoute>
  );
}

function ProfileContent() {
  const { user, logout } = useAuth();

  return (
    <div className="page-container max-w-lg">
      <h1 className="text-3xl font-bold">Profile</h1>
      <p className="text-zinc-500 mt-1 mb-8">Account and exports</p>

      <div className="glass-card p-6 space-y-4">
        <div>
          <p className="text-sm text-zinc-500">Name</p>
          <p className="font-semibold text-lg">{user?.name}</p>
        </div>
        <div>
          <p className="text-sm text-zinc-500">Email</p>
          <p className="font-semibold">{user?.email}</p>
        </div>
        <div>
          <p className="text-sm text-zinc-500">User ID</p>
          <p className="font-mono text-sm">{user?.user_id}</p>
        </div>
      </div>

      <div className="mt-6 flex flex-wrap gap-3">
        <button type="button" className="btn-primary" onClick={() => downloadExport("export/report.pdf")}>
          Download PDF report
        </button>
        <button
          type="button"
          className="px-4 py-2 rounded-xl border border-zinc-300 dark:border-zinc-600"
          onClick={() => downloadExport("export/expenses.csv")}
        >
          Export CSV
        </button>
        <button type="button" className="px-4 py-2 rounded-xl text-rose-500 border border-rose-500/30" onClick={logout}>
          Logout
        </button>
      </div>
    </div>
  );
}
