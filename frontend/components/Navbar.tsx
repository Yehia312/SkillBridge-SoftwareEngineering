"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useAuth } from "./AuthProvider";

export default function Navbar() {
  const router = useRouter();
  const { user, loading, logout } = useAuth();

  async function handleLogout() {
    await logout();
    router.push("/");
  }

  return (
    <nav className="flex flex-wrap items-center justify-between gap-4 border-b border-gray-200 bg-white px-6 py-4">
      <Link href="/" className="text-xl font-bold text-[#2563EB]">
        SkillBridge
      </Link>
      <ul className="flex flex-wrap items-center gap-4 text-sm text-gray-700 sm:gap-6">
        <li>
          <Link href="/" className="hover:text-[#2563EB]">
            Home
          </Link>
        </li>
        <li>
          <Link href="/upload-cv" className="hover:text-[#2563EB]">
            Upload CV
          </Link>
        </li>
        {!loading && user ? (
          <>
            <li>
              <Link href="/dashboard" className="hover:text-[#2563EB]">
                Dashboard
              </Link>
            </li>
            <li>
              <Link
                href="/account"
                className="font-medium text-gray-900 hover:text-[#2563EB]"
              >
                {user.name}
              </Link>
            </li>
            <li>
              <button
                type="button"
                onClick={handleLogout}
                className="rounded-lg border border-gray-300 px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-50"
              >
                Log out
              </button>
            </li>
          </>
        ) : (
          !loading && (
            <>
              <li>
                <Link href="/login" className="hover:text-[#2563EB]">
                  Login
                </Link>
              </li>
              <li>
                <Link
                  href="/register"
                  className="rounded-lg bg-[#2563EB] px-3.5 py-1.5 font-medium text-white hover:opacity-90"
                >
                  Register
                </Link>
              </li>
            </>
          )
        )}
      </ul>
    </nav>
  );
}
