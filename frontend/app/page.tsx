"use client";
import Link from "next/link";

import { useRef, useState } from "react";

function getApiUrl() {
  const configuredUrl = process.env.NEXT_PUBLIC_API_URL?.trim();
  if (configuredUrl) return configuredUrl.replace(/\/$/, "");

  // Use the host serving the page so devices accessing the frontend over a
  // LAN do not try to reach their own loopback interface.
  return `http://${window.location.hostname}:8000`;
}

type WorkflowResult = {
  filename: string;
  session_token: string | null;
  analysis: {
    skills: { name: string; status: string }[];
    experience: string[];
    projects: string[];
    education: string[];
    certifications: string[];
  };
  job_matches: {
    job_id: number;
    title: string;
    company: string;
    matching_score: number;
    matched_skills: string[];
    missing_skills: string[];
  }[];
  recommendations: {
    job_id: number;
    title: string;
    company: string;
    matching_score: number;
  }[];
  roadmap: null | {
    roadmap_id: number;
    steps: {
      skill: string;
      tasks: { title: string }[];
      resources: (string | { title?: string })[];
    }[];
    tasks: {
      id: number;
      skill_name: string;
      title: string;
      completed: number;
    }[];
  };
  progress: null | {
    progress_percentage: number;
    completed_tasks_count: number;
    total_tasks: number;
  };
};

async function readResponse(response: Response) {
  const data = await response.json().catch(() => ({}));
  if (!response.ok)
    throw new Error(data.detail ?? "The request failed. Please try again.");
  return data;
}

export default function Home() {
  const inputRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState("");
  const [dragging, setDragging] = useState(false);
  const [busy, setBusy] = useState(false);
  const [busyTask, setBusyTask] = useState<number | null>(null);
  const [sessionToken, setSessionToken] = useState("");
  const [result, setResult] = useState<WorkflowResult | null>(null);

  function handleFile(selected: File | undefined) {
    if (!selected) return;
    if (
      selected.type !== "application/pdf" &&
      !selected.name.toLowerCase().endsWith(".pdf")
    ) {
      setFile(null);
      setError("Please choose a PDF file.");
      return;
    }
    setError("");
    setResult(null);
    setSessionToken("");
    setFile(selected);
  }

  async function handleUpload() {
    if (!file) return;
    setBusy(true);
    setError("");
    try {
      const formData = new FormData();
      formData.append("file", file);
      const response = await fetch(`${getApiUrl()}/resumes/upload`, {
        method: "POST",
        body: formData,
      });
      const data: WorkflowResult = await readResponse(response);
      setResult(data);
      setSessionToken(data.session_token ?? "");
    } catch (err) {
      setError(
        err instanceof TypeError
          ? "Could not reach the SkillBridge API. Check that the backend is running and NEXT_PUBLIC_API_URL points to an address this browser can reach."
          : err instanceof Error
            ? err.message
            : "Could not analyze this CV.",
      );
    } finally {
      setBusy(false);
    }
  }

  async function completeTask(taskId: number) {
    if (!result?.roadmap || !sessionToken) return;
    setBusyTask(taskId);
    setError("");
    try {
      const response = await fetch(
        `${getApiUrl()}/roadmaps/${result.roadmap.roadmap_id}/tasks/${taskId}/complete`,
        {
          method: "POST",
          headers: { Authorization: `Bearer ${sessionToken}` },
        },
      );
      const data = await readResponse(response);
      setResult((current) =>
        current?.roadmap
          ? {
              ...current,
              roadmap: { ...current.roadmap, tasks: data.tasks },
              progress: {
                ...data.progress,
                roadmap_id: current.roadmap.roadmap_id,
              },
            }
          : current,
      );
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not update progress.",
      );
    } finally {
      setBusyTask(null);
    }
  }

  function handleDrop(event: React.DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setDragging(false);
    handleFile(event.dataTransfer.files[0]);
  }

export default function LandingPage() {
  return (
    <main className="flex flex-1 flex-col items-center justify-center gap-6 bg-gray-50 px-6 py-20 text-center">
      <h1 className="text-4xl font-bold text-gray-900 sm:text-5xl">
        Find the gap between your CV and your dream job
      </h1>
      <p className="max-w-xl text-lg text-gray-600">
        Upload your CV, see which skills you already have, and get a learning
        plan for the ones you are missing.
      </p>
      <Link
        href="/upload-cv"
        className="rounded-lg bg-[#2563EB] px-8 py-3 font-semibold text-white hover:opacity-90"
      >
        Get Started
      </Link>
    </main>
  );
}