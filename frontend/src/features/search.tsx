import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import { Link, useNavigate } from "react-router-dom";
import { Search } from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { api, type Model } from "../shared/api";
import { Loading, Button, Dialog, Problem } from "../shared/ui";
const OpenSearch = createContext<(term: string) => void>(() => {});
export function useOpenSearch() {
  return useContext(OpenSearch);
}

export function taskNumber(term: string) {
  return term
    .trim()
    .match(/^[#№]?\s*([0-9]+)$/)?.[1]
    ?.replace(/^0+(?=\d)/, "");
}

function taskUrl(t: Model["Task"]) {
  return (
    (t.placements[0] ? "/boards/" + t.placements[0].board_id : "/inbox") +
    "?task=" +
    t.id
  );
}

export function SearchProvider({ children }: { children: ReactNode }) {
  const [initial, show] = useState<string | null>(null);
  useEffect(() => {
    function handle(e: KeyboardEvent) {
      if (
        !e.defaultPrevented &&
        (e.ctrlKey || e.metaKey) &&
        e.code === "KeyK"
      ) {
        e.preventDefault();
        show("");
      }
    }
    document.addEventListener("keydown", handle);
    return () => document.removeEventListener("keydown", handle);
  }, []);
  return (
    <OpenSearch.Provider value={show}>
      {children}
      {initial !== null && (
        <Results initial={initial} close={() => show(null)} />
      )}
    </OpenSearch.Provider>
  );
}

export function SearchButton() {
  const show = useOpenSearch();
  return (
    <Button
      data-tour="search"
      className="searchbutton"
      onClick={() => show("")}
    >
      <Search />
      Поиск<small className="ml-auto">Ctrl K</small>
    </Button>
  );
}

function Results({ initial, close }: { initial: string; close: () => void }) {
  const navigate = useNavigate();
  const [term, type] = useState(initial);
  const [q, set] = useState(initial.trim());
  const [submitted, submit] = useState(!!initial);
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
    isFetching,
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
  const waiting = term.trim() !== q || isLoading;
  const numeric = taskNumber(term) !== undefined;
  useEffect(() => {
    if (
      submitted &&
      !waiting &&
      !isFetching &&
      !error &&
      items.length === 1 &&
      items[0]
    ) {
      close();
      navigate(taskUrl(items[0]));
    }
  }, [submitted, waiting, isFetching, error, items, close, navigate]);
  return (
    <Dialog title="Поиск по всем доскам" close={close}>
      <input
        placeholder="№ задачи, название или описание"
        aria-label="Поиск"
        autoFocus
        maxLength={250}
        value={term}
        onChange={(e) => {
          submit(false);
          type(e.target.value);
        }}
        onKeyDown={(e) => {
          if (e.key === "Enter" && numeric) {
            e.preventDefault();
            page(0);
            set(term.trim());
            submit(true);
          }
        }}
      />
      <Problem error={error} />
      {waiting ? (
        <Loading label="Ищем задачи" />
      ) : !items.length ? (
        "Ничего не найдено"
      ) : (
        items.slice(0, 10).map((t) => (
          <Link
            className="row navitem"
            key={t.id}
            onClick={close}
            to={taskUrl(t)}
          >
            <small className="shrink-0 min-w-[4ch] whitespace-nowrap tabular-nums self-start">
              #{t.number}
            </small>
            <span className="min-w-0">{t.title}</span>
          </Link>
        ))
      )}
      {numeric
        ? !waiting &&
          items.length === 1 && <small>Enter — открыть задачу</small>
        : (offset > 0 || items.length > 10) && (
            <div className="row justify-between">
              <Button disabled={!offset} onClick={() => page(offset - 10)}>
                Назад
              </Button>
              <Button
                disabled={items.length < 11}
                onClick={() => page(offset + 10)}
              >
                Далее
              </Button>
            </div>
          )}
    </Dialog>
  );
}
