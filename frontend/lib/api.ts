export const API_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

export const TOKEN_STORAGE_KEY = "skillbridge_token";
export const GUEST_TOKEN_STORAGE_KEY = "skillbridge_guest_token";

export type User = {
  id: number;
  name: string;
  email: string;
  created_at: string;
};

export type AuthResponse = {
  access_token: string;
  token_type: string;
  user: User;
};

export type SavedResume = {
  id: number;
  filename: string;
  created_at: string;
  skills: string[];
  skills_count: number;
};

export type RoadmapTask = {
  id: number;
  roadmap_id: number;
  skill_name: string;
  title: string;
  detail: string;
  task_type: string;
  completed: number;
};

export type ProgressSummary = {
  total_tasks: number;
  completed_tasks_count: number;
  remaining_tasks_count?: number;
  progress_percentage: number;
};

export type SavedRoadmap = {
  id: number;
  resume_id: number | null;
  resume_filename: string | null;
  job_id: number | null;
  job_title: string | null;
  job_company: string | null;
  created_at: string;
  tasks: RoadmapTask[];
  progress: ProgressSummary;
};

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

function formatErrorDetail(detail: unknown): string {
  if (typeof detail === "string" && detail.trim()) {
    return detail;
  }
  if (Array.isArray(detail) && detail.length > 0) {
    const messages = detail
      .map((item) => {
        if (item && typeof item === "object" && "msg" in item) {
          return String(item.msg).replace(/^Value error,\s*/i, "");
        }
        return "";
      })
      .filter(Boolean);
    if (messages.length > 0) {
      return messages.join(" ");
    }
  }
  return "The request failed. Please try again.";
}

export async function readResponse<T>(response: Response): Promise<T> {
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new ApiError(
      formatErrorDetail((data as { detail?: unknown }).detail),
      response.status,
    );
  }
  return data as T;
}

export function getStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function setStoredToken(token: string | null): void {
  if (typeof window === "undefined") return;
  if (token) {
    window.localStorage.setItem(TOKEN_STORAGE_KEY, token);
  } else {
    window.localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
}

export function getStoredGuestToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(GUEST_TOKEN_STORAGE_KEY);
}

export function setStoredGuestToken(token: string | null): void {
  if (typeof window === "undefined") return;
  if (token) {
    window.localStorage.setItem(GUEST_TOKEN_STORAGE_KEY, token);
  } else {
    window.localStorage.removeItem(GUEST_TOKEN_STORAGE_KEY);
  }
}

function authHeaders(token: string): HeadersInit {
  return { Authorization: `Bearer ${token}` };
}

export async function apiRegister(
  name: string,
  email: string,
  password: string,
): Promise<AuthResponse> {
  const response = await fetch(`${API_URL}/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, email, password }),
  });
  return readResponse<AuthResponse>(response);
}

export async function apiLogin(
  email: string,
  password: string,
): Promise<AuthResponse> {
  const response = await fetch(`${API_URL}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  return readResponse<AuthResponse>(response);
}

export async function apiGetMe(token: string): Promise<User> {
  const response = await fetch(`${API_URL}/auth/me`, {
    headers: authHeaders(token),
  });
  return readResponse<User>(response);
}

export async function apiUpdateProfile(
  token: string,
  name: string,
  email: string,
): Promise<User> {
  const response = await fetch(`${API_URL}/auth/me`, {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
      ...authHeaders(token),
    },
    body: JSON.stringify({ name, email }),
  });
  return readResponse<User>(response);
}

export async function apiChangePassword(
  token: string,
  current_password: string,
  new_password: string,
): Promise<{ message: string; access_token: string; token_type: string }> {
  const response = await fetch(`${API_URL}/auth/change-password`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...authHeaders(token),
    },
    body: JSON.stringify({ current_password, new_password }),
  });
  return readResponse(response);
}

export async function apiLogout(token: string): Promise<void> {
  const response = await fetch(`${API_URL}/auth/logout`, {
    method: "POST",
    headers: authHeaders(token),
  });
  if (!response.ok && response.status !== 401) {
    await readResponse(response);
  }
}

export async function apiDeleteAccount(
  token: string,
  password: string,
): Promise<void> {
  const response = await fetch(`${API_URL}/auth/me`, {
    method: "DELETE",
    headers: {
      "Content-Type": "application/json",
      ...authHeaders(token),
    },
    body: JSON.stringify({ password }),
  });
  await readResponse(response);
}

export async function apiClaimGuestData(
  token: string,
  guestToken: string,
): Promise<{ resumes_moved: number; roadmaps_moved: number }> {
  const response = await fetch(`${API_URL}/auth/claim-guest`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...authHeaders(token),
    },
    body: JSON.stringify({ guest_token: guestToken }),
  });
  return readResponse(response);
}

export async function apiListResumes(token: string): Promise<SavedResume[]> {
  const response = await fetch(`${API_URL}/resumes`, {
    headers: authHeaders(token),
  });
  return readResponse<SavedResume[]>(response);
}

export async function apiDeleteResume(
  token: string,
  resumeId: number,
): Promise<void> {
  const response = await fetch(`${API_URL}/resumes/${resumeId}`, {
    method: "DELETE",
    headers: authHeaders(token),
  });
  await readResponse(response);
}

export async function apiListRoadmaps(token: string): Promise<SavedRoadmap[]> {
  const response = await fetch(`${API_URL}/roadmaps`, {
    headers: authHeaders(token),
  });
  return readResponse<SavedRoadmap[]>(response);
}

export async function apiCompleteTask(
  token: string,
  roadmapId: number,
  taskId: number,
): Promise<{ updated: boolean; progress: ProgressSummary; tasks: RoadmapTask[] }> {
  const response = await fetch(
    `${API_URL}/roadmaps/${roadmapId}/tasks/${taskId}/complete`,
    {
      method: "POST",
      headers: authHeaders(token),
    },
  );
  return readResponse(response);
}
