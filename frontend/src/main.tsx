import { createRoot } from "react-dom/client";
import { useState } from "react";
import { Brand, Button, Dialog, Menu, Field } from "./shared/ui";
import "./style.css";
function Preview() {
  const [open, show] = useState(false);
  return (
    <main className="mx-auto max-w-lg p-6 stack">
      <Brand />
      <h1>Рабочее пространство</h1>
      <div className="row">
        <Button className="primary" onClick={() => show(true)}>
          Создать доску
        </Button>
        <Menu items={{ "Новая доска": () => show(true) }} />
      </div>
      {open && (
        <Dialog title="Создать доску" close={() => show(false)}>
          <Field label="Название доски" placeholder="Продуктовый спринт" />
          <Button className="primary" onClick={() => show(false)}>
            Закрыть пример
          </Button>
        </Dialog>
      )}
    </main>
  );
}
createRoot(document.getElementById("root")!).render(<Preview />);
