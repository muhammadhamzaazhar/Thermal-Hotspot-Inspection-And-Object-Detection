function read(name: string, fallback?: string): string {
  const value = process.env[name] ?? fallback;
  if (value === undefined || value.trim() === "") {
    throw new Error(`Environment variable ${name} is not set`);
  }
  return value.trim();
}

export function apiUrl(): string {
  return read("API_URL").replace(/\/+$/, "");
}

export function apiTimeoutMs(): number {
  return Number(read("API_TIMEOUT_MS", "120000"));
}
