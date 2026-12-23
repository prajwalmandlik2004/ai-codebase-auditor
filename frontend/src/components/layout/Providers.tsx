"use client";

import * as React from "react";
import { SessionProvider, useSession } from "next-auth/react";
import { ThemeProvider } from "@/components/layout/ThemeProvider";
import { TooltipProvider } from "@/components/ui/tooltip";
import { setAppToken } from "@/lib/api";

/**
 * Syncs the application JWT from the NextAuth session into the axios client so all API requests
 * are authenticated. Runs on every session change.
 */
function TokenSync() {
  const { data: session } = useSession();
  React.useEffect(() => {
    const token = (session as unknown as Record<string, unknown> | null)
      ?.appToken as string | undefined;
    if (token) setAppToken(token);
  }, [session]);
  return null;
}

export function Providers({ children }: { children: React.ReactNode }) {
  return (
    <SessionProvider>
      <ThemeProvider
        attribute="class"
        defaultTheme="system"
        enableSystem
        disableTransitionOnChange
      >
        <TooltipProvider delayDuration={150}>
          <TokenSync />
          {children}
        </TooltipProvider>
      </ThemeProvider>
    </SessionProvider>
  );
}
