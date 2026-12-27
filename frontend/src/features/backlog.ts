import { api } from "../shared/api";

export async function ensureBacklog(bid: string) {
  return (
    await api.PUT("/api/v1/boards/{bid}/backlog", {
      params: { path: { bid } },
    })
  ).data!;
}
