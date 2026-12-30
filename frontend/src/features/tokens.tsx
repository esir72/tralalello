import { Check, Copy } from "lucide-react";
import template from "./mcp-prompt.txt?raw";
import { useEffect, useRef, useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { api, cache } from "../shared/api";
import { Button, Field, Problem } from "../shared/ui";

function McpPrompt() {
  const prompt = template
    .trim()
    .replace("{MCP_URL}", window.location.origin + "/mcp");
  const [status, setStatus] = useState<"idle" | "copied" | "manual">("idle");
  const details = useRef<HTMLDetailsElement>(null);
  const preview = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    if (status !== "copied") return;
    const timer = window.setTimeout(() => setStatus("idle"), 2500);
    return () => window.clearTimeout(timer);
  }, [status]);

  async function copyPrompt() {
    try {
      await navigator.clipboard.writeText(prompt);
      setStatus("copied");
    } catch {
      if (details.current) details.current.open = true;
      preview.current?.focus();
      preview.current?.select();
      setStatus("manual");
    }
  }

  return (
    <section className="grid min-w-0 gap-2 rounded-xl bg-mist p-3">
      <h3 className="font-semibold">Подключить ИИ через MCP</h3>
      <small>
        Вставьте промпт в чат с агентом. Токен вводите только в защищённом поле
        клиента.
      </small>
      <Button className="outlineBtn" onClick={copyPrompt} aria-live="polite">
        {status === "copied" ? <Check /> : <Copy />}
        {status === "copied" ? "Промпт скопирован" : "Скопировать промпт"}
      </Button>
      <details ref={details} className="min-w-0 text-sm">
        <summary className="cursor-pointer text-ocean">Текст промпта</summary>
        <textarea
          ref={preview}
          className="mt-2"
          aria-label="Промпт для подключения MCP"
          value={prompt}
          readOnly
          rows={6}
        />
      </details>
      {status === "manual" && (
        <small role="status">Скопируйте выделенный текст вручную.</small>
      )}
    </section>
  );
}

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
      <McpPrompt />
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
