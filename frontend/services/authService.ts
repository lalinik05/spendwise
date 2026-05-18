import { api } from "./api";
import type { User } from "../types";

export async function login(email: string, password: string) {
  const { data } = await api.post("/auth/login", { email, password });
  return data as { ok: boolean; token: string; user: User };
}

export async function register(
  name: string,
  email: string,
  password: string
) {
  const { data } = await api.post("/auth/register", { name, email, password });
  return data as { ok: boolean; token: string; user: User };
}
