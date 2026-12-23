import NextAuth from "next-auth";
import GitHub from "next-auth/providers/github";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

/**
 * NextAuth v5 configuration with GitHub OAuth.
 *
 * On sign-in we forward the GitHub access token to our FastAPI backend, which creates/updates the
 * user and returns an application JWT. That JWT (``appToken``) is stored on the NextAuth token and
 * exposed on the session so the client can authenticate API requests.
 */
export const { handlers, signIn, signOut, auth } = NextAuth({
  providers: [
    GitHub({
      clientId: process.env.AUTH_GITHUB_ID ?? process.env.GITHUB_CLIENT_ID,
      clientSecret:
        process.env.AUTH_GITHUB_SECRET ?? process.env.GITHUB_CLIENT_SECRET,
      authorization: {
        params: { scope: "read:user user:email repo" },
      },
    }),
  ],
  session: { strategy: "jwt" },
  callbacks: {
    async jwt({ token, account }) {
      // ``account`` is only present on initial sign-in.
      if (account?.access_token) {
        token.githubAccessToken = account.access_token;
        try {
          const res = await fetch(`${API_BASE}/api/v1/auth/github`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ access_token: account.access_token }),
          });
          if (res.ok) {
            const data = await res.json();
            token.appToken = data.access_token;
            token.appUser = data.user;
          }
        } catch {
          // Backend may be down during dev; session still works for OAuth identity.
        }
      }
      return token;
    },
    async session({ session, token }) {
      const mutable = session as unknown as Record<string, unknown>;
      mutable.appToken = token.appToken;
      mutable.appUser = token.appUser;
      return session;
    },
  },
  pages: {
    signIn: "/auth/login",
  },
});
