import { useNotifications } from "../features/notifications";
import { SearchButton, SearchProvider } from "../features/search";
import { Tokens } from "../features/tokens";
import { useTour } from "../features/tour";
import { useDockDrag } from "./use-dock-drag";
import "./bottom-nav.css";
import { useLive } from "./live";
import { useState, type ReactNode } from "react";
import { useMutation } from "@tanstack/react-query";
import { PanelLeft, Settings, LogOut, Menu, Layers } from "lucide-react";
import { useLocation, Link } from "react-router-dom";
import { api, cache, logout, type Model } from "../shared/api";
import {
  Brand,
  Button,
  Dialog,
  Field,
  Problem,
  ConnectionNotice,
} from "../shared/ui";
export function Layout({
  user,
  children,
  nav,
  shortcuts,
}: {
  user: Model["User"];
  children: ReactNode;
  nav?: ReactNode;
  shortcuts: ReactNode;
}) {
  const dockDrag = useDockDrag();
  const { offline, reconnecting } = useLive();
  const notice = (offline || reconnecting) && (
    <ConnectionNotice offline={offline} />
  );
  const { bell, panel } = useNotifications(user.id);
  const [small, collapse] = useState(false);
  const [mobile, show] = useState(false);
  const [profile, settings] = useState(false);
  const location = useLocation();
  const tour = useTour(user.id);
  const edit = useMutation({
    mutationFn: async (name: string) => {
      await api.PATCH("/api/v1/auth/me", { body: { name } });
      await cache.invalidateQueries({ queryKey: ["me"] });
      settings(false);
    },
  });
  const links = (
    <>
      <Link to="/boards" className="row navitem">
        <Layers />
        Все доски
      </Link>
      {tour.launcher}
      {shortcuts}
      {nav}
      <div className="mt-auto border-t border-line pt-3">
        <Button className="w-full" onClick={() => settings(true)}>
          <span className="avatar">{user.name[0]}</span>
          <span className="grow truncate text-left">{user.name}</span>
          <Settings />
        </Button>
      </div>
    </>
  );
  return (
    <SearchProvider>
      <div className="shell">
        <aside className={small ? "narrow" : ""}>
          <div className="row justify-between">
            <Brand compact={small} />
            <Button
              aria-label={small ? "Развернуть меню" : "Свернуть меню"}
              onClick={() => collapse(!small)}
            >
              <PanelLeft />
            </Button>
          </div>
          {small && bell(true)}
          {!small && (
            <>
              <SearchButton />
              {bell(false)}
              {links}
            </>
          )}
        </aside>
        <div className="mobilebar">
          <Button aria-label="Открыть меню" onClick={() => show(true)}>
            <Menu />
          </Button>
          <Brand />
          {notice}
          {bell(true)}
        </div>
        {notice}
        {panel}
        {mobile && (
          <Dialog title="Тралалелло" close={() => show(false)}>
            <nav
              key={location.key}
              className="stack"
              onClick={(e) => {
                if ((e.target as HTMLElement).closest("a,button")) show(false);
              }}
            >
              {links}
            </nav>
          </Dialog>
        )}
        <main className="workspace">{children}</main>
        <nav
          {...dockDrag}
          className="bottom-nav"
          aria-label="Основная навигация"
        >
          <Link
            to="/boards"
            aria-current={
              location.pathname === "/" ||
              location.pathname.startsWith("/boards")
                ? "page"
                : undefined
            }
          >
            <Layers />
            Доски
          </Link>
          {shortcuts}
          <SearchButton />
        </nav>
        {tour.guide}
        {profile && (
          <Dialog title="Настройки профиля" close={() => settings(false)}>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                edit.mutate(String(new FormData(e.currentTarget).get("name")));
              }}
            >
              <Field
                label="Имя"
                name="name"
                required
                maxLength={64}
                defaultValue={user.name}
              />
              <small>{user.email}</small>
              <Problem error={edit.error} />
              <Button type="submit" className="primary">
                Сохранить
              </Button>
              <Button onClick={logout}>
                <LogOut />
                Выйти
              </Button>
            </form>
            <Tokens />
          </Dialog>
        )}
      </div>
    </SearchProvider>
  );
}
