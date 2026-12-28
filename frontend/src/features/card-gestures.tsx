import {
  createContext,
  useContext,
  useEffect,
  useRef,
  useState,
  type ReactNode,
  type TouchEvent as ReactTouch,
} from "react";
import * as Dialog from "@radix-ui/react-dialog";
import { ArrowLeft, ArrowRight, Archive, Expand, X } from "lucide-react";
import { useSearchParams } from "react-router-dom";
import type { Model } from "../shared/api";
import { Meta } from "./properties";

export const backlogTarget = "backlog-drop";
export const CardTouch = createContext<
  ((id: string, event: ReactTouch) => void) | null
>(null);
type Task = Model["Task"];
type Column = Model["Column"];
type Menu = {
  task: Task;
  top: number;
  above: boolean;
  prev?: Column;
  next?: Column;
};
type Reveal = {
  source: string;
  target: Column;
  right: boolean;
  confirm: () => void;
};
const Revealed = createContext<Reveal | null>(null);

export function SwipeAction({ id }: { id: string }) {
  const reveal = useContext(Revealed);
  if (!reveal || reveal.source !== id) return null;
  const Icon = reveal.right ? ArrowRight : ArrowLeft;
  return (
    <button
      type="button"
      className="swipe-confirm"
      data-side={reveal.right ? "left" : "right"}
      onClick={reveal.confirm}
    >
      <span>
        <Icon />
        Перенести
      </span>
      <strong className="line-clamp-2">{reveal.target.title}</strong>
    </button>
  );
}

