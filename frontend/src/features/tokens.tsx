import { useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { api, cache } from "../shared/api";
import { Button, Field, Problem } from "../shared/ui";
export function Tokens() {
  const [secret, set] = useState("");
  const key = ["tokens"];
  const list = useQuery({
    queryKey: key,
    queryFn: async () => (await api.GET("/api/v1/tokens")).data ?? [],
  });
  const action = useMutation({
    mutationFn: async ({ id, name }: { id?: string; name?: string }) => {
      set("");
      if (id)
        await api.DELETE("/api/v1/tokens/{key}", {
          params: { path: { key: id } },
        });
      else if (name)
        set((await api.POST("/api/v1/tokens", { body: { name } })).data!);
      await cache.invalidateQueries({ queryKey: key });
    },
  });
  return (
    <section className="stack border-t border-line pt-4">
      <h2>Личные токены</h2>
      <small>
        Токен даёт доступ к вашим доскам и задачам.{" "}
        <a
          className="underline"
          href="/api/docs"
          target="_blank"
          rel="noreferrer"
        >
          Документация API
        </a>
      </small>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          action.mutate({
            name: String(new FormData(e.currentTarget).get("name")),
          });
          e.currentTarget.reset();
        }}
      >
        <Field
          required
          label="Название токена"
          name="name"
          placeholder="Например, Claude"
          maxLength={64}
        />
        <Button
          className="outlineBtn"
          disabled={action.isPending}
          type="submit"
        >
          Создать токен
        </Button>
      </form>
      {secret && (
        <label>
          Скопируйте сейчас, токен показывается один раз
          <input readOnly onFocus={(e) => e.target.select()} value={secret} />
        </label>
      )}
      <Problem error={list.error ?? action.error} />
      {list.data?.map((t) => (
        <div className="row" key={t.id}>
          <span className="grow">{t.name}</span>
          <Button
            className="danger"
            onClick={() => {
              if (confirm("Отозвать токен?")) action.mutate({ id: t.id });
            }}
          >
            Отозвать
          </Button>
        </div>
      ))}
    </section>
  );
}
