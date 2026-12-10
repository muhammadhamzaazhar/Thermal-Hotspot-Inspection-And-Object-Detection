import { connection } from "next/server";
import { backendFetch, relay, unreachable } from "@/lib/backend";

export async function GET() {
  await connection();
  try {
    return relay(await backendFetch("/health"));
  } catch {
    return unreachable();
  }
}
