export class ApiError extends Error {
  constructor(readonly code: string, readonly detail?: unknown, readonly context?: Record<string, string>) {
    super(typeof detail === "string" ? detail : JSON.stringify(detail) ?? code);
    this.name = "ApiError";
  }
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch("/api/" + path, options).catch((cause: unknown) => {
    throw new ApiError("network_error", cause instanceof Error ? cause.message : String(cause));
  });
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    throw new ApiError(typeof data?.code === "string" ? data.code : "request_failed", data?.detail, data?.context);
  }
  return response.json();
}

export function api<T>(path: string, body?: unknown): Promise<T> {
  if (body === undefined) return request(path);
  return request(path, {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(body),
  });
}

export function deleteResource<T>(path: string): Promise<T> {
  return request(path, {method: "DELETE"});
}
