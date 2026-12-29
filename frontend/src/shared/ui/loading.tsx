import { useEffect, useState } from "react";
import { RefreshCw, WifiOff } from "lucide-react";
import "./loading.css";

function useDelayed(ms = 240) {
  const [ready, setReady] = useState(false);
  useEffect(() => {
    const timer = window.setTimeout(() => setReady(true), ms);
    return () => window.clearTimeout(timer);
  }, [ms]);
  return ready;
}

function Dots() {
  return (
    <span aria-hidden className="water-dots">
      <i />
      <i />
      <i />
    </span>
  );
}

export function Startup({
  failed,
  offline,
  retry,
}: {
  failed: boolean;
  offline: boolean;
  retry: () => void;
}) {
  const waiting = useDelayed();
  const blocked = failed || offline;
  return (
    <main className="startup">
      {(blocked || waiting) && (
        <>
          <div className="startup-center">
            <div className="startup-shark" aria-hidden>
              <i />
              <i />
              <i />
              <img width="160" height="160" src="/shark-640.png" alt="" />
            </div>
            <h1>Тралалелло</h1>
            {blocked ? (
              <div role="alert">
                <p>
                  {offline
                    ? "Нет подключения к интернету"
                    : "Не удалось подключиться к серверу"}
                </p>
                {offline ? (
                  <small>Продолжим, когда появится сеть.</small>
                ) : (
                  <button className="btn primary" type="button" onClick={retry}>
                    <RefreshCw />
                    Попробовать снова
                  </button>
                )}
              </div>
            ) : (
              <p role="status">
                Подключаемся к серверу <Dots />
              </p>
            )}
          </div>
          <svg
            className="startup-waves"
            aria-hidden
            viewBox="0 0 1200 220"
            preserveAspectRatio="none"
          >
            <path
              fill="#bdeaff"
              d="M0 66 Q180 128 410 62 T850 60 T1220 46 V220 H0Z"
            />
            <path
              fill="#78d3fc"
              d="M0 98 Q160 21 425 105 T870 98 T1220 103 V220 H0Z"
            />
            <path
              fill="#229fe9"
              d="M0 125 Q220 193 420 125 T860 135 T1220 103 V220 H0Z"
            />
            <path
              fill="#0769c3"
              d="M0 171 Q200 117 420 179 T865 174 T1220 175 V220 H0Z"
            />
          </svg>
        </>
      )}
    </main>
  );
}

export function ConnectionNotice({ offline }: { offline: boolean }) {
  const delayed = useDelayed(1200);
  if (!offline && !delayed) return null;
  return (
    <div role="status" className="connection-notice">
      {offline ? (
        <>
          <WifiOff />
          Нет сети. Обновления приостановлены
        </>
      ) : (
        <>
          Восстанавливаем соединение <Dots />
        </>
      )}
    </div>
  );
}

export function Loading({
  label,
  fallback = null,
  kind = "inline",
}: {
  label: string;
  fallback?: string | null;
  kind?: "inline" | "board" | "list" | "detail";
}) {
  const show = useDelayed();
  if (!show) return fallback;
  return (
    <span role="status" className={"loading loading-" + kind}>
      <span className="loading-label">
        {label} <Dots />
      </span>
      {kind !== "inline" && (
        <span className="skeleton" aria-hidden>
          {[0, 1, 2].map((n) => (
            <span key={n}>
              <i />
              <i />
              <i />
            </span>
          ))}
        </span>
      )}
    </span>
  );
}
