import { createRoot } from "react-dom/client";
import { QueryClientProvider, useQuery } from "@tanstack/react-query";
import { BrowserRouter } from "react-router-dom";
import { cache, me } from "./shared/api";
import { Auth } from "./pages/auth";
import { Problem } from "./shared/ui";
import { Layout } from "./app/layout";
import "./style.css";
function App() {
  const user = useQuery({ queryKey: ["me"], queryFn: me });
  if (user.isPending) return <p role="status">Загрузка…</p>;
  if (user.error) return <Problem error={user.error} />;
  if (!user.data) return <Auth />;
  return (
    <Layout user={user.data}>
      <h1>Мои доски</h1>
      <p>Создайте первую доску, чтобы начать работу.</p>
    </Layout>
  );
}
createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={cache}>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </QueryClientProvider>,
);
