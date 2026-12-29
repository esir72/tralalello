import {
  Activity,
  UpdatesButton,
  useUpdates,
} from "../features/board-activity";
import { Mine, mineQuery } from "./mine";
import { SquareCheck, Trash2 } from "lucide-react";
import { useState, useEffect } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import {
  Link,
  NavLink,
  useParams,
  useNavigate,
  Navigate,
  Routes,
  Route,
} from "react-router-dom";
import { Layers, Leaf, Rocket, Box, Star, Plus } from "lucide-react";
import { Layout } from "../app/layout";
import {
  Loading,
  Button,
  Dialog,
  DialogCancel,
  Field,
  Menu,
  Problem,
} from "../shared/ui";
import { api, cache, type Model } from "../shared/api";
import { Members } from "../features/members";
import { Kanban } from "../widgets/kanban";
import { Inbox, InboxLink } from "./inbox";
const icons = {
  layers: Layers,
  leaf: Leaf,
  rocket: Rocket,
  box: Box,
  star: Star,
};
const colors = [
  "#0685de",
  "#456eb4",
  "#9065ac",
  "#c76843",
  "#a34561",
  "#346e78",
];
type Board = Model["Board"];
function Mark({ board }: { board: Board }) {
  const Icon = icons[board.icon as keyof typeof icons] ?? Layers;
  return <Icon color={board.color} />;
}
export function Boards({ user }: { user: Model["User"] }) {
  const {
    data: boards = [],
    isPending,
    isLoadingError,
    refetch,
  } = useQuery({
    queryKey: ["boards"],
    queryFn: async () => (await api.GET("/api/v1/boards")).data ?? [],
  });
  useEffect(() => {
    if (matchMedia("(max-width: 760px)").matches)
      void cache.prefetchQuery(mineQuery);
  }, []);
  const [dialog, set] = useState<"new" | Board | null>(null);
  const navigate = useNavigate();
  const create = () => set("new");
  const [deleting, confirmDelete] = useState<Board | null>(null);

  const shortcuts = (
    <>
      <InboxLink />
      <NavLink
        to="/mine"
        className={({ isActive }) =>
          "navitem row " + (isActive ? "active" : "")
        }
      >
        <SquareCheck />
        Мои задачи
      </NavLink>
    </>
  );
  const nav = (
    <>
      <div className="row mt-4 pl-2">
        <small className="grow">Мои доски</small>
        <Button aria-label="Новая доска" onClick={create}>
          <Plus />
        </Button>
      </div>
      {boards.map((b) => (
        <NavLink
          className={({ isActive }) =>
            "navitem row " + (isActive ? "active" : "")
          }
          key={b.id}
          to={"/boards/" + b.id}
        >
          <Mark board={b} />
          <span className="min-w-0">
            <span className="block truncate">{b.title}</span>
            <Activity board={b} compact />
          </span>
        </NavLink>
      ))}
    </>
  );
  const last = boards.find(
    (b) => b.id === localStorage.getItem("board:" + user.id),
  );
  const home = (
    <>
      <div className="row justify-between mb-8">
        <h1>Мои доски</h1>
        <Button data-tour="create-board" className="primary" onClick={create}>
          <Plus />
          Создать доску
        </Button>
      </div>
      {boards.length === 0 ? (
        <section className="empty">
          <Layers />
          <h2>Пока нет досок</h2>
          <p>Создайте доску для первого проекта.</p>
          <Button
            data-tour="create-board"
            className="outlineBtn"
            onClick={create}
          >
            Создать первую доску
          </Button>
        </section>
      ) : (
        <div className="gallery">
          {boards.map((b) => (
            <div key={b.id} className="relative">
              <Link
                data-tour="board"
                className="tile h-full"
                to={"/boards/" + b.id}
              >
                <Mark board={b} />
                <h2>{b.title}</h2>
                <small>{b.owner ? "Владелец" : "Участник"}</small>
                <Activity board={b} />
              </Link>
              {b.owner && (
                <Button
                  className="delete-board"
                  aria-label={"Удалить доску " + b.title}
                  title="Удалить доску"
                  onClick={() => confirmDelete(b)}
                >
                  <Trash2 />
                </Button>
              )}
            </div>
          ))}
        </div>
      )}
    </>
  );
  return (
    <Layout user={user} nav={nav} shortcuts={shortcuts}>
      {isLoadingError ? (
        <section className="empty">
          <h2>Не удалось загрузить доски</h2>
          <Button className="primary" onClick={() => void refetch()}>
            Попробовать снова
          </Button>
        </section>
      ) : isPending ? (
        <Loading kind="board" label="Загружаем доски" />
      ) : (
        <Routes>
          <Route
            path="/"
            element={
              last ? <Navigate to={"/boards/" + last.id} replace /> : home
            }
          />
          <Route
            path="/boards/:id"
            element={
              <Workspace
                boards={boards}
                edit={set}
                user={user}
                remove={confirmDelete}
              />
            }
          />
          <Route path="/mine" element={<Mine boards={boards} />} />
          <Route path="/inbox" element={<Inbox />} />
          <Route path="*" element={home} />
        </Routes>
      )}
      {deleting && (
        <DeleteBoardDialog
          board={deleting}
          user={user}
          close={() => confirmDelete(null)}
        />
      )}
      {dialog && (
        <BoardEditor
          board={dialog === "new" ? undefined : dialog}
          close={() => set(null)}
          go={(id) => navigate("/boards/" + id)}
        />
      )}
    </Layout>
  );
}
function BoardEditor({
  board,
  close,
  go,
}: {
  board?: Board;
  close: () => void;
  go: (id: string) => void;
}) {
  const [color, pick] = useState(board?.color ?? colors[0]!);
  const [icon, select] = useState(board?.icon ?? "layers");
  const save = useMutation({
    mutationFn: async (title: string) => {
      const body = { title, icon, color };
      const id = board
        ? board.id
        : (await api.POST("/api/v1/boards", { body })).data!;
      if (board)
        await api.PUT("/api/v1/boards/{bid}", {
          params: { path: { bid: id } },
          body,
        });
      await cache.invalidateQueries({ queryKey: ["boards"] });
      close();
      go(id);
    },
  });
  return (
    <Dialog title={board ? "Изменить доску" : "Новая доска"} close={close}>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          save.mutate(String(new FormData(e.currentTarget).get("title")));
        }}
      >
        <Field
          label="Название доски"
          required
          name="title"
          placeholder="Например, Спринт"
          maxLength={100}
          defaultValue={board?.title}
        />
        <div className="row flex-wrap">
          {colors.map((c) => (
            <Button
              key={c}
              aria-label={"Цвет " + c}
              aria-pressed={color === c}
              onClick={() => pick(c)}
            >
              <span className="size-5 rounded-full" style={{ background: c }} />
            </Button>
          ))}
        </div>
        <div className="row">
          {Object.entries(icons).map(([v, I]) => (
            <Button
              key={v}
              aria-pressed={v === icon}
              aria-label={v}
              onClick={() => select(v)}
            >
              <I color={color} />
            </Button>
          ))}
        </div>
        <Problem error={save.error} />
        <Button type="submit" className="primary" disabled={save.isPending}>
          {board ? "Сохранить" : "Создать"}
        </Button>
      </form>
    </Dialog>
  );
}
function DeleteBoardDialog({
  board,
  user,
  close,
}: {
  board: Board;
  user: Model["User"];
  close: () => void;
}) {
  const navigate = useNavigate();
  const bid = board.id;
  const remove = useMutation({
    mutationFn: async () => {
      await api.DELETE("/api/v1/boards/{bid}", { params: { path: { bid } } });
    },
    onSuccess: async () => {
      const key = "board:" + user.id;
      if (localStorage.getItem(key) === bid) localStorage.removeItem(key);
      close();
      navigate("/boards", { replace: true });
      cache.removeQueries({ queryKey: ["board", bid] });
      await cache.invalidateQueries();
    },
  });
  return (
    <Dialog
      title="Удалить доску?"
      close={() => {
        if (!remove.isPending) close();
      }}
    >
      <p>
        Доска <strong>«{board.title}»</strong>, её колонки и бэклог исчезнут у
        всех участников. Восстановить доску будет нельзя.
      </p>
      <p>
        Задачи останутся на других досках. Если задача была только здесь, она
        вернётся во входящие своего создателя.
      </p>
      <Problem error={remove.error} />
      <div className="row justify-end flex-wrap">
        <DialogCancel disabled={remove.isPending}>Отмена</DialogCancel>
        <Button
          className="confirm-delete"
          disabled={remove.isPending}
          onClick={() => remove.mutate()}
        >
          <Trash2 />
          {remove.isPending ? "Удаление…" : "Удалить доску"}
        </Button>
      </div>
    </Dialog>
  );
}

function Workspace({
  boards,
  remove,
  edit,
  user,
}: {
  boards: Board[];
  remove: (board: Board) => void;
  edit: (b: Board) => void;
  user: Model["User"];
}) {
  const { id } = useParams();
  const board = boards.find((b) => b.id === id);
  const updates = useUpdates(board?.id);

  useEffect(() => {
    if (board) localStorage.setItem("board:" + user.id, board.id);
  }, [board, user.id]);
  if (!board)
    return (
      <p>
        Доска недоступна. <Link to="/boards">Все доски</Link>
      </p>
    );
  return (
    <section className="boardspace" key={board.id}>
      <header className="row flex-wrap">
        <h1 className="grow">{board.title}</h1>
        {updates.data?.size ? (
          <UpdatesButton bid={board.id} updates={updates.data} />
        ) : null}
        <Members board={board} user={user} />
        {board.owner && (
          <Menu
            title="Настройки доски"
            items={{
              "Изменить доску": () => edit(board),
              "Удалить доску": () => remove(board),
            }}
          />
        )}
      </header>

      <Problem error={updates.error} />
      <Kanban bid={board.id} updates={updates.data} />
    </section>
  );
}
