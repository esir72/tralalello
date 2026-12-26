import { useEffect } from "react";
import { cache } from "../shared/api";
export function useLive() {
  useEffect(() => {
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
