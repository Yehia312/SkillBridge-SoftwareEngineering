import { spawn } from "node:child_process";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const frontend = fileURLToPath(new URL("../", import.meta.url));
const root = fileURLToPath(new URL("../../", import.meta.url));
const children = [];
let stopping = false;

function stop(code = 0) {
  if (stopping) return;
  stopping = true;
  for (const child of children) child.kill();
  process.exitCode = code;
}

function launch(command, args, cwd) {
  const child = spawn(command, args, { cwd, stdio: "inherit" });
  children.push(child);
  child.on("error", (error) => {
    console.error(error.message);
    stop(1);
  });
  child.on("exit", (code) => stop(code ?? 1));
  return child;
}

async function apiReady() {
  try {
    const response = await fetch("http://127.0.0.1:8000/health", {
      signal: AbortSignal.timeout(1000),
    });
    return response.ok && (await response.json()).status === "ok";
  } catch {
    return false;
  }
}

process.on("SIGINT", () => stop());
process.on("SIGTERM", () => stop());

if (!(await apiReady())) {
  launch("uvicorn", ["backend.main:app", "--host", "127.0.0.1", "--port", "8000"], root);
  for (let attempt = 0; attempt < 60 && !stopping && !(await apiReady()); attempt++) {
    await new Promise((resolve) => setTimeout(resolve, 500));
  }
  if (!stopping && !(await apiReady())) {
    console.error("The SkillBridge API did not start. Install backend/requirements.txt and make uvicorn available on PATH.");
    stop(1);
  }
}

if (!stopping) {
  launch(process.execPath, [require.resolve("next/dist/bin/next"), "dev", ...process.argv.slice(2)], frontend);
}
