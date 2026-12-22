import Link from "next/link";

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
