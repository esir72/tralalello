import { offerTourAfterSignup } from "../features/tour";
import { useState } from "react";
import { Loading, Brand, Button, Field, Problem } from "../shared/ui";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { api, cache, me } from "../shared/api";
import { useMutation } from "@tanstack/react-query";
const form = z.object({
  name: z.string().optional(),
  email: z.email("Проверьте адрес почты"),
  password: z.string().min(8, "Минимум 8 символов"),
});
export function Auth({ invite = false }: { invite?: boolean }) {
  const [signup, toggle] = useState(false);
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm({ resolver: zodResolver(form) });
  const login = useMutation({
    mutationFn: async (values: z.infer<typeof form>) => {
      const { name, email, password } = values;
      if (signup)
        await api.POST("/api/v1/auth/register", {
          body: { name: name?.trim() ?? "", email, password },
        });
      else await api.POST("/api/v1/auth/login", { body: { email, password } });
      const user = await me();
      if (signup && user) offerTourAfterSignup(user.id);
      cache.setQueryData(["me"], user);
    },
  });
  return (
    <main className="auth">
      <section>
        <Brand />
        <form onSubmit={handleSubmit((v) => login.mutate(v))}>
          <h1>{signup ? "Создать аккаунт" : "Вход в аккаунт"}</h1>
          {invite && (
            <p>
              Войдите или создайте аккаунт, чтобы принять приглашение на доску.
            </p>
          )}
          {signup && (
            <Field
              label="Имя"
              autoComplete="name"
              required
              maxLength={64}
              pattern=".*\S.*"
              {...register("name")}
            />
          )}
          <Field
            label="Почта"
            type="email"
            placeholder="name@example.com"
            autoComplete="email"
            required
            {...register("email")}
          />
          <Field
            label="Пароль"
            placeholder="От 8 символов"
            type="password"
            autoComplete={signup ? "new-password" : "current-password"}
            required
            maxLength={128}
            {...register("password")}
          />
          {(errors.email || errors.password) && (
            <p role="alert">
              {errors.email?.message ?? errors.password?.message}
            </p>
          )}
          <Problem error={login.error} />
          <Button type="submit" className="primary" disabled={login.isPending}>
            {login.isPending ? (
              <Loading
                fallback={signup ? "Зарегистрироваться" : "Войти"}
                label={signup ? "Создаём аккаунт" : "Входим"}
              />
            ) : signup ? (
              "Зарегистрироваться"
            ) : (
              "Войти"
            )}
          </Button>
          <Button
            onClick={() => {
              login.reset();
              toggle(!signup);
            }}
          >
            {signup ? "Уже есть аккаунт? Войти" : "Создать аккаунт"}
          </Button>
        </form>
      </section>
      <aside aria-hidden="true">
        <svg viewBox="0 0 600 800" preserveAspectRatio="xMidYMid slice">
          <rect width="600" height="800" fill="#c9efff" />
          <circle cx="300" cy="374" r="205" fill="#f3fcff" />
          <path d="M0 465 Q140 414 300 500T600 465V800H0" fill="#7ad7ff" />
          <path d="M0 545 Q170 625 355 540T600 515V800H0" fill="#1aa8ef" />
          <path d="M0 580 Q100 545 335 638T600 602V800H0" fill="#0778d9" />
          <path d="M0 710 Q120 780 330 696T600 690V800H0" fill="#0756af" />
        </svg>
        <img src="/shark-640.png" alt="" />
      </aside>
    </main>
  );
}
