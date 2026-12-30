import { useCardVisit } from "../features/board-activity";
import { Attachments, PendingFiles, upload } from "../features/attachments";
import { Comments } from "../features/comments";
import { Properties, fields } from "../features/properties";
import { useCallback, useImperativeHandle, useRef, useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { Check, Link2, Trash2, CalendarPlus } from "lucide-react";
import { api, cache, type Model } from "../shared/api";
import {
  Loading,
  Button,
  Field,
  Dialog,
  DialogCancel,
  Problem,
} from "../shared/ui";
import { Locations } from "../features/locations";
type BoardContext = {
  through?: string;
  bid: string;
  columns: Model["Column"][];
};
function snapshot(form: HTMLFormElement) {
  return JSON.stringify([...new FormData(form)]);
}
export function TaskPanel({
  tid,
  close,
  board,
}: {
  tid: string;
  close: () => void;
  board?: BoardContext;
}) {
  const comment = useRef<HTMLInputElement>(null);
  const dismiss = useRef<((finish: () => void) => void) | null>(null);
  const { data, error, isFetchedAfterMount } = useQuery({
    refetchOnMount: "always",
    queryKey: ["task", tid],
    queryFn: async () =>
      (await api.GET("/api/v1/tasks/{tid}", { params: { path: { tid } } }))
        .data!,
  });
  return (
    <Dialog
      side
      allowSwipeClose={() => true}
      beforeDismiss={(finish) => {
        if (
          comment.current?.value.trim() &&
          !confirm("Закрыть без отправки комментария?")
        )
          return;
        if (dismiss.current) dismiss.current(finish);
        else finish();
      }}
      title={data ? "Задача #" + data.number : "Задача"}
      close={close}
    >
      <Problem error={error} />
      {data && isFetchedAfterMount ? (
        <Details
          key={tid}
          initial={data}
          board={board}
          close={close}
          comment={comment}
          dismiss={dismiss}
        />
      ) : (
        !error && <Loading label="Открываем задачу" kind="detail" />
      )}
    </Dialog>
  );
}
function Details({
  dismiss,
  comment,
  board,
  initial,
  close,
}: {
  board?: BoardContext;
  initial: Model["Task"];
  dismiss: React.Ref<(finish: () => void) => void>;
  comment: React.RefObject<HTMLInputElement | null>;
  close: () => void;
}) {
  const saved = useRef("");
  const editor = useRef<HTMLFormElement | null>(null);

  const captureEditor = useCallback((form: HTMLFormElement | null) => {
    editor.current = form;
    if (form) saved.current = snapshot(form);
  }, []);
  const [task] = useState(initial);
  useCardVisit(board?.bid, task.id, board?.through);
  const [plan, setPlan] = useState(false);
  const placement =
    board &&
    task.placements.find(
      (p) =>
        p.board_id === board.bid &&
        board.columns.some((c) => c.id === p.column_id && c.backlog),
    );
  const destinations = board?.columns.filter((c) => !c.backlog) ?? [];
  const scheduling = plan && !!placement;
  const [copied, copy] = useState(false);
  const params = { path: { tid: task.id } };
  const update = useMutation({
    mutationFn: async (data?: FormData) => {
      if (data) {
        const body = {
          title: String(data.get("title")),
          description: String(data.get("body")),
          version: task.version,
          fields: fields(data),
        };
        if (scheduling && placement && data.has("destination")) {
          await api.POST("/api/v1/tasks/{tid}/placements/{bid}/plan", {
            params: { path: { tid: task.id, bid: placement.board_id } },
            body: {
              ...body,
              cid: String(data.get("destination")),
              placement_version: placement.version,
            },
          });
        } else await api.PATCH("/api/v1/tasks/{tid}", { params, body });
      } else await api.DELETE("/api/v1/tasks/{tid}", { params });
    },
    onSettled: () => {
      void cache.invalidateQueries();
    },
  });
  function saveOnClose(finish: () => void) {
    if (update.isPending) return;
    const form = editor.current;
    if (!form) return finish();
    // Returning from backlog requires the explicit submit button.
    const data = new FormData(form);
    data.delete("destination");
    if (JSON.stringify([...data]) === saved.current) return finish();

    if (form.reportValidity()) update.mutate(data, { onSuccess: finish });
  }
  useImperativeHandle(dismiss, () => saveOnClose);
  return (
    <>
      {update.isError && (
        <Button
          onClick={() => {
            if (confirm("Закрыть без сохранения правок?")) close();
          }}
        >
          Закрыть без сохранения
        </Button>
      )}
      {initial.version !== task.version && (
        <p role="alert">
          Задачу изменили. Скопируйте свои правки и откройте её заново.
        </p>
      )}
      <form
        className="task-editor"
        ref={captureEditor}
        inert={update.isPending}
        onSubmit={(e) => {
          e.preventDefault();
          update.mutate(new FormData(e.currentTarget), { onSuccess: close });
        }}
      >
        {placement &&
          (destinations.length ? (
            <div className="stack rounded-xl bg-mist p-3">
              {scheduling ? (
                <>
                  <div className="row justify-between">
                    <strong>Вернуть на доску</strong>
                    <Button
                      disabled={update.isPending}
                      onClick={() => setPlan(false)}
                    >
                      Отмена
                    </Button>
                  </div>
                  <label>
                    Колонка назначения
                    <select
                      name="destination"
                      required
                      defaultValue={destinations.find((c) => !c.completed)?.id}
                    >
                      {destinations.map((c) => (
                        <option key={c.id} value={c.id}>
                          {c.title}
                        </option>
                      ))}
                    </select>
                  </label>
                  <small>
                    Задача переместится после сохранения. Срок и приоритет общие
                    для всех досок.
                  </small>
                </>
              ) : (
                <Button className="primary" onClick={() => setPlan(true)}>
                  <CalendarPlus />
                  Вытащить из бэклога
                </Button>
              )}
            </div>
          ) : (
            <small>Сначала добавьте рабочую колонку на доске.</small>
          ))}
        <TaskFields
          task={task}
          bid={board?.bid ?? task.placements[0]?.board_id}
        />
        <Problem error={update.error} />
        {update.isPending && <small role="status">Сохраняем…</small>}
        <div className="row flex-wrap task-actions">
          <Button className="primary" type="submit" disabled={update.isPending}>
            {scheduling ? "Сохранить и вернуть на доску" : "Сохранить"}
          </Button>
          <Button
            className="copy-task-link"
            aria-label={copied ? "Скопировано" : "Скопировать ссылку"}
            onClick={async () => {
              await navigator.clipboard.writeText(location.href);
              copy(true);
            }}
          >
            {copied ? <Check /> : <Link2 />}
            <span>{copied ? "Скопировано" : "Скопировать ссылку"}</span>
          </Button>
        </div>
      </form>
      <Attachments task={initial} />
      {!scheduling && (
        <Locations task={initial} close={() => saveOnClose(close)} />
      )}
      <Comments task={initial} input={comment} />
      {cache.getQueryData<Model["User"]>(["me"])?.id === task.creator_id && (
        <Button
          className="danger mt-auto"
          onClick={() => {
            if (confirm("Удалить задачу со всех досок?"))
              update.mutate(undefined, { onSuccess: close });
          }}
        >
          <Trash2 />
          Удалить со всех досок
        </Button>
      )}
    </>
  );
}

function TaskFields({ task, bid }: { task?: Model["Task"]; bid?: string }) {
  // Keep the uncontrolled field mounted when the phone rotates.
  const [multiline] = useState(() => matchMedia("(max-width: 600px)").matches);
  const title = {
    placeholder: "Что нужно сделать?",
    required: true,
    name: "title",
    maxLength: 250,
    defaultValue: task?.title,
  };
  return (
    <>
      {multiline ? (
        <label>
          Название задачи
          <textarea {...title} rows={2} className="phone-title" />
        </label>
      ) : (
        <Field label="Название задачи" {...title} />
      )}
      <label>
        Описание
        <textarea
          name="body"
          placeholder="Добавьте подробности"
          maxLength={10000}
          defaultValue={task?.description}
        />
      </label>
      <Properties bid={bid} task={task} />
    </>
  );
}

export function NewTaskPanel({
  bid,
  column,
  close,
}: {
  bid: string;
  column: Model["Column"];
  close: () => void;
}) {
  const [files, change] = useState<File[]>([]);
  const [created, remember] = useState<string>();
  const create = useMutation({
    mutationFn: async (form: FormData) => {
      const tid =
        created ??
        (
          await api.POST("/api/v1/boards/{bid}/tasks", {
            params: { path: { bid } },
            body: {
              cid: column.id,
              title: String(form.get("title")),
              description: String(form.get("body")),
              fields: fields(form),
            },
          })
        ).data!;
      remember(tid);
      for (const file of files) {
        await upload(tid, file);
        change((current) => current.slice(1));
      }
    },
    onSuccess: () => {
      close();
      return cache.invalidateQueries();
    },
  });
  return (
    <Dialog
      side
      title="Новая задача"
      close={close}
      dismissDisabled={create.isPending}
    >
      <small>Колонка · {column.title}</small>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (!create.isPending) create.mutate(new FormData(e.currentTarget));
        }}
      >
        {created ? (
          <p>
            Задача создана. {files.length > 0 && "Осталось прикрепить файлы."}
          </p>
        ) : (
          <TaskFields bid={bid} />
        )}
        <PendingFiles files={files} change={change} busy={create.isPending} />
        <Problem error={create.error} />
        <div className="row">
          <Button className="primary" type="submit" disabled={create.isPending}>
            {created
              ? files.length
                ? "Продолжить загрузку"
                : "Готово"
              : "Создать задачу"}
          </Button>
          <DialogCancel disabled={create.isPending}>
            {created ? "Закрыть" : "Отмена"}
          </DialogCancel>
        </div>
      </form>
    </Dialog>
  );
}
