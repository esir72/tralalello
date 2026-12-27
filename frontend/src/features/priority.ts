import type { Model } from "../shared/api";

const rank = (value: string) =>
  value === "high" ? 0 : value === "low" ? 2 : 1;

// Stable sorting keeps the manual board order within each priority.
export function byPriority(tasks: Model["Task"][]) {
  return [...tasks].sort((a, b) => rank(a.priority) - rank(b.priority));
}

export function priorityProps(value: string) {
  return {
    "data-priority": value,
    title: ["Высокий приоритет", "Обычный приоритет", "Низкий приоритет"][
      rank(value)
    ],
  };
}
