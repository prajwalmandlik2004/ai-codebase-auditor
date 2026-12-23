"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useSession } from "next-auth/react";
import { Loader2 } from "lucide-react";
import { setAppToken } from "@/lib/api";

/**
 * Post-OAuth landing page. NextAuth handles the GitHub callback at /api/auth/callback/github and
 * sets the session (including our backend app token). Here we sync that token into the API client
 * and forward the user to the dashboard.
 */
export default function CallbackPage() {
  const router = useRouter();
  const { data: session, status } = useSession();

  useEffect(() => {
    if (status === "loading") return;
    if (status === "unauthenticated") {
      router.replace("/auth/login");
      return;
    }
    const token = (session as unknown as Record<string, unknown> | null)
      ?.appToken as string | undefined;
    if (token) setAppToken(token);
    router.replace("/dashboard");
  }, [session, status, router]);

  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-3">
      <Loader2 className="h-8 w-8 animate-spin text-primary" />
      <p className="text-sm text-muted-foreground">Completing sign-in…</p>
    </div>
  );
}
