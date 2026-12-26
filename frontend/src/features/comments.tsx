import { useMutation, useQuery } from "@tanstack/react-query";
import { api, cache } from "../shared/api";
import { Button, Problem } from "../shared/ui";
import { useState, useRef, useEffect } from "react";
export function Comments({ tid }: { tid: string }) {
  const key = ["comments", tid];
  const params = { path: { tid } };
  const [message, set] = useState("");
  const thread = useRef<HTMLDivElement>(null);
  const { data: items = [], error } = useQuery({
    queryKey: key,
    queryFn: async () =>
      (await api.GET("/api/v1/tasks/{tid}/comments", { params })).data ?? [],
  });
  useEffect(() => {
    const box = thread.current;
    if (box) box.scrollTop = box.scrollHeight;
  }, [items.length]);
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
          <article key={c.id}>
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
      <form
        className="row"
        onSubmit={(e) => {
          e.preventDefault();
          if (!post.isPending && message.trim()) post.mutate();
        }}
      >
        <input
          aria-label="Комментарий"
          placeholder="Написать комментарий"
          value={message}
          onChange={(e) => set(e.target.value)}
          maxLength={4000}
          disabled={post.isPending}
        />
        <Button
          className="primary"
          type="submit"
          disabled={!message.trim() || post.isPending}
        >
          Отправить
        </Button>
      </form>
    </section>
  );
}
