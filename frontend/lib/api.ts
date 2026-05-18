import { api } from "../services/api";
import type {
  Budget,
  DashboardPayload,
  GroupDetail,
  GroupSummary,
  Reminder,
  SavingsGoal,
  Transaction,
  User,
} from "../types";

export async function fetchDashboard(
  year?: number,
  month?: number
): Promise<DashboardPayload> {
  const params: Record<string, number> = {};
  if (year) params.year = year;
  if (month) params.month = month;
  const { data } = await api.get("/dashboard", { params });
  return data.dashboard;
}

export async function fetchAnalytics(
  year?: number,
  month?: number
): Promise<DashboardPayload> {
  const { data } = await api.get("/analytics/summary", { params: { year, month } });
  return data.dashboard;
}

export async function fetchTransactions(params?: {
  category?: string;
  date_from?: string;
  date_to?: string;
  year?: number;
  month?: number;
}): Promise<Transaction[]> {
  const { data } = await api.get("/transactions", { params });
  return data.transactions;
}

export async function createTransaction(body: {
  amount: number;
  transaction_type: "income" | "expense";
  category?: string;
  description?: string;
  transaction_date?: string;
}): Promise<Transaction> {
  const { data } = await api.post("/transactions", body);
  return data.transaction;
}

export async function deleteTransaction(id: number): Promise<void> {
  await api.delete(`/transactions/${id}`);
}

export async function fetchBudgets(
  year?: number,
  month?: number
): Promise<Budget[]> {
  const { data } = await api.get("/budgets", { params: { year, month } });
  return data.budgets;
}

export async function createBudget(
  category: string,
  amount: number
): Promise<void> {
  await api.post("/budgets", { category, amount });
}

export async function deleteBudget(id: number): Promise<void> {
  await api.delete(`/budgets/${id}`);
}

export async function fetchGroups(): Promise<GroupSummary[]> {
  const { data } = await api.get("/groups");
  return data.groups;
}

export async function createGroup(name: string): Promise<number> {
  const { data } = await api.post("/groups", { name });
  return data.group_id;
}

export async function fetchGroupDetail(groupId: number): Promise<GroupDetail> {
  const { data } = await api.get(`/groups/${groupId}`);
  return {
    group: data.group,
    members: data.members,
    expenses: data.expenses,
    settlements: data.settlements,
    balances: data.balances || [],
    total_spent: data.total_spent ?? 0,
  };
}

export async function updateGroup(groupId: number, name: string): Promise<void> {
  await api.patch(`/groups/${groupId}`, { name });
}

export async function deleteGroup(groupId: number): Promise<void> {
  await api.delete(`/groups/${groupId}`);
}

export async function addGroupMember(groupId: number, email: string): Promise<void> {
  await api.post(`/groups/${groupId}/members`, { email });
}

export async function removeGroupMember(groupId: number, userId: number): Promise<void> {
  await api.delete(`/groups/${groupId}/members/${userId}`);
}

export async function addGroupExpense(
  groupId: number,
  body: {
    amount: number;
    description?: string;
    expense_date?: string;
    paid_by?: number;
    splits?: { user_id: number; share_amount: number }[];
  }
): Promise<void> {
  await api.post(`/groups/${groupId}/expenses`, body);
}

export async function updateGroupExpense(
  groupId: number,
  expenseId: number,
  body: {
    amount: number;
    description?: string;
    expense_date?: string;
    paid_by?: number;
    splits?: { user_id: number; share_amount: number }[];
  }
): Promise<void> {
  await api.put(`/groups/${groupId}/expenses/${expenseId}`, body);
}

export async function deleteGroupExpense(groupId: number, expenseId: number): Promise<void> {
  await api.delete(`/groups/${groupId}/expenses/${expenseId}`);
}

export async function fetchSavingsGoals(): Promise<SavingsGoal[]> {
  const { data } = await api.get("/savings-goals");
  return data.goals;
}

export async function createSavingsGoal(body: {
  name: string;
  target_amount: number;
  deadline?: string;
}): Promise<void> {
  await api.post("/savings-goals", body);
}

export async function contributeToGoal(
  goalId: number,
  amount: number
): Promise<void> {
  await api.post(`/savings-goals/${goalId}/contribute`, { amount });
}

export async function fetchReminders(): Promise<Reminder[]> {
  const { data } = await api.get("/reminders");
  return data.reminders;
}

export async function createReminder(body: {
  title: string;
  reminder_date: string;
  notes?: string;
}): Promise<void> {
  await api.post("/reminders", body);
}

export async function completeReminder(id: number): Promise<void> {
  await api.post(`/reminders/${id}/complete`);
}

export async function fetchMe(): Promise<User> {
  const { data } = await api.get("/auth/me");
  return data.user;
}

export function downloadExport(
  path: "export/expenses.csv" | "export/report.pdf",
  params?: { year?: number; month?: number }
) {
  const token = typeof window !== "undefined" ? localStorage.getItem("token") : null;
  const base = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:5001/api/v1";
  const qs = new URLSearchParams();
  if (params?.year) qs.set("year", String(params.year));
  if (params?.month) qs.set("month", String(params.month));
  const url = `${base}/${path}${qs.toString() ? `?${qs}` : ""}`;
  const a = document.createElement("a");
  a.href = url;
  a.setAttribute("download", "");
  fetch(url, { headers: token ? { Authorization: `Bearer ${token}` } : {} })
    .then((r) => r.blob())
    .then((blob) => {
      const obj = URL.createObjectURL(blob);
      a.href = obj;
      a.click();
      URL.revokeObjectURL(obj);
    });
}
