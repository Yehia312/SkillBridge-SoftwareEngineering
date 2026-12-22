import Link from "next/link";

const links = [
  { href: "/", label: "Home" },
  { href: "/login", label: "Login" },
  { href: "/register", label: "Register" },
  { href: "/upload-cv", label: "Upload CV" },
];

export default function Navbar() {
  return (
    <nav className="flex items-center justify-between border-b border-gray-200 bg-white px-6 py-4">
      <Link href="/" className="text-xl font-bold text-[#2563EB]">
        SkillBridge
      </Link>
      <ul className="flex gap-4 text-sm text-gray-700 sm:gap-6">
        {links.map((link) => (
          <li key={link.href}>
            <Link href={link.href} className="hover:text-[#2563EB]">
              {link.label}
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}
