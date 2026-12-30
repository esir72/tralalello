import { Invitation } from "./pages/invitation";
import { createRoot } from "react-dom/client";
import { QueryClientProvider, useQuery } from "@tanstack/react-query";
import { BrowserRouter, useLocation } from "react-router-dom";
import { cache, me } from "./shared/api";
import { Auth, ChatGPTConsent } from "./pages/auth";
import { useOffline } from "./app/live";
import { Startup } from "./shared/ui";
import { Boards } from "./pages/boards";
import "./style.css";
function App() {
  const { pathname, hash } = useLocation();
  const invite = pathname === "/invite";
  const offline = useOffline();
  const user = useQuery({
    queryKey: ["me"],
    queryFn: me,
    refetchOnReconnect: true,
  });
  if (user.data === undefined)
    return (
      <Startup
        failed={user.isError}
        offline={offline}
        retry={() => void user.refetch()}
      />
    );
  const oauth = pathname === "/oauth/authorize";
  if (!user.data) return <Auth invite={invite} oauth={oauth} />;
  if (oauth) return <ChatGPTConsent user={user.data} />;
  if (invite)
    return <Invitation key={hash} code={hash.slice(1)} user={user.data} />;
  return <Boards user={user.data} />;
}
createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={cache}>
    <BrowserRouter useTransitions={false}>
      <App />
    </BrowserRouter>
  </QueryClientProvider>,
);
