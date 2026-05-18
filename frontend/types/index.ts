export interface User {
  user_id: number;
  name: string;
  email: string;
  token?: string;
}

export interface Transaction {
  expense_id: number;
  amount: number;
  transaction_type: "income" | "expense";
  category: string;
  description: string | null;
  transaction_date: string;
  source: string;
}

export interface Budget {
  budget_id: number;
  category: string;
  amount: number;
  spent: number;
  pct: number;
  period?: string;
}

export interface SavingsGoal {
  goal_id: number;
  name: string;
  target_amount: number;
  saved_amount: number;
  deadline: string | null;
}

export interface Reminder {
  reminder_id: number;
  title: string;
  notes: string | null;
  reminder_date: string;
  is_completed: number;
}

export interface GroupSummary {
  group_id: number;
  name: string;
  member_count?: number;
  total_spent: number;
  you_owe: number;
  created_at?: string;
}

export interface GroupMember {
  user_id: number;
  name: string;
  email: string;
}

export interface GroupExpense {
  group_expense_id: number;
  group_id: number;
  paid_by: number;
  payer_name: string;
  amount: number;
  description: string | null;
  expense_date: string;
}

export interface GroupSettlement {
  debtor_id: number;
  creditor_id: number;
  amount: number;
  debtor_name: string;
  creditor_name: string;
}

export interface MemberBalance {
  user_id: number;
  name: string;
  net: number;
  paid_total: number;
  share_total: number;
  status: "settled" | "gets" | "owes";
}

export interface GroupDetail {
  group: {
    group_id: number;
    name: string;
    created_by: number;
    created_at?: string;
  };
  members: GroupMember[];
  expenses: GroupExpense[];
  settlements: GroupSettlement[];
  balances: MemberBalance[];
  total_spent: number;
}

export interface DashboardPayload {
  year: number;
  month: number;
  balance: number;
  month_income: number;
  month_expense: number;
  financial_score: number;
  top_category: string;
  top_merchants: { name: string; amount: number }[];
  monthly_bar: { labels: string[]; income: number[]; expense: number[] };
  yearly_line: { labels: string[]; amounts: number[] };
  pie_labels: string[];
  pie_values: number[];
  budget_rows: { category: string; limit: number; spent: number; pct: number }[];
  notifications: { type: string; text?: string; message?: string }[];
  recent_transactions: Transaction[];
  comparison_pct: number | null;
  projected_month_expense: number;
  budget_usage_pct: number;
  spending_heatmap?: { day: string; amount: number }[];
  avg_daily_spend?: number;
  peak_spending_day?: string | null;
  peak_spending_amount?: number;
  recurring_merchants?: { name: string; count: number }[];
  savings_rate_pct?: number;
  financial_score_breakdown?: Record<string, { label: string; points: number; max: number }>;
  score_suggestions?: string[];
  ai_insights?: { type: string; text: string; severity?: string }[];
}
