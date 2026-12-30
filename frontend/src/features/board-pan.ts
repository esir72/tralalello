// React ref callback. Listen on the board so the toolbar and gaps work too.
export function boardPan(board: HTMLElement) {
  let stop: (() => void) | undefined;

  function start(event: PointerEvent) {
    if (
      event.pointerType !== "mouse" ||
      event.button !== 1 ||
      event.buttons !== 4
    )
      return;
    const lanes = board.querySelector<HTMLElement>(".lanes, .g-scroll");
    if (!lanes || lanes.scrollWidth <= lanes.clientWidth) return;

    // Cancel browser autoscroll and the mouse sensor used for sorting cards.
    event.preventDefault();
    stop?.();
    const { pointerId, clientX } = event;
    const initial = lanes.scrollLeft;
    const controller = new AbortController();
    const options = { signal: controller.signal };
    board.setPointerCapture(pointerId);
    board.dataset.panning = "";

    function finish() {
      controller.abort();
      delete board.dataset.panning;
      if (board.hasPointerCapture(pointerId))
        board.releasePointerCapture(pointerId);
      stop = undefined;
    }

    const move = (e: PointerEvent) => {
      if (e.pointerId !== pointerId) return;
      if (!(e.buttons & 4)) return finish();
      lanes.scrollLeft = initial + clientX - e.clientX;
    };

    stop = finish;
    board.addEventListener("pointermove", move, options);
    board.addEventListener("lostpointercapture", finish, options);
    board.addEventListener("pointerup", finish, options);
    board.addEventListener("pointercancel", finish, options);
    window.addEventListener("blur", finish, options);
  }

  board.addEventListener("pointerdown", start, true);
  return () => {
    stop?.();
    board.removeEventListener("pointerdown", start, true);
  };
}
