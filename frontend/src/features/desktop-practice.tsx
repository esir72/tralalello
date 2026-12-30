import {
  DndContext,
  useDraggable,
  useDroppable,
  pointerWithin,
  KeyboardSensor,
  PointerSensor,
  useSensor,
  useSensors,
  type CollisionDetection,
  closestCenter,
} from "@dnd-kit/core";
import * as Dialog from "@radix-ui/react-dialog";
import { ArrowRight, GripVertical, CheckCircle2 } from "lucide-react";
import { useState, type ReactNode } from "react";

function SampleCard() {
  const { attributes, listeners, setNodeRef, transform, isDragging } =
    useDraggable({ id: "lesson" });
  return (
    <button
      type="button"
      className="card sample-card"
      ref={setNodeRef}
      {...attributes}
      {...listeners}
      style={
        transform
          ? {
              transform:
                "translate(" + transform.x + "px," + transform.y + "px)",
            }
          : undefined
      }
      data-dragging={isDragging}
    >
      <GripVertical />
      <span>
        <small>Учебная карточка</small>Выбрать имя для акулы
      </span>
    </button>
  );
}
function Lane({ name, active }: { name: string; active: boolean }) {
  const { setNodeRef, isOver } = useDroppable({ id: name });
  return (
    <div ref={setNodeRef} className="sample-lane" data-over={isOver}>
      <strong>{name}</strong>
      {active ? (
        <SampleCard />
      ) : (
        <div className="sample-slot">Перетащите сюда</div>
      )}
    </div>
  );
}
const detect: CollisionDetection = (args) =>
  args.pointerCoordinates ? pointerWithin(args) : closestCenter(args);
export function DesktopPractice({
  children,
  finish,
}: {
  children: ReactNode;
  finish: () => void;
}) {
  const [position, setPosition] = useState("К выполнению");
  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 4 } }),
    useSensor(KeyboardSensor, {
      coordinateGetter: (event, { currentCoordinates }) => {
        const width = document.querySelector(".sample-lane")?.clientWidth ?? 0;
        if (event.code === "ArrowRight" || event.code === "ArrowLeft")
          return {
            ...currentCoordinates,
            x:
              currentCoordinates.x +
              (event.code === "ArrowRight" ? width : -width),
          };
      },
    }),
  );
  return (
    <Dialog.Root
      open
      onOpenChange={(open) => {
        if (!open) finish();
      }}
    >
      <Dialog.Portal>
        <Dialog.Overlay className="practice-dim" />
        <Dialog.Content
          className="practice desktop-practice"
          aria-describedby={undefined}
        >
          <Dialog.Title className="sr-only">
            Тренировка перетаскивания
          </Dialog.Title>
          <DndContext
            sensors={sensors}
            collisionDetection={detect}
            onDragEnd={({ over }) => {
              if (over) setPosition(String(over.id));
            }}
          >
            <div className="sample-board">
              <Lane name="К выполнению" active={position === "К выполнению"} />
              <ArrowRight />
              <Lane name="В работе" active={position === "В работе"} />
              <div className="row" role="status">
                {position === "В работе" ? (
                  <>
                    <CheckCircle2 />
                    Получилось! Задача в работе.
                  </>
                ) : (
                  "С клавиатуры — пробел, стрелка вправо и ещё раз пробел"
                )}
              </div>
            </div>
          </DndContext>
          {children}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
