import {
  DndContext,
  DragOverlay,
  MouseSensor,
  TouchSensor,
  useSensor,
  useSensors,
  useDroppable,
  useDndContext,
  useDraggable,
  pointerWithin,
  type DragEndEvent,
} from "@dnd-kit/core";
import { useState, type ReactNode } from "react";
import { GripVertical, Archive } from "lucide-react";
import { useMutation } from "@tanstack/react-query";
import { api, cache, type Model } from "../shared/api";
import { ensureBacklog } from "./backlog";
import { Problem } from "../shared/ui";

type Task = Model["Task"];
type Column = Model["Column"];
function DragItem({
  id,
  children,
  lane,
}: {
  id: string;
  children: ReactNode;
  lane: boolean;
}) {
  const { attributes, listeners, setNodeRef, isDragging } = useDraggable({
    id,
    data: { kind: lane ? "column" : "task" },
  });
  const { setNodeRef: drop, isOver } = useDroppable({ id });
  const drag = { ...attributes, ...listeners };
  return (
    <div
      ref={drop}
      className={
        (lane ? "lane " : "drag-card ") +
        (isOver && !isDragging ? "over " : "") +
        (isDragging ? "dragging" : "")
      }
    >
      <div
        className={lane ? "lane-body" : ""}
        ref={setNodeRef}
        {...(lane ? {} : drag)}
      >
        {lane && (
          <button
            {...drag}
            type="button"
            className="handle"
            aria-label="Перетащить колонку"
          >
            <GripVertical />
          </button>
        )}
        {children}
      </div>
    </div>
  );
}
export function Lane({ id, children }: { id: string; children: ReactNode }) {
  return (
    <DragItem id={id} lane>
      {children}
    </DragItem>
  );
}
export function DraggableCard({
  id,
  children,
}: {
  id: string;
  children: ReactNode;
}) {
  return (
    <DragItem id={id} lane={false}>
      {children}
    </DragItem>
  );
}

const backlogTarget = "backlog-drop";

export function BacklogTarget({
  selected,
  open,
}: {
  selected: boolean;
  open: () => void;
}) {
  const { active } = useDndContext();
  const dragging = active?.data.current?.kind === "task";
  const { setNodeRef, isOver } = useDroppable({
    id: backlogTarget,
    disabled: !dragging,
  });
  return (
    <button
      type="button"
      className="btn backlog-target"
      ref={setNodeRef}
      data-dragging={dragging}
      data-over={isOver}
      aria-pressed={selected}
      onClick={open}
    >
      <Archive />
      Бэклог
    </button>
  );
}

export function DragBoard({
  bid,
  cols,
  all,
  children,
}: {
  bid: string;
  cols: Column[];
  all: Task[];
  children: ReactNode;
}) {
  const [overBacklog, hoverBacklog] = useState(false);
  const [preview, show] = useState<Task | Column>();
  const sensors = useSensors(
    useSensor(MouseSensor, { activationConstraint: { distance: 6 } }),
    useSensor(TouchSensor, {
      activationConstraint: { delay: 230, tolerance: 7 },
    }),
  );
  const key = ["board", bid];
  const place = (t: Task) => t.placements.find((p) => p.board_id === bid)!;
  const move = useMutation({
    mutationFn: async ({ active, over }: DragEndEvent) => {
      if (!over || active.id === over.id) return;
      const i = cols.findIndex((c) => c.id === active.id);
      if (over.id === backlogTarget) {
        const task = all.find((t) => t.id === active.id);
        if (!task) return;
        const cid =
          cols.find((c) => c.backlog)?.id ?? (await ensureBacklog(bid));
        await api.PATCH("/api/v1/tasks/{tid}/placements/{bid}", {
          params: { path: { tid: task.id, bid } },
          body: { cid, version: place(task).version },
        });
        return;
      }
      const target = all.find((t) => t.id === over.id);
      const cid = target ? place(target).column_id : String(over.id);
      const j = cols.findIndex((c) => c.id === cid);
      if (j < 0) return;
      await cache.cancelQueries({ queryKey: key });
      if (i >= 0) {
        const next = [...cols];
        next.splice(j, 0, ...next.splice(i, 1));
        cache.setQueryData([...key, "columns"], next);
        await api.PUT("/api/v1/boards/{bid}/order", {
          params: { path: { bid } },
          body: next.filter((c) => !c.backlog).map((c) => c.id),
        });
        return;
      }
      const task = all.find((t) => t.id === active.id);
      if (!task) return;
      const placement = place(task);
      const next = all.filter((t) => t !== task);
      let index = target ? next.indexOf(target) : next.length;
      const rect = active.rect.current.translated;
      if (
        target &&
        rect &&
        rect.top + rect.height / 2 > over.rect.top + over.rect.height / 2
      )
        index++;
      // Only a peer can anchor the drop: server positions may interleave priorities.
      const before = next
        .slice(index)
        .find(
          (t) => place(t).column_id === cid && t.priority === task.priority,
        );
      next.splice(index, 0, {
        ...task,
        placements: task.placements.map((p) =>
          p === placement
            ? { ...p, column_id: cid, version: p.version + 1 }
            : p,
        ),
      });
      cache.setQueryData([...key, "tasks"], next);
      await api.PATCH("/api/v1/tasks/{tid}/placements/{bid}", {
        params: { path: { tid: task.id, bid } },
        body: {
          cid,
          before: before ? place(before).id : null,
          version: placement.version,
        },
      });
    },
    onMutate: () => ({ cols, all }),
    onError: (_, __, previous) => {
      if (!previous) return;
      cache.setQueryData([...key, "columns"], previous.cols);
      cache.setQueryData([...key, "tasks"], previous.all);
    },
    onSettled: (_, __, event) =>
      event.over?.id === backlogTarget
        ? cache.invalidateQueries()
        : cache.invalidateQueries({ queryKey: key }),
  });
  return (
    <DndContext
      sensors={sensors}
      autoScroll
      collisionDetection={(args) => {
        const hits = pointerWithin(args);
        const card = hits.find((hit) => all.some((t) => t.id === hit.id));
        return card ? [card] : hits;
      }}
      onDragStart={({ active }) => {
        hoverBacklog(false);
        show([...all, ...cols].find((x) => x.id === active.id));
      }}
      onDragOver={({ over }) => hoverBacklog(over?.id === backlogTarget)}
      onDragCancel={() => show(undefined)}
      onDragEnd={(event) => {
        show(undefined);
        if (!move.isPending) move.mutate(event);
      }}
    >
      <Problem error={move.error} />
      {children}
      <DragOverlay
        dropAnimation={null}
        style={{ pointerEvents: "none", opacity: overBacklog ? 1 : 0.85 }}
      >
        {preview && (
          <div
            className="card shadow-lg rotate-2"
            style={
              overBacklog ? { translate: "0 calc(100% + 24px)" } : undefined
            }
            data-priority={"priority" in preview ? preview.priority : undefined}
          >
            <strong>{preview.title}</strong>
            {overBacklog && "due" in preview && preview.due && (
              <small>При переносе в бэклог срок снимется на всех досках</small>
            )}
          </div>
        )}
      </DragOverlay>
    </DndContext>
  );
}
