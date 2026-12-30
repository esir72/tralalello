import { useEffect, useState, useSyncExternalStore } from "react";
import { cache } from "../shared/api";
function subscribe(listener: () => void) {
  window.addEventListener("online", listener);
  window.addEventListener("offline", listener);
  return () => {
    window.removeEventListener("online", listener);
    window.removeEventListener("offline", listener);
  };
}
export function useOffline() {
  return useSyncExternalStore(subscribe, () => !navigator.onLine);
}

export function useLive() {
  const offline = useOffline();
  const [reconnecting, setReconnecting] = useState(false);
  useEffect(() => {
    if (offline) return;
    let socket: WebSocket,
      retry: number,
      timer: number,
      disposed = false;
    function connect() {
      socket = new WebSocket(
        (location.protocol === "https:" ? "wss://" : "ws://") +
          location.host +
          "/api/v1/events",
      );
      socket.onmessage = (e) => {
        if (disposed) return;
        setReconnecting(false);
        if (!("version" in JSON.parse(e.data))) return;
        clearTimeout(timer);
        timer = window.setTimeout(() => void cache.invalidateQueries(), 100);
      };
      socket.onclose = () => {
        if (!disposed) {
          setReconnecting(true);
          void cache.invalidateQueries({ queryKey: ["me"] });
          retry = window.setTimeout(connect, 1800);
        }
      };
    }
    connect();
    return () => {
      disposed = true;
      clearTimeout(timer);
      clearTimeout(retry);
      socket.close();
    };
  }, [offline]);
  return { offline, reconnecting };
}
