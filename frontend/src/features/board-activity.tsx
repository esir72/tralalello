import { useState, useEffect } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import {
  SquarePlus,
  MessageCircle,
  Paperclip,
  CheckCheck,
  Inbox,
} from "lucide-react";
import { api, cache, type Model } from "../shared/api";
import { Button, Dialog, Problem } from "../shared/ui";
import { Link, useSearchParams } from "react-router-dom";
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

type Update = Model["CardActivity"];
export type Updates = Map<string, Update>;

export function useUpdates(bid?: string) {
  return useQuery({
    queryKey: ["board", bid, "activity"],
    enabled: !!bid,
    queryFn: async () =>
      (
        await api.GET("/api/v1/boards/{bid}/activity", {
          params: { path: { bid: bid! } },
        })
      ).data ?? [],
    select: indexUpdates,
  });
}
function indexUpdates(items: Update[]): Updates {
  return new Map(items.map((item) => [item.task_id, item]));
}

function useSeen() {
  return useMutation({
    mutationFn: async ({
      bid,
      through,
      task_id,
    }: {
      bid: string;
      through: string;
      task_id?: string;
    }) => {
      await api.POST("/api/v1/boards/{bid}/seen", {
        params: { path: { bid } },
        body: { through, task_id },
      });
    },
    onSuccess: (_, { bid }) =>
      Promise.all([
        cache.invalidateQueries({ queryKey: ["boards"] }),
        cache.invalidateQueries({ queryKey: ["board", bid, "activity"] }),
      ]),
  });
}

export function useCardVisit(
  bid: string | undefined,
  tid: string,
  through?: string,
) {
  const { mutate } = useSeen();
  useEffect(() => {
    if (!through || !bid) return;
    const snapshot = { bid, through, task_id: tid };
    function seen() {
      if (document.visibilityState === "visible") {
        mutate(snapshot);
        document.removeEventListener("visibilitychange", seen);
      }
    }
    document.addEventListener("visibilitychange", seen);
    seen();
    return () => document.removeEventListener("visibilitychange", seen);
  }, [bid, tid, through, mutate]);
}

export function CardBadges({ item }: { item?: Update }) {
  if (!item) return null;
  return (
    <span className="card-badges">
      {item.new_tasks > 0 && <span className="fresh">Новая</span>}
      {item.new_comments > 0 && (
        <span className="replies" title="Новые комментарии">
          <MessageCircle />
          <span className="sr-only">Новые комментарии </span>+
          {item.new_comments}
        </span>
      )}
      {item.new_files > 0 && (
        <span title="Новые вложения">
          <Paperclip />
          <span className="sr-only">Новые вложения </span>+{item.new_files}
        </span>
      )}
    </span>
  );
}

export function UpdatesButton({
  bid,
  updates,
}: {
  bid: string;
  updates: Updates;
}) {
  const [search] = useSearchParams();
  const [open, setOpen] = useState(false);
  const seen = useSeen();
  const { data: tasks = [], error } = useQuery({
    queryKey: ["board", bid, "tasks"],
    enabled: open,
    queryFn: async () =>
      (
        await api.GET("/api/v1/boards/{bid}/tasks", {
          params: { path: { bid } },
        })
      ).data ?? [],
  });
  const byId = new Map(tasks.map((t) => [t.id, t]));
  const entries = Array.from(updates.values());
  const first = entries[0];
  if (!first) return null;
  return (
    <>
      <Button
        className="updates-button"
        aria-label={"Что нового, задач с изменениями " + entries.length}
        onClick={() => setOpen(true)}
      >
        <Inbox />
        <span>Что нового</span>
        <b>{entries.length}</b>
      </Button>
      {open && (
        <Dialog title="Что нового" close={() => setOpen(false)}>
          <Problem error={error ?? seen.error} />
          <div className="updates-list">
            {entries.map((item) => {
              const task = byId.get(item.task_id);
              return (
                task && (
                  <Link
                    key={task.id}
                    to={
                      "?" +
                      new URLSearchParams([
                        ...search,
                        ["task", task.id],
                      ]).toString()
                    }
                    onClick={() => setOpen(false)}
                  >
                    <small>#{task.number}</small>
                    <strong>{task.title}</strong>
                    <CardBadges item={item} />
                  </Link>
                )
              );
            })}
          </div>
          <Button
            className="outlineBtn"
            disabled={seen.isPending}
            onClick={() =>
              seen.mutate(
                { bid, through: first.latest_activity },
                { onSuccess: () => setOpen(false) },
              )
            }
          >
            <CheckCheck />
            Отметить всё прочитанным
          </Button>
        </Dialog>
      )}
    </>
  );
}
