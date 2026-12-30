import { byPriority, priorityProps } from "../features/priority";
import { queryOptions, useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { api, type Model } from "../shared/api";
import { Labels } from "../features/labels";
import { Meta } from "../features/properties";
import { Loading, Problem } from "../shared/ui";
export const mineQuery = queryOptions({
  queryKey: ["mine"],
  queryFn: async () => (await api.GET("/api/v1/my-tasks")).data ?? [],
  staleTime: 15000,
  select: byPriority,
});

export function Mine({ boards }: { boards: Model["Board"][] }) {
  const { data: items = [], isPending, error } = useQuery(mineQuery);
  const names = new Map(boards.map((b) => [b.id, b.title]));
  return (
    <section className="inbox">
      <h1 className="mb-6">Мои задачи</h1>
      <Problem error={error} />
      {isPending ? (
        <Loading kind="list" label="Загружаем ваши задачи" />
      ) : !items.length && !error ? (
        <div className="empty">Вам пока не назначили задач.</div>
      ) : (
        items.map((t) => (
          <article
            key={t.id}
            className="grid gap-3 py-4 border-b border-line"
            {...priorityProps(t.priority)}
          >
            <div className="row flex-wrap">
              <small>#{t.number}</small>
              <Labels task={t} />
              <Meta task={t} />
            </div>
            <Link
              className="font-semibold hover:underline"
              to={
                (t.placements.length
                  ? "/boards/" + t.placements[0]!.board_id
                  : "/inbox") +
                "?task=" +
                t.id
              }
            >
              {t.title}
            </Link>
            <div className="row flex-wrap">
              {t.placements.map((p) => (
                <Link
                  className="text-ocean underline"
                  key={p.id}
                  to={"/boards/" + p.board_id + "?task=" + t.id}
                >
                  {names.get(p.board_id)}
                </Link>
              ))}
            </div>
          </article>
        ))
      )}
    </section>
  );
}
