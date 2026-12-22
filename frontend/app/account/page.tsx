"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";
import { useAuth } from "../../components/AuthProvider";
import {
  apiChangePassword,
  apiDeleteAccount,
  apiUpdateProfile,
} from "../../lib/api";

export default function AccountPage() {
  const router = useRouter();
  const { user, token, loading, updateSession, clearSession } = useAuth();

  const [draftName, setDraftName] = useState<string | null>(null);
  const [draftEmail, setDraftEmail] = useState<string | null>(null);
  const name = draftName ?? user?.name ?? "";
  const email = draftEmail ?? user?.email ?? "";
  const [profileMsg, setProfileMsg] = useState("");
  const [profileErr, setProfileErr] = useState("");
  const [savingProfile, setSavingProfile] = useState(false);

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmNewPassword, setConfirmNewPassword] = useState("");
  const [pwMsg, setPwMsg] = useState("");
  const [pwErr, setPwErr] = useState("");
  const [savingPw, setSavingPw] = useState(false);

  const [deletePassword, setDeletePassword] = useState("");
  const [deleteErr, setDeleteErr] = useState("");
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    if (!loading && !user) {
      router.replace("/login?next=/account");
    }
  }, [loading, user, router]);

  async function handleProfileSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!token) return;
    setProfileMsg("");
    setProfileErr("");

    if (!name.trim()) {
      setProfileErr("Name cannot be empty.");
      return;
    }
    if (!email.trim() || !email.includes("@")) {
      setProfileErr("Please enter a valid email address.");
      return;
    }

    setSavingProfile(true);
    try {
      const updated = await apiUpdateProfile(
        token,
        name.trim(),
        email.trim().toLowerCase(),
      );
      updateSession(token, updated);
      setDraftName(null);
      setDraftEmail(null);
      setProfileMsg("Profile updated.");
    } catch (err) {
      setProfileErr(
        err instanceof Error ? err.message : "Could not update profile.",
      );
    } finally {
      setSavingProfile(false);
    }
  }

  async function handlePasswordSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!token) return;
    setPwMsg("");
    setPwErr("");

    if (!currentPassword) {
      setPwErr("Please enter your current password.");
      return;
    }
    if (newPassword.length < 8) {
      setPwErr("New password must be at least 8 characters long.");
      return;
    }
    if (newPassword !== confirmNewPassword) {
      setPwErr("New passwords do not match.");
      return;
    }

    setSavingPw(true);
    try {
      const data = await apiChangePassword(token, currentPassword, newPassword);
      updateSession(data.access_token);
      setCurrentPassword("");
      setNewPassword("");
      setConfirmNewPassword("");
      setPwMsg("Password updated. Other active sessions were signed out.");
    } catch (err) {
      setPwErr(
        err instanceof Error ? err.message : "Could not update password.",
      );
    } finally {
      setSavingPw(false);
    }
  }

  async function handleDeleteAccount(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!token) return;
    setDeleteErr("");

    if (!deletePassword) {
      setDeleteErr("Enter your password to confirm account deletion.");
      return;
    }
    if (
      !window.confirm(
        "Permanently delete your account, saved CVs, and learning roadmaps? This cannot be undone.",
      )
    ) {
      return;
    }

    setDeleting(true);
    try {
      await apiDeleteAccount(token, deletePassword);
      clearSession();
      router.push("/");
    } catch (err) {
      setDeleteErr(
        err instanceof Error ? err.message : "Could not delete account.",
      );
    } finally {
      setDeleting(false);
    }
  }

  if (loading || !user) {
    return (
      <main className="flex flex-1 items-center justify-center bg-gray-50 p-6 text-gray-600">
        Loading account settings…
      </main>
    );
  }

  return (
    <main className="flex-1 bg-gray-50 px-4 py-10 sm:px-6">
      <div className="mx-auto max-w-2xl space-y-6">
        <div className="flex items-center justify-between gap-3">
          <h1 className="text-2xl font-bold text-gray-900">Account Settings</h1>
          <Link
            href="/dashboard"
            className="text-sm font-medium text-[#2563EB] hover:underline"
          >
            ← Back to Dashboard
          </Link>
        </div>

        <section className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
          <h2 className="text-lg font-semibold text-gray-900">Profile</h2>
          <form onSubmit={handleProfileSubmit} className="mt-4 space-y-4">
            <div>
              <label
                htmlFor="account-name"
                className="block text-sm font-medium text-gray-700"
              >
                Full name
              </label>
              <input
                id="account-name"
                type="text"
                value={name}
                onChange={(event) => setDraftName(event.target.value)}
                required
                className="mt-1 w-full rounded-lg border border-gray-300 px-3 py-2 text-gray-900 outline-none focus:border-[#2563EB] focus:ring-2 focus:ring-blue-100"
              />
            </div>

            <div>
              <label
                htmlFor="account-email"
                className="block text-sm font-medium text-gray-700"
              >
                Email address
              </label>
              <input
                id="account-email"
                type="email"
                value={email}
                onChange={(event) => setDraftEmail(event.target.value)}
                required
                className="mt-1 w-full rounded-lg border border-gray-300 px-3 py-2 text-gray-900 outline-none focus:border-[#2563EB] focus:ring-2 focus:ring-blue-100"
              />
            </div>

            {profileErr && (
              <p role="alert" className="text-sm text-red-700">
                {profileErr}
              </p>
            )}
            {profileMsg && (
              <p aria-live="polite" className="text-sm text-green-700">
                {profileMsg}
              </p>
            )}

            <button
              type="submit"
              disabled={savingProfile}
              className="rounded-lg bg-[#2563EB] px-4 py-2 text-sm font-semibold text-white hover:opacity-90 disabled:opacity-50"
            >
              {savingProfile ? "Saving…" : "Save changes"}
            </button>
          </form>
        </section>

        <section className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
          <h2 className="text-lg font-semibold text-gray-900">
            Change password
          </h2>
          <form onSubmit={handlePasswordSubmit} className="mt-4 space-y-4">
            <div>
              <label
                htmlFor="current-password"
                className="block text-sm font-medium text-gray-700"
              >
                Current password
              </label>
              <input
                id="current-password"
                type="password"
                autoComplete="current-password"
                value={currentPassword}
                onChange={(event) => setCurrentPassword(event.target.value)}
                required
                className="mt-1 w-full rounded-lg border border-gray-300 px-3 py-2 text-gray-900 outline-none focus:border-[#2563EB] focus:ring-2 focus:ring-blue-100"
              />
            </div>

            <div>
              <label
                htmlFor="new-password"
                className="block text-sm font-medium text-gray-700"
              >
                New password
              </label>
              <input
                id="new-password"
                type="password"
                autoComplete="new-password"
                value={newPassword}
                onChange={(event) => setNewPassword(event.target.value)}
                required
                minLength={8}
                className="mt-1 w-full rounded-lg border border-gray-300 px-3 py-2 text-gray-900 outline-none focus:border-[#2563EB] focus:ring-2 focus:ring-blue-100"
              />
            </div>

            <div>
              <label
                htmlFor="confirm-new-password"
                className="block text-sm font-medium text-gray-700"
              >
                Confirm new password
              </label>
              <input
                id="confirm-new-password"
                type="password"
                autoComplete="new-password"
                value={confirmNewPassword}
                onChange={(event) => setConfirmNewPassword(event.target.value)}
                required
                className="mt-1 w-full rounded-lg border border-gray-300 px-3 py-2 text-gray-900 outline-none focus:border-[#2563EB] focus:ring-2 focus:ring-blue-100"
              />
            </div>

            {pwErr && (
              <p role="alert" className="text-sm text-red-700">
                {pwErr}
              </p>
            )}
            {pwMsg && (
              <p aria-live="polite" className="text-sm text-green-700">
                {pwMsg}
              </p>
            )}

            <button
              type="submit"
              disabled={savingPw}
              className="rounded-lg bg-[#2563EB] px-4 py-2 text-sm font-semibold text-white hover:opacity-90 disabled:opacity-50"
            >
              {savingPw ? "Updating…" : "Update password"}
            </button>
          </form>
        </section>

        <section className="rounded-xl border border-red-200 bg-white p-6 shadow-sm">
          <h2 className="text-lg font-semibold text-red-700">Danger zone</h2>
          <p className="mt-1 text-sm text-gray-600">
            Deleting your account permanently removes your profile, saved CVs,
            roadmaps, and task progress.
          </p>
          <form onSubmit={handleDeleteAccount} className="mt-4 space-y-4">
            <div>
              <label
                htmlFor="delete-password"
                className="block text-sm font-medium text-gray-700"
              >
                Confirm with your password
              </label>
              <input
                id="delete-password"
                type="password"
                autoComplete="current-password"
                value={deletePassword}
                onChange={(event) => setDeletePassword(event.target.value)}
                required
                className="mt-1 w-full rounded-lg border border-gray-300 px-3 py-2 text-gray-900 outline-none focus:border-red-500 focus:ring-2 focus:ring-red-100"
              />
            </div>

            {deleteErr && (
              <p role="alert" className="text-sm text-red-700">
                {deleteErr}
              </p>
            )}

            <button
              type="submit"
              disabled={deleting}
              className="rounded-lg bg-red-600 px-4 py-2 text-sm font-semibold text-white hover:bg-red-700 disabled:opacity-50"
            >
              {deleting ? "Deleting…" : "Delete account"}
            </button>
          </form>
        </section>
      </div>
    </main>
  );
}
