import { useEffect } from "react";
import { cache } from "../shared/api";
export function useLive() {
  useEffect(() => {
    if (import.meta.env.MODE === "vercel") return watchRevisions();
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
        if (!("version" in JSON.parse(e.data))) return;
        clearTimeout(timer);
        timer = window.setTimeout(() => void cache.invalidateQueries(), 100);
      };
      socket.onclose = () => {
        if (!disposed) {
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
  }, []);
}

function watchRevisions() {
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
      if (version !== current && !controller.signal.aborted) {
        version = current;
        await cache.invalidateQueries();
      }
    } catch {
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
