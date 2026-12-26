import { Comments } from "../features/comments";
import { Properties, fields } from "../features/properties";
import { useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { Link2, Trash2 } from "lucide-react";
import { api, cache, type Model } from "../shared/api";
import { Button, Field, Dialog, Problem } from "../shared/ui";
import { Locations } from "../features/locations";
export function TaskPanel({ tid, close }: { tid: string; close: () => void }) {
  const { data, error } = useQuery({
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
      {data && !error ? (
        <Details key={tid} initial={data} close={close} />
      ) : (
        !error && "Загрузка…"
      )}
    </Dialog>
  );
}
function Details({
  initial,
  close,
}: {
  initial: Model["Task"];
  close: () => void;
}) {
  const [task] = useState(initial);
  const [copied, copy] = useState(false);
  const params = { path: { tid: task.id } };
  const update = useMutation({
    mutationFn: async (data?: FormData) => {
      if (data)
        await api.PATCH("/api/v1/tasks/{tid}", {
          params,
          body: {
            title: String(data.get("title")),
            description: String(data.get("body")),
            version: task.version,
            fields: fields(data),
          },
        });
      else await api.DELETE("/api/v1/tasks/{tid}", { params });
      close();
      await cache.invalidateQueries();
    },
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
        <Field
          label="Название задачи"
          required
          name="title"
          maxLength={250}
          defaultValue={task.title}
        />
        <label>
          Описание
          <textarea
            name="body"
            placeholder="Добавьте подробности"
            maxLength={10000}
            defaultValue={task.description}
          />
        </label>
        <Properties task={task} />
        <Problem error={update.error} />
        <div className="row flex-wrap">
          <Button className="primary" type="submit" disabled={update.isPending}>
            Сохранить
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
      <Locations task={initial} close={close} />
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
