import { useState } from "react";
import {
  Layers,
  Rocket,
  Box,
  Briefcase,
  ClipboardList,
  Users,
  Target,
  Calendar,
  ChartPie,
  FolderKanban,
  Presentation,
  Handshake,
  CodeXml,
  Laptop,
  Smartphone,
  Database,
  Server,
  Cloud,
  Bot,
  Bug,
  Terminal,
  Cpu,
  Globe,
  Wrench,
  Leaf,
  House,
  Plane,
  Bike,
  Music,
  BookOpen,
  Camera,
  Palette,
  Coffee,
  GraduationCap,
  Gamepad2,
  ShoppingBag,
  Star,
  Heart,
  Flame,
  Zap,
  Lightbulb,
  Flag,
  Trophy,
  Gem,
  Sparkles,
  Compass,
  Sun,
  Moon,
  type LucideIcon,
} from "lucide-react";
import type { Model } from "../shared/api";
import { Button } from "../shared/ui";

type IconName = Model["BoardData"]["icon"];
const icons = {
  layers: { Icon: Layers, label: "Слои", group: "Работа" },
  rocket: { Icon: Rocket, label: "Ракета", group: "Работа" },
  box: { Icon: Box, label: "Коробка", group: "Работа" },
  briefcase: { Icon: Briefcase, label: "Портфель", group: "Работа" },
  clipboardlist: { Icon: ClipboardList, label: "План", group: "Работа" },
  users: { Icon: Users, label: "Команда", group: "Работа" },
  target: { Icon: Target, label: "Цель", group: "Работа" },
  calendar: { Icon: Calendar, label: "Календарь", group: "Работа" },
  chartpie: { Icon: ChartPie, label: "Диаграмма", group: "Работа" },
  folderkanban: { Icon: FolderKanban, label: "Проект", group: "Работа" },
  presentation: { Icon: Presentation, label: "Презентация", group: "Работа" },
  handshake: { Icon: Handshake, label: "Партнёрство", group: "Работа" },
  codexml: { Icon: CodeXml, label: "Код", group: "Техника" },
  laptop: { Icon: Laptop, label: "Ноутбук", group: "Техника" },
  smartphone: { Icon: Smartphone, label: "Телефон", group: "Техника" },
  database: { Icon: Database, label: "База данных", group: "Техника" },
  server: { Icon: Server, label: "Сервер", group: "Техника" },
  cloud: { Icon: Cloud, label: "Облако", group: "Техника" },
  bot: { Icon: Bot, label: "Робот", group: "Техника" },
  bug: { Icon: Bug, label: "Ошибка", group: "Техника" },
  terminal: { Icon: Terminal, label: "Терминал", group: "Техника" },
  cpu: { Icon: Cpu, label: "Процессор", group: "Техника" },
  globe: { Icon: Globe, label: "Сайт", group: "Техника" },
  wrench: { Icon: Wrench, label: "Инструменты", group: "Техника" },
  leaf: { Icon: Leaf, label: "Лист", group: "Жизнь" },
  house: { Icon: House, label: "Дом", group: "Жизнь" },
  plane: { Icon: Plane, label: "Путешествия", group: "Жизнь" },
  bike: { Icon: Bike, label: "Велосипед", group: "Жизнь" },
  music: { Icon: Music, label: "Музыка", group: "Жизнь" },
  bookopen: { Icon: BookOpen, label: "Книга", group: "Жизнь" },
  camera: { Icon: Camera, label: "Камера", group: "Жизнь" },
  palette: { Icon: Palette, label: "Палитра", group: "Жизнь" },
  coffee: { Icon: Coffee, label: "Кофе", group: "Жизнь" },
  graduationcap: { Icon: GraduationCap, label: "Учёба", group: "Жизнь" },
  gamepad2: { Icon: Gamepad2, label: "Игры", group: "Жизнь" },
  shoppingbag: { Icon: ShoppingBag, label: "Покупки", group: "Жизнь" },
  star: { Icon: Star, label: "Звезда", group: "Знаки" },
  heart: { Icon: Heart, label: "Сердце", group: "Знаки" },
  flame: { Icon: Flame, label: "Огонь", group: "Знаки" },
  zap: { Icon: Zap, label: "Молния", group: "Знаки" },
  lightbulb: { Icon: Lightbulb, label: "Идея", group: "Знаки" },
  flag: { Icon: Flag, label: "Флаг", group: "Знаки" },
  trophy: { Icon: Trophy, label: "Кубок", group: "Знаки" },
  gem: { Icon: Gem, label: "Кристалл", group: "Знаки" },
  sparkles: { Icon: Sparkles, label: "Искры", group: "Знаки" },
  compass: { Icon: Compass, label: "Компас", group: "Знаки" },
  sun: { Icon: Sun, label: "Солнце", group: "Знаки" },
  moon: { Icon: Moon, label: "Луна", group: "Знаки" },
} satisfies Record<
  IconName,
  { Icon: LucideIcon; label: string; group: string }
>;
const names = Object.keys(icons) as IconName[];
const groups = [...new Set(names.map((name) => icons[name].group))];

export function boardIcon(value?: string): IconName {
  return names.find((name) => name === value) ?? "layers";
}

export function Mark({ board }: { board: Model["Board"] }) {
  const { Icon } = icons[boardIcon(board.icon)];
  return <Icon color={board.color} />;
}

export function BoardIconPicker({
  value,
  color,
  select,
}: {
  value: IconName;
  color: string;
  select: (name: IconName) => void;
}) {
  const { Icon, label, group } = icons[value];
  const [category, browse] = useState(group);
  return (
    <fieldset className="grid gap-2 min-w-0">
      <legend className="mb-2 flex items-center gap-2 font-medium">
        <Icon color={color} /> {label}
      </legend>
      <div
        role="group"
        aria-label="Категория иконок"
        className="grid grid-cols-4 rounded-xl bg-mist p-1"
      >
        {groups.map((item) => (
          <button
            type="button"
            className="min-h-10 rounded-lg text-xs font-medium aria-pressed:bg-white aria-pressed:text-ocean aria-pressed:shadow-sm"
            key={item}
            aria-pressed={item === category}
            onClick={() => browse(item)}
          >
            {item}
          </button>
        ))}
      </div>
      <div
        role="group"
        aria-label="Иконка доски"
        className="grid grid-cols-6 gap-1"
      >
        {names
          .filter((name) => icons[name].group === category)
          .map((name) => {
            const { Icon: Glyph, label: title } = icons[name];
            return (
              <Button
                key={name}
                title={title}
                aria-label={title}
                aria-pressed={name === value}
                onClick={() => select(name)}
              >
                <Glyph color={color} />
              </Button>
            );
          })}
      </div>
    </fieldset>
  );
}
