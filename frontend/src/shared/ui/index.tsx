export { Startup, ConnectionNotice, Loading } from "./loading";
import * as D from "@radix-ui/react-dialog";
import * as M from "@radix-ui/react-dropdown-menu";
import { MoreHorizontal, X } from "lucide-react";
import { useRef, type ReactNode, type ComponentProps } from "react";
import "./motion.css";
import { useSwipeDismiss } from "./swipe-dismiss";

export function Brand({ compact = false }: { compact?: boolean }) {
  return (
    <span className="brand">
      <img src="/shark-128.png" width="40" height="40" alt="" />
      <span className={compact ? "sr-only" : undefined}>Тралалелло</span>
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
export function DialogCancel(props: ComponentProps<"button">) {
  return (
    <D.Close asChild>
      <Button {...props} />
    </D.Close>
  );
}

export function Dialog({
  title,
  close,
  children,
  side = false,
  allowSwipeClose,
  beforeDismiss,
  dismissDisabled = false,
}: {
  title: string;
  close: () => void;
  children: ReactNode;
  side?: boolean;
  beforeDismiss?: (finish: () => void) => void;
  allowSwipeClose?: () => boolean;
  dismissDisabled?: boolean;
}) {
  const panel = useRef<HTMLDivElement>(null);
  const veil = useRef<HTMLDivElement>(null);
  const swipe = useSwipeDismiss(() => {
    if (!dismissDisabled && allowSwipeClose?.()) dismiss();
  });
  // The parent unmounts this dialog on close. Keep it mounted for the exit only.
  function dismiss() {
    if (dismissDisabled || panel.current?.dataset.leaving) return;
    if (beforeDismiss) beforeDismiss(finish);
    else finish();
  }
  function finish() {
    const node = panel.current;
    if (!node || matchMedia("(prefers-reduced-motion: reduce)").matches)
      return close();
    if (node.dataset.leaving) return;
    node.dataset.leaving = "true";
    const timing: KeyframeAnimationOptions = {
      fill: "forwards",
      duration: side ? 235 : 125,
      easing: side ? "cubic-bezier(.32,.08,.28,1)" : "cubic-bezier(.4,0,.8,.5)",
    };
    const transform = side ? "translateX(100%)" : "translateY(6px) scale(.975)";
    // Start from the visible frame even when the entrance is still running.
    const { transform: from, opacity } = getComputedStyle(node);
    const overlay = veil.current;
    if (overlay)
      overlay.animate(
        [{ opacity: getComputedStyle(overlay).opacity }, { opacity: 0 }],
        timing,
      );
    const exit = node.animate(
      [
        { transform: from, opacity },
        { transform, opacity: side ? opacity : 0 },
      ],
      timing,
    );
    // Keep the last frame until React commits the route change.
    const done = () => {
      if (node.isConnected) close();
    };
    void exit.finished.then(done, done);
  }
  return (
    <D.Root
      open
      onOpenChange={(open) => {
        if (!open) dismiss();
      }}
    >
      <D.Portal>
        <D.Overlay ref={veil} className="veil" />
        <D.Content
          {...(allowSwipeClose && swipe)}
          onPointerDownOutside={(event) => {
            // A full-width sheet only exposes its backdrop during motion.
            if (
              allowSwipeClose &&
              panel.current?.offsetWidth === window.innerWidth
            )
              event.preventDefault();
          }}
          ref={panel}
          className={side ? "sheet" : "modal"}
          aria-describedby={undefined}
        >
          <div className="row">
            <D.Title className="grow">{title}</D.Title>
            <D.Close asChild>
              <Button aria-label="Закрыть" disabled={dismissDisabled}>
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
