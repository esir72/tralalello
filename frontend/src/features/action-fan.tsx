import * as Dialog from "@radix-ui/react-dialog";
import {
  Archive,
  ArrowLeft,
  Check,
  CircleCheckBig,
  CircleDashed,
  Clock3,
  Ellipsis,
  Expand,
  ScanEye,
  X,
} from "lucide-react";
import type { CSSProperties } from "react";
import type { Model } from "../shared/api";
import { Meta } from "./properties";

export const backlogTarget = "backlog-drop";
const icons = [CircleDashed, Clock3, ScanEye, CircleCheckBig];

export function ActionFan({
  task,
  bid,
  columns,
  y,
  expanded,
  hover,
  choose,
  back,
}: {
  task: Model["Task"];
  bid: string;
  columns: Model["Column"][];
  y: number;
  expanded: boolean;
  hover: string;
  choose: (action: string) => void;
  back: () => void;
}) {
  const current = task.placements.find((p) => p.board_id === bid)?.column_id;
  const actions = [
    { id: "open", title: "Открыть", Icon: Expand, color: "" },
    ...columns.slice(0, 4).map((c, i) => ({
      id: c.id,
      title: c.title,
      Icon: c.completed ? CircleCheckBig : icons[i]!,
      color: c.color,
    })),
    ...(columns.length > 4
      ? [{ id: "more", title: "Все колонки", Icon: Ellipsis, color: "" }]
      : []),
    { id: backlogTarget, title: "Бэклог", Icon: Archive, color: "" },
  ];
  const middle = (actions.length - 1) / 2;
  return (
    <Dialog.Root
      open
      onOpenChange={(open) => {
        if (!open) choose("");
      }}
    >
      <Dialog.Portal>
        <Dialog.Overlay className="veil gesture-veil" />
        <Dialog.Content
          className={expanded ? "all-columns" : "card-actions"}
          style={{ "--finger": y + "px", "--middle": middle } as CSSProperties}
          aria-describedby={undefined}
          onOpenAutoFocus={(e) => e.preventDefault()}
          onEscapeKeyDown={(e) => {
            if (expanded) {
              e.preventDefault();
              back();
            }
          }}
        >
          {expanded ? (
            <>
              <div className="row">
                <button aria-label="Назад" onClick={back}>
                  <ArrowLeft />
                </button>
                <Dialog.Title className="grow">Все колонки</Dialog.Title>
                <Dialog.Close aria-label="Закрыть">
                  <X />
                </Dialog.Close>
              </div>
              <div className="column-options">
                {columns.map((c) => (
                  <button
                    type="button"
                    key={c.id}
                    disabled={current === c.id}
                    onClick={() => choose(c.id)}
                  >
                    <span
                      className="statusdot"
                      style={{ borderColor: c.color }}
                    />
                    <span className="grow">{c.title}</span>
                    {current === c.id && <Check aria-label="Текущая колонка" />}
                  </button>
                ))}
              </div>
            </>
          ) : (
            <>
              <div className="card" data-priority={task.priority}>
                <div className="row">
                  <small className="grow">#{task.number}</small>
                  <Dialog.Close aria-label="Закрыть">
                    <X />
                  </Dialog.Close>
                </div>
                <Dialog.Title className="font-semibold line-clamp-3">
                  {task.title}
                </Dialog.Title>
                <div className="row flex-wrap">
                  <Meta task={task} />
                </div>
                {task.due && (
                  <small className="due-hint">
                    В бэклоге срок снимется на всех досках
                  </small>
                )}
              </div>
              <div className="action-fan">
                {actions.map(({ id, title, Icon, color }, index) => {
                  const step = index - middle;
                  // Keep the vertical spacing uniform so adjacent hit areas never overlap.
                  const offset = 1 - Math.cos(((step / middle) * Math.PI) / 2);
                  return (
                    <button
                      type="button"
                      key={id}
                      disabled={id === current}
                      aria-current={id === current ? "step" : undefined}
                      data-action={id}
                      data-hover={hover === id}
                      onClick={() => choose(id)}
                      style={
                        {
                          "--step": step,
                          "--offset": offset,
                          "--accent": color || "var(--color-ocean)",
                          "--delay": Math.abs(step) * 22 + "ms",
                        } as CSSProperties
                      }
                    >
                      <span>
                        <Icon />
                      </span>
                      <strong className="line-clamp-2">{title}</strong>
                    </button>
                  );
                })}
              </div>
            </>
          )}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
