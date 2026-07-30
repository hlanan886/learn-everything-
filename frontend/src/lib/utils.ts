export function cn(...classes: (string | object | false | null | undefined)[]) {
  return classes.filter(Boolean).join(" ")
}

export const generateId = () => Math.random().toString(36).substr(2, 9)
