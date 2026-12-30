import {
  createContext,
  useContext,
  useEffect,
  useRef,
  useState,
  type ReactNode,
  type TouchEvent as ReactTouch,
} from "react";
import { ActionFan, backlogTarget } from "./action-fan";
import { ArrowLeft, ArrowRight } from "lucide-react";
import { useSearchParams } from "react-router-dom";
import type { Model } from "../shared/api";

export { backlogTarget };
const BoardTouch = createContext<
  ((event: ReactTouch<HTMLDivElement>) => void) | undefined
>(undefined);

export function BoardLanes({ children }: { children: ReactNode }) {
  const start = useContext(BoardTouch);
  return (
    <div className="lane-viewport" onTouchStart={start}>
      <div className="lanes">{children}</div>
    </div>
  );
}
type Task = Model["Task"];
type Column = Model["Column"];
type Menu = { task: Task; y: number; expanded?: boolean };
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
  onOpen,
  children,
}: {
  bid: string;
  tasks: Task[];
  columns: Column[];
  onOpen?: () => void;
  move: (
    source: string,
    destination: string,
    saved: () => void,
    gesture: "hold" | "swipe",
  ) => void;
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

  function choose(
    action: string,
    task: Task,
    gesture: "hold" | "swipe" = "hold",
  ) {
    highlight("");
    if (action === "more") {
      show((current) => current && { ...current, expanded: true });
      return;
    }
    show(undefined);
    if (action === "open") {
      if (onOpen) return onOpen();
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
      move(
        task.id,
        action,
        () => {
          if (title) notify("Перемещено в «" + title + "»");
        },
        gesture,
      );
    }
  }

  function start(event: ReactTouch<HTMLDivElement>) {
    if (!matchMedia("(max-width: 760px)").matches) return;
    cancel.current?.();
    notify("");
    const origin = event.touches[0];
    const surface: HTMLDivElement = event.currentTarget;
    const strip = surface.querySelector<HTMLElement>(".lanes");
    const target = event.target as Element;
    if (
      !origin ||
      !strip ||
      event.touches.length !== 1 ||
      target.closest(".swipe-confirm")
    )
      return;
    // Lock the gesture to its starting zone, including the padding alongside a card.
    const fraction = origin.clientX / window.innerWidth;
    const edge = fraction <= 0.25 || fraction >= 0.75;
    const bounds = strip.getBoundingClientRect();
    const x = Math.max(
      bounds.left + 24,
      Math.min(origin.clientX, bounds.right - 24),
    );
    const card =
      target.closest<HTMLElement>("[data-card-id]") ??
      (edge && !target.closest("button,select,a")
        ? document
            .elementFromPoint(x, origin.clientY)
            ?.closest<HTMLElement>("[data-card-id]")
        : null);
    const id = card?.dataset.cardId;
    const task = tasks.find((t) => t.id === id);
    const list = columns.filter((c) => !c.backlog);
    const cid = task?.placements.find((p) => p.board_id === bid)?.column_id;
    const index = list.findIndex((c) => c.id === cid);
    const prev = list[index - 1],
      next = list[index + 1];
    const frame = card?.parentElement;
    const box = frame?.getBoundingClientRect();
    const page = Math.round(strip.scrollLeft / strip.clientWidth);
    const width = strip.clientWidth;
    let pageDelta = 0;
    const closing = !!id && reveal?.source === id;
    let pending: Column | undefined;
    let right = false;
    let full = false;
    revealAction(null);
    const controller = new AbortController();
    const options = { signal: controller.signal, passive: false };
    let mode: "waiting" | "menu" | "swipe" | "page" = "waiting";
    let action = "";
    let moved = false;
    const timer = window.setTimeout(() => {
      if (closing || !task || !target.closest("[data-card-id]")) return;
      mode = "menu";
      show({ task, y: origin.clientY });
      navigator.vibrate?.(16);
    }, 360);

    const stop = () => {
      clearTimeout(timer);
      controller.abort();
      if (mode === "page") {
        strip.removeAttribute("data-paging");
        strip.scrollTo({ left: width * (page + pageDelta) });
      }
      card?.style.removeProperty("translate");
      frame?.removeAttribute("data-swipe");
      frame?.removeAttribute("data-ready");
      frame?.removeAttribute("data-title");
      cancel.current = undefined;
    };
    function abort() {
      pageDelta = 0;
      stop();
      show(undefined);
      highlight("");
    }
    cancel.current = abort;
    surface.addEventListener("touchcancel", abort, options);
    window.addEventListener("blur", abort, options);
    surface.addEventListener(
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
          action = button?.matches(":disabled")
            ? ""
            : (button?.dataset.action ?? "");
          highlight(action);
          return;
        }
        if (mode === "waiting") {
          if (Math.hypot(dx, dy) < 7) return;
          clearTimeout(timer);
          if (Math.abs(dx) < Math.abs(dy) * 1.3) return stop();
          mode = edge && card ? "swipe" : "page";
        }
        if (e.cancelable) e.preventDefault();
        if (mode === "page") {
          strip.dataset.paging = "true";
          strip.scrollTo({ left: width * page - dx, behavior: "instant" });
          pageDelta =
            Math.abs(dx) >= Math.min(64, width * 0.18) ? -Math.sign(dx) : 0;
          return;
        }
        if (!card || !frame || !box || !task) return;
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
    surface.addEventListener(
      "touchend",
      (e) => {
        stop();
        if (mode === "waiting" && !closing) return;
        e.preventDefault();
        if (!task || !id) return;
        if (mode === "menu") {
          if (moved) choose(action, task);
        } else if (pending) {
          const target = pending;
          if (full) choose(target.id, task, "swipe");
          else
            revealAction({
              source: id,
              target,
              right,
              confirm() {
                revealAction(null);
                choose(target.id, task, "swipe");
              },
            });
        }
      },
      options,
    );
  }

  return (
    <BoardTouch.Provider value={start}>
      <Revealed.Provider value={reveal}>{children}</Revealed.Provider>
      {notice && (
        <div className="gesture-notice" role="status">
          {notice}
        </div>
      )}
      {menu && (
        <ActionFan
          task={menu.task}
          bid={bid}
          columns={columns.filter((c) => !c.backlog)}
          y={menu.y}
          expanded={!!menu.expanded}
          hover={hover}
          choose={(action) => choose(action, menu.task)}
          back={() => show({ ...menu, expanded: false })}
        />
      )}
    </BoardTouch.Provider>
  );
}
