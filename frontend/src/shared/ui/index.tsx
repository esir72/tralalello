import * as D from "@radix-ui/react-dialog";
import * as M from "@radix-ui/react-dropdown-menu";
import { MoreHorizontal, X } from "lucide-react";
import type { ReactNode, ComponentProps } from "react";

export function Brand() {
  return (
    <span className="brand">
      <svg width="30" height="30" viewBox="0 0 32 32" aria-hidden="true">
        <path
          fill="currentColor"
          d="M1 9 16 1l15 8-15 8zM1 16l4-2 11 6 11-6 4 2-15 8zM1 23l4-2 11 6 11-6 4 2-15 8z"
        />
      </svg>
      Слой
    </span>
  );
}
export function Button({ className = "", ...props }: ComponentProps<"button">) {
  return <button type="button" className={"btn " + className} {...props} />;
}
export function Field({
  label,
  ...props
}: ComponentProps<"input"> & { label: string }) {
  return (
    <label>
      {label}
      <input {...props} />
    </label>
  );
}
export function Dialog({
  title,
  close,
  children,
  side = false,
}: {
  title: string;
  close: () => void;
  children: ReactNode;
  side?: boolean;
}) {
  return (
    <D.Root
      open
      onOpenChange={(open) => {
        if (!open) close();
      }}
    >
      <D.Portal>
        <D.Overlay className="veil" />
        <D.Content
          className={side ? "sheet" : "modal"}
          aria-describedby={undefined}
        >
          <div className="row">
            <D.Title className="grow">{title}</D.Title>
            <D.Close asChild>
              <Button aria-label="Закрыть">
                <X />
              </Button>
            </D.Close>
          </div>
          {children}
        </D.Content>
      </D.Portal>
    </D.Root>
  );
}
export function Menu({
  items,
  title = "Действия",
}: {
  items: Record<string, () => void>;
  title?: string;
}) {
  return (
    <M.Root>
      <M.Trigger asChild>
        <Button aria-label={title}>
          <MoreHorizontal />
        </Button>
      </M.Trigger>
      <M.Portal>
        <M.Content align="end" sideOffset={4} className="menu">
          {Object.entries(items).map(([text, action]) => (
            <M.Item key={text} onSelect={action}>
              {text}
            </M.Item>
          ))}
        </M.Content>
      </M.Portal>
    </M.Root>
  );
}
export function Problem({ error }: { error: unknown }) {
  return error ? (
    <p role="alert">
      {error instanceof Error
        ? error.message
        : "Не удалось сохранить изменения"}
    </p>
  ) : null;
}
