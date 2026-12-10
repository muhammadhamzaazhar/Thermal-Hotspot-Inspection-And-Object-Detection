import { backendFetch, relay, unreachable } from "@/lib/backend";

export async function POST(request: Request) {
  let form: FormData;
  try {
    form = await request.formData();
  } catch {
    return Response.json({ detail: "Expected a multipart upload." }, { status: 400 });
  }

  try {
    return relay(await backendFetch("/inspect", { method: "POST", body: form }));
  } catch {
    return unreachable();
  }
}
