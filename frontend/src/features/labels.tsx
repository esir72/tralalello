import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Check, Plus, X, Palette } from "lucide-react";
import { api, cache, type Model } from "../shared/api";
import { Loading, Button, Problem } from "../shared/ui";

const labelColors = [
  "#579dff",
  "#f5b84b",
  "#45c6df",
  "#e996ba",
  "#55c594",
  "#ff9958",
  "#a58aec",
  "#f27779",
  "#84c85a",
  "#8aacc9",
  "#e47fc6",
];

function labelColor(name: string) {
  let hash = 0;
  for (const char of name.toLowerCase())
    hash = (hash * 29 + char.charCodeAt(0)) >>> 0;
  return labelColors[hash % labelColors.length]!;
}

export function Labels({
  task,
  compact,
  toggle,
}: {
  task: Model["Task"];
  compact?: boolean;
  toggle?: () => void;
}) {
  if (!task.labels.length) return null;
  return (
    <div className={toggle ? "card-labels" : "row flex-wrap"}>
      {task.labels.map((label, i) => {
        const color = taskColor(task, label);
        return toggle ? (
          <button
            type="button"
            className="label-toggle"
            key={i}
            title={label}
            aria-label={
              label +
              " — " +
              (compact ? "показать названия меток" : "скрыть названия меток")
            }
            aria-pressed={!compact}
            onClick={toggle}
          >
            <span
              className={compact ? "label-strip" : "label"}
              style={paint(color)}
            >
              {compact ? null : label}
            </span>
          </button>
        ) : (
          <span className="label" style={paint(color)} key={i}>
            {label}
          </span>
        );
      })}
    </div>
  );
}

function taskColor(task: Model["Task"], name: string) {
  return Object.hasOwn(task.label_colors, name)
    ? task.label_colors[name]!
    : labelColor(name);
}

function paint(color: string) {
  const linear = [1, 3, 5].map((i) => {
    const n = parseInt(color.slice(i, i + 2), 16) / 255;
    return n <= 0.04045 ? n / 12.92 : ((n + 0.055) / 1.055) ** 2.4;
  });
  const luminance =
    linear[0]! * 0.2126 + linear[1]! * 0.7152 + linear[2]! * 0.0722;
  return {
    backgroundColor: color,
    color: luminance > 0.179 ? "#000" : "#fff",
    boxShadow: luminance > 0.8 ? "inset 0 0 0 1px #13365940" : undefined,
  };
}

export function CardLabels({
  task,
  bid,
}: {
  task: Model["Task"];
  bid: string;
}) {
  const key = "expanded-labels:" + bid + ":" + task.id;
  const [expanded, set] = useState(() => localStorage.getItem(key) === "true");
  function toggle() {
    if (expanded) localStorage.removeItem(key);
    else localStorage.setItem(key, "true");
    set(!expanded);
  }
  return <Labels task={task} compact={!expanded} toggle={toggle} />;
}

