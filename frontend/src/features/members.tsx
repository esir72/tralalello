import { InviteLinks } from "./invite-links";
import { useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { UserPlus, Users } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { api, cache, type Model } from "../shared/api";
import { Button, Field, Dialog, Problem } from "../shared/ui";
export function Members({
  board,
  user,
}: {
  board: Model["Board"];
  user: Model["User"];
}) {
  const [open, show] = useState(false);
  const bid = board.id;
  const navigate = useNavigate();
  const key = ["board", bid, "members"];
  const { data: people = [], error } = useQuery({
    queryKey: key,
    queryFn: async () =>
      (
        await api.GET("/api/v1/boards/{bid}/members", {
          params: { path: { bid } },
        })
      ).data ?? [],
  });
  const action = useMutation({
    mutationFn: async ({
      email,
      member,
    }: {
      email?: string;
      member?: string;
    }) => {
      if (member) {
        await api.DELETE("/api/v1/boards/{bid}/members/{member}", {
          params: { path: { bid, member } },
        });
        if (member === user.id) {
          cache.removeQueries({ queryKey: ["board", bid] });
          navigate("/boards");
          await cache.invalidateQueries({ queryKey: ["boards"] });
          return;
        }
      } else if (email)
        await api.POST("/api/v1/boards/{bid}/members", {
          params: { path: { bid } },
          body: { email },
        });
      await cache.invalidateQueries({ queryKey: key });
    },
  });
  return (
    <>
      <div className="board-avatars flex -space-x-1">
        {people.slice(0, 3).map((p) => (
          <span className="avatar ring-2 ring-white" key={p.id} title={p.name}>
            {p.name[0]}
          </span>
        ))}
      </div>
      <Button
        className="outlineBtn board-people"
        aria-label={board.owner ? "Пригласить" : "Участники"}
        onClick={() => show(true)}
      >
        {board.owner ? (
          <>
            <UserPlus />
            <span>Пригласить</span>
          </>
        ) : (
          <>
            <Users />
            <span>Участники</span>
          </>
        )}
      </Button>
      {open && (
        <Dialog title="Участники доски" close={() => show(false)}>
          {board.owner && (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                const form = e.currentTarget;
                action.mutate(
                  { email: String(new FormData(form).get("email")) },
                  { onSuccess: () => form.reset() },
                );
              }}
            >
              <Field
                label="Почта зарегистрированного пользователя"
                type="email"
                name="email"
                required
              />
              <Button
                className="primary"
                type="submit"
                disabled={action.isPending}
              >
                Добавить участника
              </Button>
            </form>
          )}
          <Problem error={error ?? action.error} />
          {board.owner && <InviteLinks key={bid} bid={bid} />}
          {people.map((p) => (
            <div key={p.id} className="row">
              <span className="avatar">{p.name[0]}</span>
              <span className="grow">{p.name}</span>
              {p.owner ? (
                <small>Владелец</small>
              ) : (
                (board.owner || p.id === user.id) && (
                  <Button
                    className="danger"
                    onClick={() => {
                      if (confirm("Прекратить доступ к доске?"))
                        action.mutate({ member: p.id });
                    }}
                  >
                    {board.owner ? "Исключить" : "Выйти"}
                  </Button>
                )
              )}
            </div>
          ))}
        </Dialog>
      )}
    </>
  );
}
