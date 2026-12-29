import createClient from "openapi-fetch";
import type { paths, components } from "./schema";
import { QueryClient } from "@tanstack/react-query";
export type Model = components["schemas"];
export const cache = new QueryClient({
  defaultOptions: { queries: { retry: false } },
});
export const api = createClient<paths>({ headers: { "X-Kanban": "web" } });
api.use({
  async onResponse({ response }) {
    if (!response.ok) {
      if (response.status === 401) cache.setQueryData(["me"], null);
      const data = await response.json().catch(() => null);
      throw new Error(data?.message ?? "Запрос не выполнен");
    }
    return response;
  },
});
export async function me() {
  try {
    return (
      (await api.GET("/api/v1/auth/me", { signal: AbortSignal.timeout(15000) }))
        .data ?? null
    );
  } catch (error) {
    if (cache.getQueryData(["me"]) === null) return null;
    throw error;
  }
}
export async function logout() {
  await api.POST("/api/v1/auth/logout");
  cache.clear();
  location.assign("/");
}