type Choice = { name: string; color: string };
export function LabelPicker({
  task,
  bid,
}: {
  task?: Model["Task"];
  bid?: string;
}) {
  const [selected, select] = useState<Choice[]>(() =>
    task
      ? task.labels.map((name) => ({ name, color: taskColor(task, name) }))
      : [],
  );
  const [open, show] = useState(false);
  const [query, search] = useState("");
  const [color, choose] = useState(labelColors[0]!);
  const queryKey = ["labels", bid ?? "inbox"];
  const saveLabel = useMutation({
    mutationFn: async (body: Choice) =>
      (await api.POST("/api/v1/labels", { params: { query: { bid } }, body }))
        .data!,
    onSuccess: (labels) => {
      cache.setQueryData(queryKey, labels);
    },
  });
  const { data, error, isPending } = useQuery({
    queryKey,
    enabled: open,
    queryFn: async () =>
      (await api.GET("/api/v1/labels", { params: { query: { bid } } })).data!,
  });
  const catalog = new Map<string, Choice>();
  for (const [name, value] of Object.entries(data ?? {}))
    catalog.set(name.toLowerCase(), { name, color: value ?? labelColor(name) });
  if (saveLabel.isPending) {
    const item = saveLabel.variables;
    catalog.set(item.name.toLowerCase(), item);
  }
  for (const item of selected) catalog.set(item.name.toLowerCase(), item);
  const name = query.trim();
  const term = name.toLowerCase();
  const matches = Array.from(catalog.values()).filter((item) =>
    item.name.toLowerCase().includes(term),
  );
  const canCreate = !!name && !catalog.has(term) && !!data && !error;
  const full = selected.length >= 8;
  function toggle(item: Choice) {
    if (selected.some((s) => s.name === item.name))
      select(selected.filter((s) => s.name !== item.name));
    else if (!full) select([...selected, item]);
  }
  function create() {
    if (canCreate && !full && !saveLabel.isPending) {
      saveLabel.mutate({ name, color });
      toggle({ name, color });
      search("");
      show(false);
    }
  }
  return (
    <div className="grid gap-2 min-w-0">
      <input type="hidden" name="labels" value={JSON.stringify(selected)} />
      <div className="row justify-between">
        <span className="font-medium">Метки</span>
        <Button
          className="text-ocean"
          aria-expanded={open}
          onClick={() => {
            show(!open);
            search("");
          }}
        >
          {open ? (
            "Готово"
          ) : (
            <>
              <Plus />
              Выбрать метки
            </>
          )}
        </Button>
      </div>
      {saveLabel.isError && (
        <div role="alert">
          Не удалось сохранить метку в списке.{" "}
          <Button onClick={() => saveLabel.mutate(saveLabel.variables)}>
            Повторить
          </Button>
        </div>
      )}
      {selected.length > 0 && (
        <div className="flex flex-wrap gap-1">
          {selected.map((item) => (
            <button
              type="button"
              className="label inline-flex items-center gap-1 cursor-pointer"
              key={item.name}
              style={paint(item.color)}
              aria-label={"Снять метку " + item.name}
              onClick={() => toggle(item)}
            >
              <span>{item.name}</span>
              <X />
            </button>
          ))}
        </div>
      )}
      {open && (
        <div className="label-picker grid gap-2 rounded-xl border border-line p-3 min-w-0">
          <input
            autoFocus
            aria-label="Поиск или создание метки"
            placeholder="Найти или создать метку"
            maxLength={40}
            value={query}
            onChange={(e) => search(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Escape") {
                e.preventDefault();
                e.stopPropagation();
                show(false);
              }
              if (e.key === "Enter") {
                e.preventDefault();
                const exact = catalog.get(term);
                if (exact) toggle(exact);
                else create();
              }
            }}
          />
          <Problem error={error} />
          {isPending ? (
            <Loading label="Загружаем метки" />
          ) : matches.length > 0 ? (
            <div className="label-options flex min-w-0 flex-wrap items-start gap-2 overflow-y-auto max-h-44 p-1">
              {matches.map((item) => {
                const active = selected.some((s) => s.name === item.name);
                return (
                  <button
                    type="button"
                    key={item.name}
                    className="label label-option items-center gap-1 text-left"
                    style={paint(item.color)}
                    aria-pressed={active}
                    disabled={full && !active}
                    onClick={() => toggle(item)}
                  >
                    <span className="min-w-0">{item.name}</span>
                    {active ? <Check /> : <Plus />}
                  </button>
                );
              })}
            </div>
          ) : (
            !term && !error && <small>Введите название первой метки.</small>
          )}
          {full ? (
            <small>
              Можно выбрать до 8 меток. Снимите одну, чтобы добавить другую.
            </small>
          ) : (
            canCreate && (
              <>
                <div className="row justify-between">
                  <span>Цвет</span>
                  <span className="label truncate" style={paint(color)}>
                    {name}
                  </span>
                </div>
                <div className="swatches">
                  {labelColors.map((c) => (
                    <button
                      type="button"
                      key={c}
                      aria-label={"Цвет " + c}
                      aria-pressed={c === color}
                      style={paint(c)}
                      onClick={() => choose(c)}
                    >
                      {c === color && <Check />}
                    </button>
                  ))}
                  <label title="Свой цвет">
                    <Palette />
                    <input
                      type="color"
                      aria-label="Свой цвет"
                      value={color}
                      onChange={(e) => choose(e.target.value)}
                    />
                  </label>
                </div>
                <Button
                  className="primary"
                  disabled={saveLabel.isPending}
                  onClick={create}
                >
                  <Plus />
                  Создать метку
                </Button>
              </>
            )
          )}
        </div>
      )}
    </div>
  );
}
