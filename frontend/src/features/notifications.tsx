import * as D from "@radix-ui/react-dialog";
import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useMutation, useQuery, keepPreviousData } from "@tanstack/react-query";
import { Bell, CheckCheck, X, Monitor, MonitorCheck } from "lucide-react";
import { api, cache, type Model } from "../shared/api";
import { Loading, Button, Problem } from "../shared/ui";

type Notice = Model["Notice"];
const labels: Record<Model["Kind"], string> = {
  invite: "Приглашение на доску",
  assigned: "Вам назначена задача",
  due: "Изменился срок",
  comment: "Новый комментарий",
  reply: "Ответ в обсуждении",
  mention: "Вас упомянули",
  review: "Задача на проверке",
};
function link(n: Notice) {
  const base = n.board_id ? "/boards/" + n.board_id : "/inbox";
  return (
    base +
    (n.task_id ? "?task=" + n.task_id : "") +
    (n.comment_id ? "&comment=" + n.comment_id : "")
  );
}
function Summary({ item: n }: { item: Notice }) {
  return (
    <span className="grid gap-1 min-w-0">
      <span className="text-ocean font-semibold text-xs">{labels[n.kind]}</span>
      <span className="font-medium line-clamp-2">
        {n.number && <span className="text-muted">#{n.number} </span>}
        {n.title}
      </span>
      <span className="text-muted line-clamp-2 text-[13px]">
        {n.actor}
        {n.preview && " · " + n.preview}
      </span>
    </span>
  );
}

function DesktopAlerts({ storageKey }: { storageKey: string }) {
  const [active, toggle] = useState(
    () => localStorage.getItem(storageKey) === "on",
  );
  const [permission, set] = useState(() => window.Notification?.permission);
  const [failed, fail] = useState(false);
  if (!permission) return null;
  if (permission === "denied")
    return <small>Уведомления отключены в настройках браузера</small>;
  const on = active && permission === "granted";
  return (
    <>
      <Button
        className="w-full"
        onClick={async () => {
          try {
            const result = on
              ? permission
              : await Notification.requestPermission();
            set(result);
            const next = !on && result === "granted";
            localStorage.setItem(storageKey, next ? "on" : "off");
            toggle(next);
          } catch {
            fail(true);
          }
        }}
      >
        {on ? <MonitorCheck /> : <Monitor />}
        {on
          ? "Отключить уведомления браузера"
          : "Включить уведомления браузера"}
      </Button>
      {failed && <small>Не удалось запросить разрешение браузера</small>}
    </>
  );
}

export function useNotifications(uid: string) {
  const [open, show] = useState(false);
  const [limit, expand] = useState(30);
  const [toast, popup] = useState<string>();
  const navigate = useNavigate();
  const storageKey = "notifications:" + uid;
  const { data, error, isPending } = useQuery({
    queryKey: ["notifications", uid, limit],
    placeholderData: keepPreviousData,
    queryFn: async () =>
      (await api.GET("/api/v1/notifications", { params: { query: { limit } } }))
        .data!,
  });
  const {
    mutate: read,
    error: readError,
    isPending: saving,
  } = useMutation({
    mutationFn: async (id?: string) => {
      if (id)
        await api.POST("/api/v1/notifications/{nid}/read", {
          params: { path: { nid: id } },
        });
      else await api.POST("/api/v1/notifications/read");
      await cache.invalidateQueries({ queryKey: ["notifications", uid] });
    },
  });
  function visit(n: Notice) {
    show(false);
    popup(undefined);
    if (!n.seen) read(n.id);
    navigate(link(n));
  }
  const last = useRef<string | null>(null);
  const latest = data?.items[0];
  const current = data?.items.find((n) => n.id === toast && !n.seen);
  useEffect(() => {
    if (!data) return;
    const previous = last.current;
    last.current = latest?.created ?? "";
    if (
      previous === null ||
      !latest ||
      latest.seen ||
      latest.created <= previous
    )
      return;
    const timer = setTimeout(() => popup(latest.id), 0);
    if (
      window.Notification?.permission === "granted" &&
      localStorage.getItem(storageKey) === "on"
    ) {
      try {
        const alert = new Notification(labels[latest.kind], {
          body: latest.actor + " · " + latest.title,
          tag: latest.id,
        });
        alert.onclick = () => {
          window.focus();
          alert.close();
          read(latest.id);
          navigate(link(latest));
          show(false);
        };
      } catch {
        /* Some mobile browsers only support notifications from service workers. */
      }
    }
    return () => clearTimeout(timer);
  }, [data, latest, navigate, read, storageKey]);
  useEffect(() => {
    if (!toast) return;
    const timer = setTimeout(() => popup(undefined), 6500);
    return () => clearTimeout(timer);
  }, [toast]);
  const count = data?.unread ?? 0;
  const bell = (compact: boolean) => (
    <Button
      className={"noticebell " + (compact ? "" : "expanded")}
      aria-label={"Уведомления, непрочитанных " + count}
      aria-expanded={open}
      onClick={() => show(true)}
    >
      <Bell />
      {!compact && "Уведомления"}
      {count > 0 && <span>{count > 99 ? "99+" : count}</span>}
    </Button>
  );
  return {
    bell,
    panel: (
      <>
        {current && !open && (
          <div role="status" className="notice-toast">
            <button
              className="cursor-pointer text-left grow"
              onClick={() => visit(current)}
            >
              <Summary item={current} />
            </button>
            <Button
              aria-label="Скрыть уведомление"
              onClick={() => popup(undefined)}
            >
              <X />
            </Button>
          </div>
        )}
        <D.Root open={open} onOpenChange={show}>
          <D.Portal>
            <D.Overlay className="dialog-dim fixed inset-0 z-30 bg-ink/10" />
            <D.Content className="notice-panel" aria-describedby={undefined}>
              <div className="row px-4 pt-3">
                <D.Title className="grow">Уведомления</D.Title>
                <D.Close asChild>
                  <Button aria-label="Закрыть уведомления">
                    <X />
                  </Button>
                </D.Close>
              </div>
              <div className="row px-4 pb-2 justify-between border-b border-line">
                <small>Непрочитанных · {count}</small>
                <Button
                  className="text-ocean text-xs"
                  disabled={!count || saving}
                  onClick={() => read(undefined)}
                >
                  <CheckCheck />
                  Прочитать все
                </Button>
              </div>
              <div className="overflow-auto min-h-0">
                <Problem error={error ?? readError} />
                {isPending ? (
                  <div className="p-5">
                    <Loading label="Загружаем уведомления" kind="list" />
                  </div>
                ) : (
                  !error &&
                  !data?.items.length && (
                    <div className="grid justify-items-center text-center gap-2 p-8">
                      <Bell />
                      <strong>Пока тихо</strong>
                      <small>
                        Здесь появятся комментарии, назначения и приглашения на
                        доски.
                      </small>
                    </div>
                  )
                )}
                {data?.items.map((n) => (
                  <button
                    key={n.id}
                    data-unread={!n.seen}
                    className="notice-item"
                    onClick={() => visit(n)}
                  >
                    <Summary item={n} />
                    <time className="text-muted text-xs" dateTime={n.created}>
                      {new Date(n.created).toLocaleString("ru", {
                        day: "numeric",
                        month: "short",
                        hour: "2-digit",
                        minute: "2-digit",
                      })}
                    </time>
                  </button>
                ))}
                {data?.more && (
                  <Button className="w-full" onClick={() => expand(limit + 30)}>
                    Показать ещё
                  </Button>
                )}
              </div>
              <div className="p-2 border-t border-line">
                <DesktopAlerts storageKey={storageKey} />
              </div>
            </D.Content>
          </D.Portal>
        </D.Root>
      </>
    ),
  };
}
