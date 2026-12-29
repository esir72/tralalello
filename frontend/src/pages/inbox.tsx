import { byPriority, priorityProps } from "../features/priority";
import { useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { Link, NavLink, useSearchParams } from "react-router-dom";
import { Inbox as Tray, ArrowUpRight, Plus } from "lucide-react";
import { api, cache } from "../shared/api";
import { Loading, Problem, Button } from "../shared/ui";
import { TaskPanel } from "../widgets/task-panel";
function useInbox() {
  return useQuery({
    queryKey: ["inbox"],
    select: byPriority,
    queryFn: async () => (await api.GET("/api/v1/inbox")).data ?? [],
  });
}
export function InboxLink() {
  const { data } = useInbox();
  return (
    <NavLink
      className={({ isActive }) => "navitem row " + (isActive ? "active" : "")}
      to="/inbox"
    >
      <Tray />
      <span className="grow">Входящие</span>
      {!!data?.length && <small>{data.length}</small>}
    </NavLink>
  );
}
export function Inbox() {
  const { data: items = [], isPending, error } = useInbox();
  const [title, set] = useState("");
  const [search, params] = useSearchParams();
  const tid = search.get("task");
  const add = useMutation({
    mutationFn: async (title: string) => {
      const { data } = await api.POST("/api/v1/inbox", { body: { title } });
      set((current) => (current === title ? "" : current));
      if (data) params({ task: data });
      await cache.invalidateQueries({ queryKey: ["inbox"] });
    },
  });
  return (
    <section className="inbox">
      <h1>Входящие</h1>
      <p className="text-muted mt-2">
        Личные задачи без доски. Откройте задачу, чтобы выбрать доску и колонку.
      </p>
      <form
        className="row my-7"
        onSubmit={(e) => {
          e.preventDefault();
          if (title.trim() && !add.isPending) add.mutate(title);
        }}
      >
        <input
          aria-label="Новая задача"
          autoFocus={
            !tid && matchMedia("(min-width: 761px) and (pointer: fine)").matches
          }
          placeholder="Записать задачу…"
          required
          maxLength={250}
          value={title}
          onChange={(e) => set(e.target.value)}
        />
        <Button
          className="primary"
          type="submit"
          disabled={!title.trim() || add.isPending}
          aria-label="Добавить"
        >
          <Plus />
        </Button>
      </form>
      <Problem error={error ?? add.error} />
      {isPending ? (
        <Loading kind="list" label="Загружаем входящие" />
      ) : !items.length && !error ? (
        <div className="empty">
          <Tray />
          <h2>Пока всё разобрано</h2>
        </div>
      ) : (
        items.map((t) => (
          <Link
            className="row inboxitem"
            {...priorityProps(t.priority)}
            key={t.id}
            to={"?task=" + t.id}
          >
            <small>#{t.number}</small>
            <div className="grow">
              <strong>{t.title}</strong>
              {t.description && (
                <p className="line-clamp-2 text-muted">{t.description}</p>
              )}
            </div>
            <ArrowUpRight />
          </Link>
        ))
      )}
      {tid && <TaskPanel tid={tid} close={() => params({})} />}
    </section>
  );
}
