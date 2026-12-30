import { useRef, type TouchEvent } from "react";

type Gesture = { x: number; y: number; scroll: number; distance: number };
type Touch = TouchEvent<HTMLDivElement>;

export function useSwipeDismiss(dismiss: () => void) {
  const gesture = useRef<Gesture | null>(null);

  function reset({ currentTarget: panel }: Touch) {
    if (gesture.current?.distance && !panel.dataset.leaving) {
      const from = panel.style.transform;
      panel.style.removeProperty("transform");
      if (from && !matchMedia("(prefers-reduced-motion: reduce)").matches)
        panel.animate([{ transform: from }, { transform: "none" }], {
          duration: 160,
          easing: "ease-out",
        });
    }
    gesture.current = null;
  }

  return {
    onTouchStart(e: Touch) {
      reset(e);
      const panel = e.currentTarget;
      const target = e.target as Element;
      const point = e.touches[0];
      if (
        !point ||
        e.touches.length !== 1 ||
        !matchMedia("(max-width: 600px)").matches ||
        point.clientX < 20 ||
        panel.dataset.leaving ||
        !panel.contains(target) ||
        target.closest(
          "input, textarea, select, button, a, [contenteditable]",
        ) ||
        window.getSelection()?.isCollapsed === false
      )
        return;
      gesture.current = {
        x: point.clientX,
        y: point.clientY,
        scroll: panel.scrollTop,
        distance: 0,
      };
    },
    onTouchMove(e: Touch) {
      const start = gesture.current;
      if (!start) return;
      const panel = e.currentTarget;
      const point = e.touches[0];
      if (!point || e.touches.length !== 1 || panel.scrollTop !== start.scroll)
        return reset(e);
      const dx = point.clientX - start.x;
      const dy = Math.abs(point.clientY - start.y);
      if (!start.distance && Math.max(Math.abs(dx), dy) < 10) return;
      if (dx <= dy * 1.4) return reset(e);
      start.distance = dx;
      if (!matchMedia("(prefers-reduced-motion: reduce)").matches)
        panel.style.transform = "translateX(" + dx + "px)";
    },
    onTouchEnd(e: Touch) {
      const start = gesture.current;
      if (
        start &&
        start.distance >= Math.min(120, e.currentTarget.clientWidth * 0.28)
      )
        dismiss();
      reset(e);
    },
    onTouchCancel: reset,
  };
}
