import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Search } from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { api } from "../shared/api";
import { Button, Dialog, Problem } from "../shared/ui";
export function SearchButton() {
  const [open, show] = useState(false);
  useEffect(() => {
    function handle(e: KeyboardEvent) {
      if (
        !e.defaultPrevented &&
        (e.ctrlKey || e.metaKey) &&
        e.code === "KeyK"
      ) {
        e.preventDefault();
        show(true);
      }
    }
    document.addEventListener("keydown", handle);
    return () => document.removeEventListener("keydown", handle);
  }, []);
  return (
    <>
      <Button className="searchbutton" onClick={() => show(true)}>
        <Search />
        Поиск<small className="ml-auto">Ctrl K</small>
      </Button>
      {open && <Results close={() => show(false)} />}
    </>
  );
}
function Results({ close }: { close: () => void }) {
  const [term, type] = useState("");
  const [q, set] = useState("");
  const [offset, page] = useState(0);
  useEffect(() => {
    const timer = setTimeout(() => {
      page(0);
      set(term.trim());
    }, 220);
    return () => clearTimeout(timer);
  }, [term]);
  const {
    data: items = [],
    isLoading,
    error,
  } = useQuery({
    queryKey: ["search", q, offset],
    queryFn: async () =>
      (
        await api.GET("/api/v1/tasks", {
          params: { query: { q, offset, limit: 11 } },
        })
      ).data ?? [],
  });
  return (
    <Dialog title="Поиск по задачам" close={close}>
      <input
        placeholder="Название или описание"
        aria-label="Поиск"
        autoFocus
        maxLength={250}
        value={term}
        onChange={(e) => type(e.target.value)}
      />
      <Problem error={error} />
      {isLoading
        ? "Поиск…"
        : !items.length
          ? "Ничего не найдено"
          : items.slice(0, 10).map((t) => (
              <Link
                className="row navitem"
                key={t.id}
                onClick={close}
                to={
                  (t.placements[0]
                    ? "/boards/" + t.placements[0].board_id
                    : "/inbox") +
                  "?task=" +
                  t.id
                }
              >
                <small>#{t.number}</small>
                {t.title}
              </Link>
            ))}
      <div className="row justify-between">
        <Button disabled={!offset} onClick={() => page(offset - 10)}>
          Назад
        </Button>
        <Button disabled={items.length < 11} onClick={() => page(offset + 10)}>
          Далее
        </Button>
      </div>
    </Dialog>
  );
}
