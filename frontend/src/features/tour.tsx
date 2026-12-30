import { useLayoutEffect, useRef, useState, useCallback } from "react";
import { ArrowLeft, ArrowRight, CircleHelp, X } from "lucide-react";
import { useLocation, useNavigate } from "react-router-dom";
import { Button } from "../shared/ui";
import { Practice } from "./tour-practice";
import "./tour.css";

const phone = () => matchMedia("(max-width:760px)").matches;
const boardPath = /^\/boards\/[^/]+$/;
const homePath = /^\/(boards\/?)?$/;
type Step = {
  title: string;
  text: string;
  action?: string;
  target: string;
  practice?: "drag" | "swipe" | "hold" | "done";
};
type Spot = {
  node: HTMLElement;
  x: number;
  y: number;
  width: number;
  height: number;
};

function visible(name: string) {
  const elements = Array.from(
    document.querySelectorAll<HTMLElement>(`[data-tour="${name}"]`),
  );
  return (
    elements.find((el) => {
      const r = el.getBoundingClientRect();
      return (
        r.width &&
        r.height &&
        r.left >= 0 &&
        r.left < innerWidth - 24 &&
        r.bottom > 0 &&
        r.top < innerHeight - 24
      );
    }) ?? elements.find((el) => el.getClientRects().length)
  );
}

function steps(mobile: boolean, home: boolean): Step[] {
  const empty = !visible("board");
  const task = visible("task");
  const add = visible("add");
  const guide: Step[] = [
    empty
      ? {
          target: "create-board",
          title: "Создайте первую доску",
          text: "Доска — место для задач одного проекта. Дайте ей название и выберите цвет. Четыре колонки появятся сами.",
          action: "Создать доску",
        }
      : {
          target: "board",
          title: "Начнём с доски",
          text: "На каждой доске свой проект и свои этапы работы. Откройте любую доску — покажу, как вести на ней задачи.",
          action: "Открыть доску",
        },
    {
      target: add ? "add" : "column",
      title: add ? "Добавьте задачу" : "Добавьте колонку",
      text: add
        ? "Плюс в заголовке создаёт задачу сразу в этой колонке. Попробуйте открыть форму. Её можно закрыть без сохранения."
        : "Сначала создайте этап работы. Позже вы сможете изменить его название и порядок.",
      action: "Открыть форму",
    },
    ...(mobile
      ? ([
          {
            target: "practice-swipe",
            practice: "swipe",
            title: "Смахните карточку",
            text: "Смахните от края к центру и нажмите «Перенести». Свайп через всю карточку перенесёт её сразу. Из центра листайте колонки.",
          },
          {
            target: "practice-hold",
            practice: "hold",
            title: "Удерживайте карточку",
            text: "Зажмите карточку и ведите палец к другой колонке. Отпустите на кружке или нажмите на него после зажатия.",
          },
          {
            target: "practice-done",
            practice: "done",
            title: "Повторим жесты?",
            text: "Попробуйте ещё раз или вернитесь к своей доске. Учебная карточка исчезнет, ваши задачи останутся на месте.",
          },
        ] satisfies Step[])
      : task
        ? [
            {
              target: "task",
              title: "Всё о задаче",
              text: "Откройте карточку, чтобы задать срок, обсудить задачу или добавить её на другую доску.",
              action: "Открыть задачу",
            },
          ]
        : []),
    ...(!mobile
      ? ([
          {
            target: "practice-drag",
            practice: "drag",
            title: "Перетащите карточку",
            text: "Зажмите учебную карточку левой кнопкой мыши, перенесите в «В работе» и отпустите. Ваши задачи останутся на месте.",
          },
        ] satisfies Step[])
      : []),
    ...(mobile && visible("switch")?.matches(":enabled")
      ? [
          {
            target: "switch",
            title: "Смените колонку",
            text: "Стрелки листают этапы по одному. Нажмите на название колонки, чтобы сразу выбрать нужную.",
            action: "Следующая колонка",
          },
        ]
      : []),
    {
      target: "list",
      title: "Те же задачи списком",
      text: "Переключите вид, чтобы просмотреть задачи всех колонок подряд. Менять этап можно прямо в строке задачи.",
      action: "Показать список",
    },
    {
      target: "backlog",
      title: "Куда складывать идеи",
      text: "Здесь хранятся идеи проекта. Перенос в бэклог снимает срок на всех досках. Для личных задач без доски есть «Входящие».",
      action: "Открыть бэклог",
    },
    {
      target: "kanban",
      title: "Вернитесь на доску",
      text: "Здесь видны запланированные задачи. В карточке из бэклога можно выбрать колонку, приоритет и новый срок.",
      action: "Вернуться на доску",
    },
    {
      target: "search",
      title: "Найдите любую задачу",
      text:
        (mobile ? "Лупа в нижнем меню" : "Поиск или Ctrl + K") +
        " ищет по всем доскам. Введите название или номер задачи. Повторить тур можно в меню «Обучение».",
      action: "Попробовать поиск",
    },
  ];
  return home ? guide.slice(0, 1) : guide.slice(1);
}

