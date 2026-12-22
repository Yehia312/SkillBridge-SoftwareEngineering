"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { useAuth } from "../../components/AuthProvider";
import {
  apiCompleteTask,
  apiDeleteResume,
  apiListResumes,
  apiListRoadmaps,
  type SavedResume,
  type SavedRoadmap,
} from "../../lib/api";

function formatDate(value: string) {
  const normalized = value.includes("T") ? value : `${value.replace(" ", "T")}Z`;
  const parsed = new Date(normalized);
  if (Number.isNaN(parsed.getTime())) return value;
  return parsed.toLocaleDateString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}

export default function DashboardPage() {
  const router = useRouter();
  const { user, token, loading } = useAuth();

  const [resumes, setResumes] = useState<SavedResume[]>([]);
  const [roadmaps, setRoadmaps] = useState<SavedRoadmap[]>([]);
  const [fetching, setFetching] = useState(true);
  const [error, setError] = useState("");
  const [busyTask, setBusyTask] = useState<number | null>(null);
  const [busyResume, setBusyResume] = useState<number | null>(null);

  useEffect(() => {
    if (!loading && !user) {
      router.replace("/login?next=/dashboard");
      return;
    }
    if (!token || !user) return;
    let active = true;
    const activeToken = token;
    async function load() {
      try {
        const [resumeList, roadmapList] = await Promise.all([
          apiListResumes(activeToken),
          apiListRoadmaps(activeToken),
        ]);
        if (active) {
          setResumes(resumeList);
          setRoadmaps(roadmapList);
          setError("");
        }
      } catch (err) {
        if (active) {
          setError(
            err instanceof Error
              ? err.message
              : "Could not load your saved data.",
          );
        }
      } finally {
        if (active) {
          setFetching(false);
        }
      }
    }
    void load();
    return () => {
      active = false;
    };
  }, [loading, user, token, router]);

  async function handleCompleteTask(roadmapId: number, taskId: number) {
    if (!token) return;
    setBusyTask(taskId);
    setError("");
    try {
      const updated = await apiCompleteTask(token, roadmapId, taskId);
      setRoadmaps((current) =>
        current.map((roadmap) =>
          roadmap.id === roadmapId
            ? { ...roadmap, tasks: updated.tasks, progress: updated.progress }
            : roadmap,
        ),
      );
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not update task progress.",
      );
    } finally {
      setBusyTask(null);
    }
  }

  async function handleDeleteResume(resumeId: number) {
    if (!token) return;
    if (!window.confirm("Delete this saved CV? Roadmaps linked to it will be kept.")) {
      return;
    }
    setBusyResume(resumeId);
    setError("");
    try {
      await apiDeleteResume(token, resumeId);
      setResumes((current) => current.filter((item) => item.id !== resumeId));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not delete CV.");
    } finally {
      setBusyResume(null);
    }
  }

  if (loading || (!user && !error)) {
    return (
      <main className="flex flex-1 items-center justify-center bg-gray-50 p-6 text-gray-600">
        Loading your dashboard…
      </main>
    );
  }

  if (!user) return null;

  return (
    <main className="flex-1 bg-gray-50 px-4 py-10 sm:px-6">
      <div className="mx-auto max-w-5xl space-y-8">
        <header className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">
              Welcome, {user.name}
            </h1>
            <p className="mt-1 text-sm text-gray-600">{user.email}</p>
          </div>
          <div className="flex flex-wrap gap-3">
            <Link
              href="/upload-cv"
              className="rounded-lg bg-[#2563EB] px-4 py-2 text-sm font-semibold text-white hover:opacity-90"
            >
              Upload New CV
            </Link>
            <Link
              href="/account"
              className="rounded-lg border border-gray-300 bg-white px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50"
            >
              Account Settings
            </Link>
          </div>
        </header>

        {error && (
          <p
            role="alert"
            className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
          >
            {error}
          </p>
        )}

        <section className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
          <div className="flex items-center justify-between gap-3">
            <h2 className="text-xl font-semibold text-gray-900">
              Saved CVs ({resumes.length})
            </h2>
          </div>

          {fetching ? (
            <p className="mt-4 text-sm text-gray-600">Loading saved CVs…</p>
          ) : resumes.length === 0 ? (
            <div className="mt-4 rounded-lg border border-dashed border-gray-300 bg-gray-50 p-6 text-center">
              <p className="text-sm text-gray-600">
                You haven&apos;t uploaded any CVs yet.
              </p>
              <Link
                href="/upload-cv"
                className="mt-3 inline-block text-sm font-medium text-[#2563EB] hover:underline"
              >
                Upload your first CV
              </Link>
            </div>
          ) : (
            <ul className="mt-4 space-y-3">
              {resumes.map((resume) => (
                <li
                  key={resume.id}
                  className="rounded-lg border border-gray-200 p-4"
                >
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <h3 className="font-semibold text-gray-900">
                        {resume.filename}
                      </h3>
                      <p className="text-xs text-gray-500">
                        Uploaded {formatDate(resume.created_at)} ·{" "}
                        {resume.skills_count} skills detected
                      </p>
                    </div>
                    <button
                      type="button"
                      disabled={busyResume === resume.id}
                      onClick={() => handleDeleteResume(resume.id)}
                      className="rounded border border-red-200 px-3 py-1 text-xs font-medium text-red-700 hover:bg-red-50 disabled:opacity-50"
                    >
                      {busyResume === resume.id ? "Deleting…" : "Delete"}
                    </button>
                  </div>
                  {resume.skills.length > 0 && (
                    <ul className="mt-3 flex flex-wrap gap-2">
                      {resume.skills.slice(0, 12).map((skill) => (
                        <li
                          key={skill}
                          className="rounded-full bg-blue-50 px-3 py-1 text-xs text-blue-800"
                        >
                          {skill}
                        </li>
                      ))}
                      {resume.skills.length > 12 && (
                        <li className="rounded-full bg-gray-100 px-3 py-1 text-xs text-gray-600">
                          +{resume.skills.length - 12} more
                        </li>
                      )}
                    </ul>
                  )}
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
          <h2 className="text-xl font-semibold text-gray-900">
            Learning Roadmaps &amp; Progress ({roadmaps.length})
          </h2>

          {fetching ? (
            <p className="mt-4 text-sm text-gray-600">Loading roadmaps…</p>
          ) : roadmaps.length === 0 ? (
            <p className="mt-4 text-sm text-gray-600">
              No roadmaps saved yet. Upload a CV to generate a personalized
              learning plan.
            </p>
          ) : (
            <div className="mt-4 space-y-6">
              {roadmaps.map((roadmap) => (
                <article
                  key={roadmap.id}
                  className="rounded-lg border border-gray-200 p-4"
                >
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <h3 className="font-semibold text-gray-900">
                        {roadmap.job_title ?? "Target Role"}
                        {roadmap.job_company ? ` · ${roadmap.job_company}` : ""}
                      </h3>
                      <p className="text-xs text-gray-500">
                        Created {formatDate(roadmap.created_at)}
                        {roadmap.resume_filename
                          ? ` · From ${roadmap.resume_filename}`
                          : ""}
                      </p>
                    </div>
                    <p className="text-sm font-semibold text-gray-900">
                      {roadmap.progress.progress_percentage}% complete (
                      {roadmap.progress.completed_tasks_count}/
                      {roadmap.progress.total_tasks})
                    </p>
                  </div>

                  <div className="mt-3 h-2 w-full overflow-hidden rounded-full bg-gray-100">
                    <div
                      className="h-full rounded-full bg-[#2563EB] transition-all"
                      style={{
                        width: `${Math.min(100, Math.max(0, roadmap.progress.progress_percentage))}%`,
                      }}
                    />
                  </div>

                  {roadmap.tasks.length > 0 && (
                    <ul className="mt-4 divide-y divide-gray-100">
                      {roadmap.tasks.map((task) => (
                        <li
                          key={task.id}
                          className="flex flex-wrap items-center justify-between gap-3 py-2.5 text-sm"
                        >
                          <span
                            className={
                              task.completed
                                ? "text-gray-500 line-through"
                                : "text-gray-900"
                            }
                          >
                            <strong className="font-medium">
                              {task.skill_name}:
                            </strong>{" "}
                            {task.title}
                          </span>
                          <button
                            type="button"
                            disabled={Boolean(task.completed) || busyTask !== null}
                            onClick={() => handleCompleteTask(roadmap.id, task.id)}
                            className="rounded border border-gray-300 px-3 py-1 text-xs font-medium text-gray-700 hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-50"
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
                  )}
                </article>
              ))}
            </div>
          )}
        </section>
      </div>
    </main>
  );
}
