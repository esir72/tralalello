import { createRoot } from "react-dom/client";
import { useEffect, useState } from "react";
import "./style.css";

function Startup() {
  const [message, setMessage] = useState("Проверяем соединение с API…");
  useEffect(() => {
    async function check() {
      try {
        const response = await fetch("/api/v1/health", {
          signal: AbortSignal.timeout(5000),
        });
        const result: unknown = await response.json();
        if (
          !response.ok ||
          !result ||
          typeof result !== "object" ||
          !("status" in result) ||
          result.status !== "ok"
        )
          throw new Error();
        setMessage("API доступен");
      } catch {
        setMessage("API недоступен. Обновите страницу для повторной проверки.");
      }
    }
    void check();
  }, []);
  return (
    <main className="grid min-h-dvh place-content-center gap-3 bg-[#f8f9f7] px-6 text-[#1d2521]">
      <h1 className="text-4xl font-semibold tracking-tight text-[#205c46]">
        Слой
      </h1>
      <p role="status">{message}</p>
      <a className="underline underline-offset-4" href="/api/docs">
        Документация API
      </a>
    </main>
  );
}
createRoot(document.getElementById("root")!).render(<Startup />);
