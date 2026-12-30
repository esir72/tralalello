import { DesktopPractice } from "./desktop-practice";
import * as D from "@radix-ui/react-dialog";
import {
  useCallback,
  useLayoutEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { RotateCcw } from "lucide-react";
import type { Model } from "../shared/api";
import {
  BoardLanes,
  CardGestures,
  SwipeAction,
  backlogTarget,
} from "./card-gestures";

const columns: Model["Column"][] = [
  "К выполнению",
  "В работе",
  "Проверка",
  "Готово",
].map((title, position) => ({
  id: String(position),
  title,
  position,
  color: ["#3780c6", "#f5b440", "#9164cc", "#1aad86"][position]!,
  completed: position === 3,
  backlog: false,
}));

export function Practice({
  mode,
  next,
  finish,
  children,
}: {
  mode: "drag" | "swipe" | "hold" | "done";
  next: () => void;
  finish: () => void;
  children: ReactNode;
}) {
  // The preceding step opens an editor. Let it finish closing before
  // mounting the practice dialog and its nested action menu.
  const [ready, setReady] = useState(false);
  useLayoutEffect(() => {
    const observer = new MutationObserver(check);
    function check() {
      if (document.querySelector('[role="dialog"],[role="menu"]')) return;
      observer.disconnect();
      setReady(true);
    }
    observer.observe(document.body, { childList: true, subtree: true });
    const frame = requestAnimationFrame(check);
    return () => {
      cancelAnimationFrame(frame);
      observer.disconnect();
    };
  }, []);
  const [column, place] = useState("1");
  const [hint, say] = useState("");
  const stage = useRef<HTMLDivElement>(null);
  const backlog = column === backlogTarget;
  const task: Model["Task"] = {
    id: "practice",
    number: 1,
    title: "Выбрать имя для акулы",
    priority: "medium",
    description: "",
    version: 1,
    creator_id: "demo",
    due: null,
    start_date: null,
    labels: [],
    label_colors: {},
    checklist: [],
    attachment_count: 0,
    assignee: null,
    assigned_name: null,
    placements: [
      {
        id: "sample",
        board_id: "demo",
        column_id: column,
        version: 1,
        started_at: null,
        finished_at: null,
      },
    ],
  };
  const locate = useCallback(() => {
    const strip = stage.current?.querySelector(".lanes");
    if (strip)
      strip.scrollTo({
        left: strip.clientWidth * (backlog ? 0 : Number(column)),
        behavior: "instant",
      });
  }, [backlog, column]);
  useLayoutEffect(() => {
    if (!ready || mode === "drag") return;
    locate();
    const observer = new ResizeObserver(locate);
    observer.observe(stage.current!);
    return () => observer.disconnect();
  }, [locate, mode, ready]);
  if (!ready) return null;
  if (mode === "drag")
    return <DesktopPractice finish={finish}>{children}</DesktopPractice>;
  const pages = backlog ? [{ id: backlogTarget, title: "Бэклог" }] : columns;
  return (
    <D.Root
      open
      onOpenChange={(open) => {
        if (!open) finish();
      }}
    >
      <D.Portal>
        <D.Overlay className="practice-dim" />
        <D.Content
          className="practice"
          aria-describedby={undefined}
          onOpenAutoFocus={(event) => {
            event.preventDefault();
            stage.current?.focus({ preventScroll: true });
          }}
        >
          <D.Title className="sr-only">Тренировка жестов</D.Title>
          <div ref={stage} tabIndex={-1} className="practice-stage">
            <div className="row">
              <strong className="grow">Тренировка жестов</strong>
              <button
                type="button"
                aria-label="Вернуть карточку в работу"
                onClick={() => {
                  place("1");
                  say("");
                  if (column === "1") locate();
                }}
              >
                <RotateCcw size={17} />
              </button>
            </div>
            <CardGestures
              bid="demo"
              tasks={[task]}
              columns={columns}
              onOpen={() => say("Тренировка без сохранения. Попробуйте жест.")}
              move={(_, destination, _saved, gesture) => {
                place(destination);
                const name =
                  columns.find((c) => c.id === destination)?.title ?? "Бэклог";
                say("Перенесено в «" + name + "»");
                if (mode === gesture) next();
              }}
            >
              <BoardLanes>
                {pages.map((page) => (
                  <div key={page.id} className="practice-page">
                    <strong>{page.title}</strong>
                    {page.id === column ? (
                      <div className="drag-card">
                        <SwipeAction id={task.id} />
                        <div
                          className="card"
                          data-card-id={task.id}
                          data-priority={task.priority}
                        >
                          <small>Учебная карточка</small>
                          <strong>{task.title}</strong>
                          <div className="tour-zones" aria-hidden>
                            <span>Задача</span>
                            <span>Колонки</span>
                            <span>Задача</span>
                          </div>
                        </div>
                      </div>
                    ) : (
                      <button type="button" onClick={locate}>
                        Вернуться к карточке
                      </button>
                    )}
                  </div>
                ))}
              </BoardLanes>
            </CardGestures>
            <div className="practice-result" role="status">
              {hint || "Ваши задачи не изменятся"}
            </div>
          </div>
          {children}
        </D.Content>
      </D.Portal>
    </D.Root>
  );
}
