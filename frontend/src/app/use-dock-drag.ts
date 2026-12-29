import { useRef, type PointerEvent, type MouseEvent } from "react";

type Gesture = {
  id: number;
  start: number;
  left: number;
  width: number;
  items: HTMLElement[];
  preview?: HTMLElement;
};

export function useDockDrag() {
  const gesture = useRef<Gesture | null>(null);
  const suppressClick = useRef(false);

  function start(e: PointerEvent<HTMLElement>) {
    if (!e.isPrimary || e.button !== 0) return;
    suppressClick.current = false;
    const items = Array.from(
      e.currentTarget.querySelectorAll<HTMLElement>(":scope > :is(a,button)"),
    );
    if (!items[0]) return;
    const { left, width } = items[0].getBoundingClientRect();
    gesture.current = { id: e.pointerId, start: e.clientX, left, width, items };
  }

  function move(e: PointerEvent<HTMLElement>) {
    const g = gesture.current;
    if (!g || g.id !== e.pointerId) return;
    const nav = e.currentTarget;
    if (!g.preview) {
      if (Math.abs(e.clientX - g.start) < 6) return;
      nav.setPointerCapture(e.pointerId);
      suppressClick.current = true;
    }
    const position = Math.max(
      0,
      Math.min(g.items.length - 1, (e.clientX - g.left) / g.width - 0.5),
    );
    const target = g.items[Math.round(position)];
    if (!target) return;
    if (target !== g.preview) {
      g.preview?.removeAttribute("data-preview");
      target.setAttribute("data-preview", "");
      g.preview = target;
    }
    nav.style.setProperty("--drag-offset", position * 100 + "%");
  }

  function end(e: PointerEvent<HTMLElement>) {
    const g = gesture.current;
    if (!g || g.id !== e.pointerId) return;
    gesture.current = null;
    if (!g.preview) return;
    g.preview.removeAttribute("data-preview");
    e.currentTarget.style.removeProperty("--drag-offset");
    if (e.type !== "pointerup" || g.preview.matches('[aria-current="page"]'))
      return;
    const { top, bottom } = e.currentTarget.getBoundingClientRect();
    if (e.clientY >= top - 24 && e.clientY <= bottom + 24) g.preview.click();
  }

  return {
    onPointerDown: start,
    onPointerMove: move,
    onPointerUp: end,
    onPointerCancel: end,
    onLostPointerCapture(e: PointerEvent<HTMLElement>) {
      if (e.target === e.currentTarget) end(e);
    },
    onClickCapture(e: MouseEvent) {
      // The browser may synthesize a click on the original tab after release.
      if (suppressClick.current && e.detail > 0) {
        e.preventDefault();
        e.stopPropagation();
      }
    },
  };
}
