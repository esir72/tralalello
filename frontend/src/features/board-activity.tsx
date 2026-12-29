import { useEffect } from "react";
import { useMutation } from "@tanstack/react-query";
import { SquarePlus, MessageCircle, Paperclip } from "lucide-react";
import { api, cache, type Model } from "../shared/api";
import "./board-activity.css";

const categories = [
  { key: "new_tasks", label: "Новые задачи", Icon: SquarePlus },
  { key: "new_comments", label: "Новые комментарии", Icon: MessageCircle },
  { key: "new_files", label: "Новые вложения", Icon: Paperclip },
] as const;

export function Activity({
  board,
  compact = false,
}: {
  board: Model["Board"];
  compact?: boolean;
}) {
  if (!board.latest_activity) return null;
  return (
    <span className="board-activity" data-compact={compact}>
      {!compact && <strong>Новое</strong>}
      {categories.map(
        ({ key, label, Icon }) =>
          board[key] > 0 && (
            <span key={key} title={label + " · " + board[key]}>
              <Icon aria-hidden />
              <span className="sr-only">{label} </span>
              <b>{board[key]}</b>
            </span>
          ),
      )}
    </span>
  );
}

export function useBoardVisit(bid: string, through: string | null) {
  const { mutate } = useMutation({
    mutationFn: async (snapshot: string) =>
      api.POST("/api/v1/boards/{bid}/seen", {
        params: { path: { bid } },
        body: { through: snapshot },
      }),
    onSuccess: () => cache.invalidateQueries({ queryKey: ["boards"] }),
  });
  useEffect(() => {
    if (!through) return;
    let timer: number;
    function schedule() {
      window.clearTimeout(timer);
      if (document.visibilityState === "visible" && through) {
        const snapshot = through;
        timer = window.setTimeout(() => mutate(snapshot), 1100);
      }
    }
    schedule();
    document.addEventListener("visibilitychange", schedule);
    return () => {
      window.clearTimeout(timer);
      document.removeEventListener("visibilitychange", schedule);
    };
  }, [bid, through, mutate]);
}
