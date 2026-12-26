import { createRoot } from "react-dom/client";
import { QueryClientProvider, useQuery } from "@tanstack/react-query";
import { BrowserRouter } from "react-router-dom";
import { cache, me } from "./shared/api";
import { Auth } from "./pages/auth";
import { Problem } from "./shared/ui";
import { Boards } from "./pages/boards";
import "./style.css";
function App() {
  const user = useQuery({ queryKey: ["me"], queryFn: me });
  if (user.isPending) return <p role="status">Загрузка…</p>;
  if (user.error) return <Problem error={user.error} />;
  if (!user.data) return <Auth />;
  return <Boards user={user.data} />;
}
createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={cache}>
    <BrowserRouter useTransitions={false}>
      <App />
    </BrowserRouter>
  </QueryClientProvider>,
);