export function CardGestures({
  bid,
  tasks,
  columns,
  move,
  children,
}: {
  bid: string;
  tasks: Task[];
  columns: Column[];
  move: (source: string, destination: string, saved: () => void) => void;
  children: ReactNode;
}) {
  const [, setSearch] = useSearchParams();
  const [reveal, revealAction] = useState<Reveal | null>(null);
  const [menu, show] = useState<Menu>();
  const [hover, highlight] = useState("");
  const [notice, notify] = useState("");
  useEffect(() => {
    if (!reveal) return;
    const controller = new AbortController();
    const options = { signal: controller.signal, capture: true };
    const close = () => revealAction(null);
    document.addEventListener(
      "pointerdown",
      (event) => {
        if (
          !(event.target as Element).closest(".drag-card:has(.swipe-confirm)")
        )
          close();
      },
      options,
    );
    document.addEventListener(
      "keydown",
      (event) => {
        if (event.key === "Escape") close();
      },
      options,
    );
    document.addEventListener("scroll", close, options);
    window.addEventListener("resize", close, options);
    return () => controller.abort();
  }, [reveal]);
  const cancel = useRef<() => void>(undefined);
  useEffect(() => () => cancel.current?.(), []);
  useEffect(() => {
    if (!notice) return;
    const timeout = setTimeout(() => notify(""), 2200);
    return () => clearTimeout(timeout);
  }, [notice]);

  function choose(action: string, task: Task) {
    show(undefined);
    highlight("");
    if (action === "open") {
      setSearch((old) => {
        const params = new URLSearchParams(old);
        params.set("task", task.id);
        return params;
      });
    } else if (action) {
      const title =
        action === backlogTarget
          ? "Бэклог"
          : columns.find((c) => c.id === action)?.title;
      move(task.id, action, () => {
        if (title) notify("Перемещено в «" + title + "»");
      });
    }
  }

  function start(id: string, event: ReactTouch) {
    cancel.current?.();
    notify("");
    const card = event.currentTarget as HTMLElement;
    const task = tasks.find((t) => t.id === id);
    const origin = event.touches[0];
    if (!task || !origin || event.touches.length !== 1) return;
    const cid = task.placements.find((p) => p.board_id === bid)?.column_id;
    const list = columns.filter((c) => !c.backlog);
    const index = list.findIndex((c) => c.id === cid);
    if (index < 0) return;
    const prev = list[index - 1],
      next = list[index + 1];
    const box = card.getBoundingClientRect();
    const startX = (origin.clientX - box.left) / box.width;
    // Keep the middle for paging. A full rightward swipe needs room on the left.
    const edge = startX >= 2 / 3 || startX <= 0.2;
    const closing = reveal?.source === id;
    let pending: Column | undefined;
    let right = false;
    let full = false;
    revealAction(null);
    const controller = new AbortController();
    const options = { signal: controller.signal, passive: false };
    let mode: "waiting" | "menu" | "swipe" = "waiting";
    let action = "";
    let moved = false;
    const timer = window.setTimeout(() => {
      if (closing) return;
      mode = "menu";
      const above = box.top > 195;
      const top = Math.max(
        above ? 166 : 20,
        Math.min(box.top, window.innerHeight - (above ? 160 : 290)),
      );
      show({ task, top, above, prev, next });
    }, 360);

    function stop() {
      clearTimeout(timer);
      controller.abort();
      card.style.removeProperty("translate");
      card.parentElement?.removeAttribute("data-swipe");
      card.parentElement?.removeAttribute("data-ready");
      card.parentElement?.removeAttribute("data-title");
      cancel.current = undefined;
    }
    function abort() {
      stop();
      show(undefined);
      highlight("");
    }
    cancel.current = abort;
    card.addEventListener("touchcancel", abort, options);
    window.addEventListener("blur", abort, options);
    card.addEventListener(
      "touchmove",
      (e) => {
        const point = e.touches[0];
        if (!point || e.touches.length !== 1) return abort();
        const dx = point.clientX - origin.clientX;
        const dy = point.clientY - origin.clientY;
        if (mode === "menu") {
          e.preventDefault();
          if (Math.hypot(dx, dy) > 12) moved = true;
          const button = document
            .elementFromPoint(point.clientX, point.clientY)
            ?.closest<HTMLElement>("[data-action]");
          action = button?.dataset.action ?? "";
          highlight(action);
          return;
        }
        if (mode === "waiting") {
          if (Math.hypot(dx, dy) < 7) return;
          clearTimeout(timer);
          // Leave vertical scrolling and center swipes to native scroll snapping.
          if (!edge || Math.abs(dx) < Math.abs(dy) * 1.3 || !e.cancelable)
            return stop();
          mode = "swipe";
        }
        e.preventDefault();
        right = dx > 0;
        const target = right ? next : prev;
        const distance = Math.abs(dx) / box.width;
        const endX = (point.clientX - box.left) / box.width;
        // Flick speed alone must never commit a move.
        full =
          distance >= 0.65 &&
          Math.abs(dx) > 2 * Math.abs(dy) &&
          (right ? endX >= 0.8 : endX <= 0.2);
        pending = distance >= 0.085 && !closing ? target : undefined;
        card.style.translate = (target && !closing ? dx : dx * 0.18) + "px";
        const frame = card.parentElement!;
        frame.dataset.swipe = dx > 0 ? "right" : "left";
        frame.dataset.ready = String(full && !!pending);
        frame.dataset.title = closing
          ? "Закрыть"
          : target
            ? (full ? "Отпустите · " : "") + target.title
            : "Нет соседней колонки";
      },
      options,
    );
    card.addEventListener(
      "touchend",
      (e) => {
        stop();
        if (mode === "waiting" && !closing) return;
        e.preventDefault();
        if (mode === "menu") {
          if (moved) choose(action, task);
        } else if (pending) {
          const target = pending;
          if (full) choose(target.id, task);
          else
            revealAction({
              source: id,
              target,
              right,
              confirm() {
                revealAction(null);
                choose(target.id, task);
              },
            });
        }
      },
      options,
    );
  }

  return (
    <CardTouch.Provider value={start}>
      <Revealed.Provider value={reveal}>{children}</Revealed.Provider>
      {notice && (
        <div className="gesture-notice" role="status">
          {notice}
        </div>
      )}
      {menu && (
        <Dialog.Root
          open
          onOpenChange={(open) => {
            if (!open) choose("", menu.task);
          }}
        >
          <Dialog.Portal>
            <Dialog.Overlay className="veil gesture-veil" />
            <Dialog.Content
              className="card-actions"
              style={{ top: menu.top }}
              data-above={menu.above}
              aria-describedby={undefined}
              onOpenAutoFocus={(e) => e.preventDefault()}
            >
              <div className="card" data-priority={menu.task.priority}>
                <Dialog.Title className="font-semibold line-clamp-2">
                  {menu.task.title}
                </Dialog.Title>
                <div className="row">
                  <small>#{menu.task.number}</small>
                  <Meta task={menu.task} />
                </div>
                <Dialog.Close aria-label="Закрыть">
                  <X />
                </Dialog.Close>
              </div>
              <div className="action-fan">
                {[
                  {
                    id: menu.prev?.id,
                    label: menu.prev?.title ?? "Назад",
                    Icon: ArrowLeft,
                  },
                  { id: "open", label: "Открыть", Icon: Expand },
                  { id: backlogTarget, label: "Бэклог", Icon: Archive },
                  {
                    id: menu.next?.id,
                    label: menu.next?.title ?? "Далее",
                    Icon: ArrowRight,
                  },
                ].map(({ id, label, Icon }) => (
                  <button
                    type="button"
                    key={id ?? label}
                    disabled={!id}
                    data-action={id}
                    data-hover={hover === id}
                    onClick={() => id && choose(id, menu.task)}
                  >
                    <span>
                      <Icon />
                    </span>
                    <strong className="line-clamp-2">{label}</strong>
                  </button>
                ))}
              </div>
              {menu.task.due && (
                <small className="due-hint">
                  В бэклоге срок снимется на всех досках
                </small>
              )}
            </Dialog.Content>
          </Dialog.Portal>
        </Dialog.Root>
      )}
    </CardTouch.Provider>
  );
}
