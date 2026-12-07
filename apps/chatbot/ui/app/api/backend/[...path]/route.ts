import { isAllowedRequestContext } from "../../request-context";

export const runtime = "nodejs";

async function proxy(
  req: Request,
  context: { params: Promise<{ path: string[] }> },
) {
  const language = req.headers
    .get("accept-language")
    ?.toLowerCase()
    .startsWith("en")
    ? "en"
    : "vi";
  if (!isAllowedRequestContext(req))
    return Response.json(
      {
        detail:
          language === "en"
            ? "Cross-origin request refused"
            : "Yêu cầu từ nguồn khác bị từ chối.",
      },
      { status: 403 },
    );
  const { path } = await context.params;
  if (
    path[0] !== "threads" &&
    !(path.length === 2 && path[0] === "graph" && path[1] === "example")
  )
    return new Response(null, { status: 404 });
  const base = (
    process.env.CHAT_BACKEND_URL || "http://127.0.0.1:8000"
  ).replace(/\/$/, "");
  try {
    const upstream = await fetch(
      `${base}/api/${path.map(encodeURIComponent).join("/")}${new URL(req.url).search}`,
      {
        method: req.method,
        headers: {
          "Content-Type": "application/json",
          "Accept-Language": language,
        },
        body:
          req.method === "GET" || req.method === "DELETE"
            ? undefined
            : await req.arrayBuffer(),
        cache: "no-store",
        signal: req.signal,
      },
    );
    return new Response(upstream.body, {
      status: upstream.status,
      headers: {
        "Content-Type":
          upstream.headers.get("content-type") || "application/json",
        "Cache-Control": "no-store",
        "X-Accel-Buffering": "no",
      },
    });
  } catch {
    return Response.json(
      {
        detail:
          language === "en"
            ? "Cannot connect to the chat server. Check that the backend is running."
            : "Không kết nối được máy chủ trò chuyện. Hãy kiểm tra backend đang chạy.",
      },
      { status: 502 },
    );
  }
}

export { proxy as GET, proxy as POST, proxy as PATCH, proxy as DELETE };
