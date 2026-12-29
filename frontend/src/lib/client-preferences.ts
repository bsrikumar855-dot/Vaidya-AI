export function setPreference(name: "vaidya-theme" | "vaidya-nav", value: string | null) {
  const age = value === null ? 0 : 60 * 60 * 24 * 365;
  document.cookie = `${name}=${value ?? ""}; path=/; max-age=${age}; samesite=lax`;
}

export function applyTheme(theme: "light" | "dark" | null) {
  setPreference("vaidya-theme", theme);
  if (theme) document.documentElement.dataset.theme = theme;
  else delete document.documentElement.dataset.theme;
}
