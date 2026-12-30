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
    if (import.meta.env.MODE === "vercel")
      return watchRevisions(setReconnecting);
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

function watchRevisions(setReconnecting: (value: boolean) => void) {
  const controller = new AbortController();
  let timer: number;
  let version: number | undefined;
  async function poll() {
    let delay = 100;
    try {
      const query = version === undefined ? "" : "?after=" + version;
      const response = await fetch("/api/v1/events/poll" + query, {
        cache: "no-store",
        signal: controller.signal,
      });
      if (response.status === 401) {
        if (!controller.signal.aborted)
          await cache.invalidateQueries({ queryKey: ["me"] });
        return;
      }
      if (!response.ok) throw new Error();
      const current: unknown = await response.json();
      if (typeof current !== "number") throw new Error();
      if (controller.signal.aborted) return;
      setReconnecting(false);
      if (version !== current) {
        version = current;
        await cache.invalidateQueries();
      }
    } catch {
      if (!controller.signal.aborted) setReconnecting(true);
      version = undefined;
      delay = 3000;
    }
    if (!controller.signal.aborted) timer = window.setTimeout(poll, delay);
  }
  void poll();
  return () => {
    controller.abort();
    window.clearTimeout(timer);
  };
}
