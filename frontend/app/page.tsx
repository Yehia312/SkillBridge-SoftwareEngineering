"use client";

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

  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-6 bg-gray-50 p-6">
      <h1 className="text-3xl font-bold text-gray-900">Upload Your CV</h1>

      <div
        onClick={() => inputRef.current?.click()}
        onDragOver={(event) => {
          event.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        className={`flex h-64 w-full max-w-xl cursor-pointer items-center justify-center rounded-xl border-2 border-dashed text-center text-gray-600 ${dragging ? "border-blue-600 bg-blue-50" : "border-gray-300 bg-gray-100"}`}
      >
        {file ? file.name : "Drag and drop your PDF here"}
      </div>

      <input
        ref={inputRef}
        type="file"
        accept="application/pdf,.pdf"
        className="hidden"
        onChange={(event) => handleFile(event.target.files?.[0])}
      />
      {error && (
        <p role="alert" className="text-red-600">
          {error}
        </p>
      )}
      <button
        onClick={handleUpload}
        disabled={!file || busy}
        className="rounded-lg bg-[#2563EB] px-8 py-2 font-semibold text-white disabled:cursor-not-allowed disabled:opacity-50"
      >
        {busy ? "Analyzing…" : "Upload and Analyze"}
      </button>

      {result && (
        <div className="w-full max-w-4xl space-y-6 rounded-xl bg-white p-6 text-gray-900 shadow-sm">
          <section>
            <h2 className="text-2xl font-semibold">CV analysis</h2>
            <p className="mt-1 text-sm text-gray-600">{result.filename}</p>
            <h3 className="mt-4 font-semibold">Skills</h3>
            <ul className="mt-2 flex flex-wrap gap-2">
              {result.analysis.skills.map((skill) => (
                <li
                  key={skill.name}
                  className="rounded-full bg-blue-50 px-3 py-1 text-sm"
                >
                  {skill.name} · {skill.status}
                </li>
              ))}
            </ul>
            <div className="mt-4 grid grid-cols-2 gap-3 text-sm sm:grid-cols-4">
              <p>Experience: {result.analysis.experience.length} entries</p>
              <p>Projects: {result.analysis.projects.length} entries</p>
              <p>Education: {result.analysis.education.length} entries</p>
              <p>
                Certifications: {result.analysis.certifications.length} entries
              </p>
            </div>
          </section>

          <section>
            <h2 className="text-2xl font-semibold">
              Job matches and recommendations
            </h2>
            <ul className="mt-3 space-y-3">
              {result.job_matches.slice(0, 6).map((job) => (
                <li
                  key={job.job_id}
                  className="rounded-lg border border-gray-200 p-4"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h3 className="font-semibold">
                      {job.title} · {job.company}
                    </h3>
                    <strong>{job.matching_score}% match</strong>
                  </div>
                  <p className="mt-1 text-sm">
                    Matched skills:{" "}
                    {job.matched_skills.join(", ") || "None found"}
                  </p>
                  <p className="text-sm">
                    Skills to learn:{" "}
                    {job.missing_skills.join(", ") || "No gaps found"}
                  </p>
                </li>
              ))}
            </ul>
          </section>

          {result.roadmap && (
            <section>
              <div className="flex flex-wrap items-center justify-between gap-3">
                <h2 className="text-2xl font-semibold">
                  Learning roadmap and progress
                </h2>
                <p>
                  {result.progress?.progress_percentage ?? 0}% complete (
                  {result.progress?.completed_tasks_count ?? 0}/
                  {result.progress?.total_tasks ?? 0} tasks)
                </p>
              </div>
              <ol className="mt-3 list-inside list-decimal space-y-3">
                {result.roadmap.steps.map((step, index) => (
                  <li
                    key={`${step.skill}-${index}`}
                    className="rounded-lg bg-gray-50 p-4"
                  >
                    <strong>{step.skill}</strong>
                    <p className="mt-1 text-sm">
                      {step.tasks.map((task) => task.title).join(" · ")}
                    </p>
                    <p className="mt-1 text-xs text-gray-600">
                      Resources:{" "}
                      {step.resources
                        .map((resource) =>
                          typeof resource === "string"
                            ? resource
                            : (resource.title ?? "Learning resource"),
                        )
                        .join(", ") || "Practice project"}
                    </p>
                  </li>
                ))}
              </ol>
              <ul className="mt-4 divide-y divide-gray-200">
                {result.roadmap.tasks.map((task) => (
                  <li
                    key={task.id}
                    className="flex items-center justify-between gap-3 py-3"
                  >
                    <span
                      className={
                        task.completed ? "line-through text-gray-600" : ""
                      }
                    >
                      {task.skill_name}: {task.title}
                    </span>
                    <button
                      disabled={Boolean(task.completed) || busyTask !== null}
                      onClick={() => completeTask(task.id)}
                      className="rounded border border-gray-300 px-3 py-1 text-sm disabled:opacity-50"
                    >
                      {task.completed
                        ? "Completed"
                        : busyTask === task.id
                          ? "Saving…"
                          : "Mark complete"}
                    </button>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </div>
      )}
    </main>
  );
}
