import { useCardVisit } from "../features/board-activity";
import { Attachments, PendingFiles, upload } from "../features/attachments";
import { Comments } from "../features/comments";
import { Properties, fields } from "../features/properties";
import { useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { Link2, Trash2, CalendarPlus } from "lucide-react";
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
export function TaskPanel({
  tid,
  close,
  board,
}: {
  tid: string;
  close: () => void;
  board?: BoardContext;
}) {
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
      title={data ? "Задача #" + data.number : "Задача"}
      close={close}
    >
      <Problem error={error} />
      {data && isFetchedAfterMount && !error ? (
        <Details key={tid} initial={data} board={board} close={close} />
      ) : (
        !error && <Loading label="Открываем задачу" kind="detail" />
      )}
    </Dialog>
  );
}
function Details({
  board,
  initial,
  close,
}: {
  board?: BoardContext;
  initial: Model["Task"];
  close: () => void;
}) {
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
        if (scheduling && placement) {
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
      close();
    },
    onSettled: () => cache.invalidateQueries(),
  });
  return (
    <>
      {initial.version !== task.version && (
        <p role="alert">
          Задачу изменили. Скопируйте свои правки и откройте её заново.
        </p>
      )}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          update.mutate(new FormData(e.currentTarget));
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
        <div className="row flex-wrap">
          <Button className="primary" type="submit" disabled={update.isPending}>
            {scheduling ? "Сохранить и вернуть на доску" : "Сохранить"}
          </Button>
          <Button
            onClick={async () => {
              await navigator.clipboard.writeText(location.href);
              copy(true);
            }}
          >
            <Link2 />
            {copied ? "Скопировано" : "Скопировать ссылку"}
          </Button>
        </div>
      </form>
      <Attachments task={initial} />
      {!scheduling && <Locations task={initial} close={close} />}
      <Comments task={initial} />
      {cache.getQueryData<Model["User"]>(["me"])?.id === task.creator_id && (
        <Button
          className="danger mt-auto"
          onClick={() => {
            if (confirm("Удалить задачу со всех досок?"))
              update.mutate(undefined);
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
  return (
    <>
      {" "}
      <Field
        label="Название задачи"
        placeholder="Что нужно сделать?"
        required
        name="title"
        maxLength={250}
        defaultValue={task?.title}
      />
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
      close={() => {
        if (!create.isPending) close();
      }}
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
