import * as Dialog from "@radix-ui/react-dialog";
import { useRef, useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { Paperclip, Download, X, Trash2 } from "lucide-react";
import { api, cache, type Model } from "../shared/api";
import { Loading, Button, Problem } from "../shared/ui";

const maxMB = import.meta.env.MODE === "vercel" ? 4 : 25;
const path = "/api/v1/tasks/{tid}/attachments";
function size(n: number) {
  return n < 1024 * 1024
    ? Math.ceil(n / 1024) + " КБ"
    : (n / 1024 / 1024).toLocaleString("ru", { maximumFractionDigits: 1 }) +
        " МБ";
}

export async function upload(tid: string, file: File) {
  const body = new FormData();
  body.append("file", file);
  await api.POST(path, {
    params: { path: { tid } },
    body: { file: file.name },
    bodySerializer: () => body,
  });
}

export function FilePicker({
  pick,
  busy,
}: {
  pick: (files: File[]) => void;
  busy: boolean;
}) {
  const ref = useRef<HTMLInputElement>(null);
  const [error, setError] = useState("");
  const [over, setOver] = useState(false);
  function select(list: FileList) {
    const files = Array.from(list);
    if (
      files.some(
        (f) =>
          !f.size ||
          f.size > maxMB * 1024 * 1024 ||
          Array.from(f.name).length > 240,
      )
    ) {
      setError(
        `Выберите непустые файлы до ${maxMB} МБ с именами до 240 символов.`,
      );
      return;
    }
    setError("");
    if (!busy && files.length) pick(files);
  }
  return (
    <div className="grid gap-1">
      <input
        ref={ref}
        hidden
        type="file"
        multiple
        aria-label="Выберите файлы"
        onChange={(e) => {
          if (e.target.files) select(e.target.files);
          e.target.value = "";
        }}
      />
      <Button
        className="file-picker"
        disabled={busy}
        data-over={over}
        onClick={() => ref.current?.click()}
        onDragOver={(e) => {
          e.preventDefault();
          setOver(true);
        }}
        onDragLeave={() => setOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setOver(false);
          select(e.dataTransfer.files);
        }}
      >
        <Paperclip />
        {busy ? (
          <Loading fallback="Прикрепить файлы" label="Загружаем файлы" />
        ) : (
          "Прикрепить файлы"
        )}
        <small>до {maxMB} МБ каждый</small>
      </Button>
      {error && <small role="alert">{error}</small>}
    </div>
  );
}

export function PendingFiles({
  files,
  change,
  busy,
}: {
  files: File[];
  change: (f: File[]) => void;
  busy: boolean;
}) {
  return (
    <div className="grid gap-2">
      <FilePicker pick={(more) => change([...files, ...more])} busy={busy} />
      {files.map((f, i) => (
        <div className="row" key={i}>
          <span className="truncate grow">{f.name}</span>
          <small className="shrink-0">{size(f.size)}</small>
          <Button
            disabled={busy}
            aria-label={"Убрать " + f.name}
            onClick={() => change(files.filter((_, n) => n !== i))}
          >
            <X />
          </Button>
        </div>
      ))}
    </div>
  );
}

export function Attachments({ task }: { task: Model["Task"] }) {
  const tid = task.id;
  const uid = cache.getQueryData<Model["User"]>(["me"])?.id;
  const queryKey = ["task", tid, "attachments"];
  const { data = [], error } = useQuery({
    queryKey,
    queryFn: async () =>
      (await api.GET(path, { params: { path: { tid } } })).data!,
  });
  const refresh = () =>
    Promise.all([
      cache.invalidateQueries({ queryKey: ["task", tid] }),
      cache.invalidateQueries({ queryKey: ["board"] }),
      cache.invalidateQueries({ queryKey: ["mine"] }),
    ]);
  const add = useMutation({
    mutationFn: async (files: File[]) => {
      for (const f of files) {
        try {
          await upload(tid, f);
        } catch {
          throw new Error(
            "Не удалось загрузить «" + f.name + "». Загрузка остановлена.",
          );
        }
      }
    },
    onSettled: refresh,
  });
  const remove = useMutation({
    mutationFn: async (fid: string) => {
      await api.DELETE("/api/v1/tasks/{tid}/attachments/{fid}", {
        params: { path: { tid, fid } },
      });
    },
    onSettled: refresh,
  });
  return (
    <section className="grid gap-2">
      <strong>Вложения{data.length ? " · " + data.length : ""}</strong>
      {data.map((f) => (
        <div key={f.id} className="row">
          <AttachmentLink
            file={f}
            url={"/api/v1/tasks/" + tid + "/attachments/" + f.id}
          />
          <small className="shrink-0">{size(f.size)}</small>
          {(uid === task.creator_id || uid === f.uploader) && (
            <Button
              disabled={remove.isPending}
              aria-label={"Удалить " + f.name}
              onClick={() => {
                if (
                  confirm("Удалить файл «" + f.name + "» для всех участников?")
                )
                  remove.mutate(f.id);
              }}
            >
              <Trash2 />
            </Button>
          )}
        </div>
      ))}
      <FilePicker pick={(files) => add.mutate(files)} busy={add.isPending} />
      <Problem error={error ?? add.error ?? remove.error} />
    </section>
  );
}

function AttachmentLink({
  file,
  url,
}: {
  file: Model["Attachment"];
  url: string;
}) {
  const [failed, setFailed] = useState(false);
  const [unavailable, setUnavailable] = useState(false);
  const preview = url + "/preview";
  if (
    failed ||
    !/[.](png|apng|jpe?g|jfif|gif|webp|bmp|avif)$/i.test(file.name)
  ) {
    return (
      <a
        className="row grow min-w-0 text-ocean"
        href={url}
        download={file.name}
        title={file.name}
      >
        <Download className="shrink-0" />
        <span className="truncate">{file.name}</span>
      </a>
    );
  }
  return (
    <>
      <Dialog.Root>
        <Dialog.Trigger
          className="row min-w-0 grow text-ocean cursor-zoom-in"
          aria-label={"Посмотреть " + file.name}
          title={file.name}
        >
          <img
            src={preview + "?thumbnail=true"}
            alt=""
            loading="lazy"
            className="size-14 object-cover rounded-lg shrink-0 bg-mist"
            onError={() => setFailed(true)}
          />
          <span className="truncate">{file.name}</span>
        </Dialog.Trigger>
        <Dialog.Portal>
          <Dialog.Overlay className="dialog-dim fixed inset-0 z-40 bg-slate-950/85" />
          <Dialog.Content
            className="picture-viewer"
            aria-describedby={undefined}
          >
            <div className="row">
              <Dialog.Title className="truncate grow" title={file.name}>
                {file.name}
              </Dialog.Title>
              <a
                href={url}
                download={file.name}
                className="btn"
                aria-label="Скачать оригинал"
                title="Скачать оригинал"
              >
                <Download />
              </a>
              <Dialog.Close className="btn" aria-label="Закрыть просмотр">
                <X />
              </Dialog.Close>
            </div>
            {unavailable ? (
              <p role="alert">
                Предпросмотр недоступен. Попробуйте скачать оригинал.
              </p>
            ) : (
              <img
                src={preview}
                alt={file.name}
                onError={() => setUnavailable(true)}
              />
            )}
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
      <a
        href={url}
        className="btn text-ocean"
        download={file.name}
        aria-label={"Скачать " + file.name}
        title="Скачать оригинал"
      >
        <Download />
      </a>
    </>
  );
}
