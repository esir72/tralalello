import { useEffect, useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { useNavigate, Link } from "react-router-dom";
import { api, cache, type Model } from "../shared/api";
import { Loading, Brand, Button, Problem } from "../shared/ui";

export function Invitation({
  code,
  user,
}: {
  code: string;
  user: Model["User"];
}) {
  const navigate = useNavigate();
  const [preview, set] = useState<Model["Invitation"]>();
  const [error, fail] = useState<unknown>();
  useEffect(() => {
    const controller = new AbortController();
    api
      .POST("/api/v1/invites/preview", {
        body: { code },
        signal: controller.signal,
      })
      .then((r) => set(r.data))
      .catch((e) => {
        if (!controller.signal.aborted) fail(e);
      });
    return () => controller.abort();
  }, [code]);
  const accept = useMutation({
    mutationFn: async () =>
      (await api.POST("/api/v1/invites/accept", { body: { code } })).data!,
    onSuccess: async (bid) => {
      await cache.invalidateQueries({ queryKey: ["boards"] });
      navigate("/boards/" + bid, { replace: true });
    },
  });
  return (
    <main className="grid min-h-dvh place-items-center bg-mist p-4">
      <section className="stack w-full max-w-md rounded-2xl bg-white p-6 shadow-sm">
        <Brand />
        <small>Приглашение на доску</small>
        {preview ? (
          <>
            <h1>{preview.title}</h1>
            <p>
              {preview.member
                ? "Вы уже участвуете в этой доске."
                : "Вы сможете работать с задачами и колонками доски и оставлять комментарии."}
            </p>
            <small>Ваш аккаунт · {user.email}</small>
            {!accept.error && (
              <Button
                className="primary"
                disabled={accept.isPending}
                onClick={() => accept.mutate()}
              >
                {preview.member ? "Открыть доску" : "Присоединиться"}
              </Button>
            )}
          </>
        ) : (
          !error && <Loading label="Проверяем приглашение" />
        )}
        <Problem error={error ?? accept.error} />
        <Link className="btn text-ocean" replace to="/boards">
          К моим доскам
        </Link>
      </section>
    </main>
  );
}
