import { useRef, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Link2, Copy, Check } from "lucide-react";
import { api, cache } from "../shared/api";
import { Button, Problem } from "../shared/ui";

export function InviteLinks({ bid }: { bid: string }) {
  const params = { path: { bid } };
  const queryKey = ["board", bid, "invite-links"];
  const { data: links = [], error } = useQuery({
    queryKey,
    queryFn: async () =>
      (await api.GET("/api/v1/boards/{bid}/invite-links", { params })).data!,
  });
  const [urls, setUrls] = useState<Record<string, string>>({});
  const refresh = () => cache.invalidateQueries({ queryKey });
  const create = useMutation({
    gcTime: 0,
    mutationFn: async () => {
      const { link, code } = (
        await api.POST("/api/v1/boards/{bid}/invite-links", { params })
      ).data!;
      setUrls((old) => ({
        ...old,
        [link.id]: location.origin + "/invite#" + code,
      }));
    },
    onSuccess: refresh,
  });
  const revoke = useMutation({
    mutationFn: async (lid: string) => {
      await api.DELETE("/api/v1/boards/{bid}/invite-links/{lid}", {
        params: { path: { bid, lid } },
      });
    },
    onSuccess: refresh,
  });
  return (
    <section className="grid gap-3 border-y border-line py-4">
      <div className="row flex-wrap justify-between">
        <strong>Приглашение по ссылке</strong>
        <Button
          className="outlineBtn"
          disabled={create.isPending}
          onClick={() => create.mutate()}
        >
          <Link2 />
          Создать ссылку
        </Button>
      </div>
      <small>
        Одна ссылка для одного человека. Действует 7 дней. Скопируйте её до
        закрытия окна.
      </small>
      {links.map((link) => (
        <div key={link.id} className="grid gap-1 rounded-xl bg-mist px-3 py-2">
          <div className="row justify-between">
            <small>
              № {link.id.slice(0, 6)} · до{" "}
              {new Date(link.expires).toLocaleString("ru", {
                day: "numeric",
                month: "short",
                hour: "2-digit",
                minute: "2-digit",
              })}
            </small>
            <Button
              className="danger"
              disabled={revoke.isPending}
              onClick={() => revoke.mutate(link.id)}
            >
              Отозвать
            </Button>
          </div>
          {urls[link.id] && <CopyLink url={urls[link.id]!} />}
        </div>
      ))}
      <Problem error={error ?? create.error ?? revoke.error} />
    </section>
  );
}

function CopyLink({ url }: { url: string }) {
  const input = useRef<HTMLInputElement>(null);
  const [status, set] = useState("");
  async function copy() {
    try {
      await navigator.clipboard.writeText(url);
      set("Скопировано");
    } catch {
      input.current?.focus();
      input.current?.select();
      set("Скопируйте выделенную ссылку вручную");
    }
  }
  return (
    <div className="grid gap-1">
      <div className="row">
        <input
          aria-label="Ссылка-приглашение"
          ref={input}
          value={url}
          readOnly
          onFocus={(e) => e.target.select()}
        />
        <Button
          className="primary shrink-0"
          aria-label="Скопировать приглашение"
          title="Скопировать приглашение"
          onClick={copy}
        >
          {status === "Скопировано" ? <Check /> : <Copy />}
        </Button>
      </div>
      {status && <small role="status">{status}</small>}
    </div>
  );
}