// A registration is a one-time event. Keep it through the invitation screen,
// but never restore it on reload, login or another device.
let registeredUser: string | null = null;

export function offerTourAfterSignup(user: string) {
  registeredUser = user;
}

export function useTour(user: string) {
  const navigate = useNavigate();
  const { pathname, search } = useLocation();
  const home = homePath.test(pathname);
  const [attempt, restart] = useState(0);
  const [active, run] = useState(
    () =>
      registeredUser === user && !search && (home || boardPath.test(pathname)),
  );
  useLayoutEffect(() => {
    registeredUser = null;
  }, [user]);
  const finish = useCallback(() => run(false), []);
  function replay() {
    navigate(boardPath.test(pathname) ? pathname : "/boards");
    restart((n) => n + 1);
    run(true);
  }
  return {
    launcher: (
      <Button className="tour-launch" onClick={replay}>
        <CircleHelp />
        Обучение
      </Button>
    ),
    guide:
      active && (home || boardPath.test(pathname)) ? (
        <Coach key={pathname + attempt} home={home} finish={finish} />
      ) : null,
  };
}

function Coach({ home, finish }: { home: boolean; finish: () => void }) {
  const [plan, setPlan] = useState<Step[]>([]);
  const [index, go] = useState(0);
  const [spot, point] = useState<Spot>();
  const tip = useRef<HTMLDivElement>(null);
  const navigate = useNavigate();
  const current = plan[index];
  function back() {
    const previous = plan[index - 1];
    if (
      previous &&
      ["switch", "task", "stage", "add", "column"].includes(previous.target) &&
      !visible(previous.target)
    )
      navigate(window.location.pathname, { replace: true });
    go(index - 1);
  }
  const last = index === plan.length - 1;
  const next = useCallback(() => {
    if (last) finish();
    else go(index + 1);
  }, [index, last, finish]);

  useLayoutEffect(() => {
    if (current?.practice) return;
    // Wait for real board data and yield to any editor opened by a step.
    let frame = 0;
    let previous: HTMLElement | undefined;
    const schedule = () => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(measure);
    };
    const observer = new ResizeObserver(schedule);
    function measure() {
      if (document.querySelector('[role="dialog"],[role="menu"]')) {
        point(undefined);
        return;
      }
      if (!current) {
        if (
          home
            ? visible("create-board")
            : document.querySelector('[data-tour-ready="true"]')
        )
          setPlan(steps(phone(), home));
        return;
      }
      const node = visible(current.target);
      if (!node) {
        if (!home) next();
        return;
      }
      if (node !== previous) {
        observer.disconnect();
        observer.observe(node);
        previous = node;
        node.scrollIntoView({
          block: "nearest",
          inline: "nearest",
          behavior: "instant",
        });
      }
      const rect = (
        current.target === "task" ? (node.closest(".drag-card") ?? node) : node
      ).getBoundingClientRect();
      const width = Math.min(rect.width, innerWidth - 24);
      const height = Math.min(rect.height, innerHeight * 0.44);
      const x = Math.max(12, Math.min(rect.left, innerWidth - width - 12));
      const y = Math.max(12, Math.min(rect.top, innerHeight - height - 12));
      point((old) =>
        old?.node === node &&
        old.x === x &&
        old.y === y &&
        old.width === width &&
        old.height === height
          ? old
          : { node, x, y, width, height },
      );
    }
    const strip =
      current?.target === "switch"
        ? visible("switch")?.closest(".lanes")
        : null;
    const initial = strip && Math.round(strip.scrollLeft / strip.clientWidth);
    function switched() {
      if (
        strip &&
        strip.clientWidth &&
        Math.round(strip.scrollLeft / strip.clientWidth) !== initial
      )
        next();
    }
    strip?.addEventListener("scrollend", switched);
    const changes = new MutationObserver(schedule);
    changes.observe(document.body, {
      childList: true,
      subtree: true,
      attributes: true,
      attributeFilter: ["data-tour-ready"],
    });
    window.addEventListener("resize", schedule);
    document.addEventListener("scroll", schedule, true);
    schedule();
    return () => {
      strip?.removeEventListener("scrollend", switched);
      changes.disconnect();
      observer.disconnect();
      cancelAnimationFrame(frame);
      window.removeEventListener("resize", schedule);
      document.removeEventListener("scroll", schedule, true);
    };
  }, [home, current, next]);

  const showing = !!spot && spot.node.dataset.tour === current?.target;
  useLayoutEffect(() => {
    if (!showing || !spot || !current || !tip.current) return;
    const panel = tip.current;
    function place() {
      if (!spot) return;
      const { x, y, width, height } = spot;
      const w = panel.offsetWidth;
      const gap = 18;
      const right = x + width + gap;
      const below = y + height + gap;
      const fit = (n: number, max: number) =>
        Math.max(12, Math.min(max - 12, n));
      let left = fit(x + width / 2 - w / 2, innerWidth - w);
      const side =
        !phone() && (right + w + 12 <= innerWidth || x > w + gap + 12);
      const aboveRoom = y - gap - 12;
      const belowRoom = innerHeight - below - 12;
      panel.style.maxHeight =
        (side ? innerHeight - 24 : Math.max(100, aboveRoom, belowRoom)) + "px";
      const h = panel.offsetHeight;
      let top = h <= belowRoom || belowRoom >= aboveRoom ? below : y - h - gap;
      if (side) {
        left = right + w + 12 <= innerWidth ? right : x - w - gap;
        top = y + height / 2 - h / 2;
      }
      panel.style.left = left + "px";
      panel.style.top = fit(top, innerHeight - h) + "px";
    }
    place();
    const observer = new ResizeObserver(place);
    observer.observe(panel);
    if (!panel.contains(document.activeElement))
      panel.focus({ preventScroll: true });
    function click(event: MouseEvent) {
      const target = event.target as Element;
      if (
        panel.contains(target) ||
        document.querySelector('[role="dialog"],[role="menu"]')
      )
        return;
      if (
        target.closest("[data-tour]")?.getAttribute("data-tour") ===
        current?.target
      ) {
        if (!home) next();
      } else if (target.closest("a,button,input,select,textarea")) finish();
    }
    function keydown(event: KeyboardEvent) {
      if (
        event.key === "Escape" &&
        !event.defaultPrevented &&
        !document.querySelector('[role="dialog"],[role="menu"]')
      )
        finish();
    }
    document.addEventListener("click", click, true);
    document.addEventListener("keydown", keydown, true);
    return () => {
      observer.disconnect();
      document.removeEventListener("click", click, true);
      document.removeEventListener("keydown", keydown, true);
    };
  }, [showing, spot, current, home, next, finish]);
  if (!current || (!current.practice && (!showing || !spot))) return null;
  const panel = (
    <div
      key={current.target}
      ref={tip}
      className="tour-tip"
      role="region"
      aria-label="Обучение"
      aria-live="polite"
      tabIndex={-1}
    >
      <div className="row">
        <img src="/shark-64.png" width="36" height="36" alt="" />
        <strong className="grow">
          {home
            ? "Знакомство с Тралалелло"
            : `Шаг ${index + 1} из ${plan.length}`}
        </strong>
        <Button aria-label="Завершить обучение" onClick={finish}>
          <X />
        </Button>
      </div>
      {!home && (
        <div className="tour-progress">
          {plan.map((_, i) => (
            <i key={i} data-active={i <= index} />
          ))}
        </div>
      )}
      <h2>{current.title}</h2>
      <p>{current.text}</p>
      <div className="row">
        {index > 0 && (
          <Button aria-label="Предыдущий шаг" onClick={back}>
            <ArrowLeft />
          </Button>
        )}
        {current.action && (
          <Button onClick={home || last ? finish : next}>
            {home ? "Пропустить" : last ? "Готово" : "Далее"}
          </Button>
        )}
        <Button
          className="primary ml-auto"
          onClick={() => (current.action ? spot?.node.click() : next())}
        >
          {current.action ??
            (current.practice === "done" ? "На доску" : "Далее")}
          <ArrowRight />
        </Button>
      </div>
    </div>
  );
  if (current.practice)
    return (
      <Practice mode={current.practice} next={next} finish={finish}>
        {panel}
      </Practice>
    );
  if (!spot) return null;
  return (
    <>
      <div
        aria-hidden
        className="tour-light"
        style={{
          left: spot.x - 5,
          top: spot.y - 5,
          width: spot.width + 10,
          height: spot.height + 10,
        }}
      />
      {panel}
    </>
  );
}
