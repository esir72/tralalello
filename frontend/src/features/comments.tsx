import { SendHorizontal } from "lucide-react";
import { useSearchParams } from "react-router-dom";
import { usePeople } from "./properties";
import type { Model } from "../shared/api";
import { useMutation, useQuery } from "@tanstack/react-query";
import { api, cache } from "../shared/api";
import { Button, Problem } from "../shared/ui";
import { useState, useRef, useEffect } from "react";
export function Comments({
  task,
  input,
}: {
  task: Model["Task"];
  input: React.RefObject<HTMLInputElement | null>;
}) {
  const tid = task.id;
  const [paramsURL] = useSearchParams();
  const target = paramsURL.get("comment");
  const people = Array.from(usePeople({ task }).values());
  const [message, set] = useState("");
  const tail = message.match(/(?:^|\s)@([^@]*)$/)?.[1]?.toLowerCase();
  const suggestions =
    tail === undefined
      ? []
      : people.filter((name) => name.toLowerCase().startsWith(tail));
  const jumped = useRef<string | null>(null);

  const key = ["comments", tid];
  const params = { path: { tid } };

  const thread = useRef<HTMLDivElement>(null);
  const { data: items = [], error } = useQuery({
    queryKey: key,
    queryFn: async () =>
      (await api.GET("/api/v1/tasks/{tid}/comments", { params })).data ?? [],
  });
  useEffect(() => {
    const box = thread.current;
    const article = box?.querySelector("[data-target=true]");
    if (article && jumped.current !== target) {
      jumped.current = target;
      article.scrollIntoView({ block: "center" });
    } else if (box) box.scrollTop = box.scrollHeight;
  }, [items.length, target]);
  const post = useMutation({
    mutationFn: async () => {
      await api.POST("/api/v1/tasks/{tid}/comments", {
        params,
        body: { message },
      });
      set("");
      await cache.invalidateQueries({ queryKey: key });
    },
  });
  return (
    <section className="stack border-t border-line pt-4">
      <h2>Обсуждение</h2>
      <small>Комментарии видны участникам всех досок с этой задачей.</small>
      <div
        ref={thread}
        role="log"
        className="grid gap-3 max-h-64 overflow-auto"
      >
        {items.map((c) => (
          <article key={c.id} data-target={c.id === target}>
            <strong>{c.name}</strong>{" "}
            <small>
              {new Date(c.created).toLocaleString("ru", {
                dateStyle: "short",
                timeStyle: "short",
              })}
            </small>
            <p className="whitespace-pre-wrap">{c.message}</p>
          </article>
        ))}
      </div>
      <Problem error={error ?? post.error} />
      {suggestions.length > 0 && (
        <div className="flex flex-wrap gap-1 max-h-32 overflow-auto">
          {suggestions.map((name, i) => {
            const ambiguous =
              people.filter((n) => n.toLowerCase() === name.toLowerCase())
                .length > 1;
            return (
              <Button
                key={i}
                disabled={ambiguous}
                className="bg-mist text-ocean"
                onClick={() => {
                  set(
                    message.slice(0, message.lastIndexOf("@")) +
                      "@" +
                      name +
                      " ",
                  );
                  input.current?.focus();
                }}
              >
                @{name}
                {ambiguous && " · имя повторяется"}
              </Button>
            );
          })}
        </div>
      )}
      <form
        className="row"
        onSubmit={(e) => {
          e.preventDefault();
          if (!post.isPending && message.trim()) post.mutate();
        }}
      >
        <input
          aria-label="Комментарий"
          ref={input}
          placeholder="Комментарий или @имя"
          value={message}
          onChange={(e) => set(e.target.value)}
          maxLength={4000}
          disabled={post.isPending}
        />
        <Button
          className="primary send-comment"
          aria-label="Отправить"
          type="submit"
          disabled={!message.trim() || post.isPending}
        >
          <SendHorizontal aria-hidden="true" />
          <span>Отправить</span>
        </Button>
      </form>
    </section>
  );
}
