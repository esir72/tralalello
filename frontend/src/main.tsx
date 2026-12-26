import { createRoot } from "react-dom/client";
import { QueryClientProvider, useQuery } from "@tanstack/react-query";
import { cache, me, logout } from "./shared/api";
import { Auth } from "./pages/auth";
import { Button, Problem } from "./shared/ui";
import "./style.css";
function App() {
  const user = useQuery({ queryKey: ["me"], queryFn: me });
  if (user.isPending) return <p role="status">Загрузка…</p>;
  if (user.error) return <Problem error={user.error} />;
  return user.data ? <Button onClick={logout}>Выйти</Button> : <Auth />;
}
createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={cache}>
    <App />
  </QueryClientProvider>,
);
