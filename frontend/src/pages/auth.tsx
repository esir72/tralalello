import { useState } from "react";
import { Brand, Button, Field, Problem } from "../shared/ui";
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
export function Auth() {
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
      cache.setQueryData(["me"], await me());
    },
  });
  return (
    <main className="auth">
      <section>
        <Brand />
        <form onSubmit={handleSubmit((v) => login.mutate(v))}>
          <h1>{signup ? "Создать аккаунт" : "Вход в Слой"}</h1>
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
            {signup ? "Зарегистрироваться" : "Войти"}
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
          <rect width="600" height="800" fill="#dae8dc" />
          <circle cx="386" cy="256" r="118" fill="#f3ae74" />
          <path d="M0 235 Q220 220 430 600L600 800H0" fill="#90b6a2" />
          <path d="M600 325Q360 294 0 685V800H600" fill="#407861" />
          <path d="M0 504Q290 420 600 785V800H0" fill="#215640" />
          <path d="M0 800Q394 624 600 590V800" fill="#153d32" />
        </svg>
      </aside>
    </main>
  );
}
