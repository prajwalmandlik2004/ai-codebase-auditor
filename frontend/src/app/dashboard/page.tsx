"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useSession } from "next-auth/react";
import { FolderGit2 } from "lucide-react";
import { api } from "@/lib/api";
import { Header } from "@/components/layout/Header";
import { StatsOverview } from "@/components/dashboard/StatsOverview";
import { RepoCard } from "@/components/dashboard/RepoCard";
import { RecentActivity } from "@/components/dashboard/RecentActivity";
import { ConnectRepoModal } from "@/components/dashboard/ConnectRepoModal";
import { Skeleton } from "@/components/ui/skeleton";
import type { Repo } from "@/types";

export default function DashboardPage() {
  const router = useRouter();
  const { status } = useSession();
  const [repos, setRepos] = useState<Repo[]>([]);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.get<Repo[]>("/repos");
      setRepos(res.data);
    } catch {
      setRepos([]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (status === "unauthenticated") {
      router.replace("/auth/login");
      return;
    }
    if (status === "authenticated") load();
  }, [status, load, router]);

  return (
    <>
      <Header breadcrumbs={[{ label: "Dashboard" }]} />
      <main className="flex-1 space-y-8 p-4 md:p-8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-bold tracking-tight">Dashboard</h1>
            <p className="text-sm text-muted-foreground">
              Connected repositories and audit health at a glance.
            </p>
          </div>
          <ConnectRepoModal onConnected={load} />
        </div>

        {loading ? (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {Array.from({ length: 4 }).map((_, i) => (
              <Skeleton key={i} className="h-28 rounded-xl" />
            ))}
          </div>
        ) : (
          <StatsOverview repos={repos} />
        )}

        <div className="grid gap-8 lg:grid-cols-3">
          <div className="lg:col-span-2">
            <h2 className="mb-4 text-lg font-semibold">Repositories</h2>
            {loading ? (
              <div className="grid gap-4 sm:grid-cols-2">
                {Array.from({ length: 4 }).map((_, i) => (
                  <Skeleton key={i} className="h-40 rounded-xl" />
                ))}
              </div>
            ) : repos.length === 0 ? (
              <div className="flex flex-col items-center justify-center rounded-xl border border-dashed py-16 text-center">
                <FolderGit2 className="h-10 w-10 text-muted-foreground" />
                <p className="mt-3 font-medium">No repositories connected yet</p>
                <p className="mb-4 text-sm text-muted-foreground">
                  Connect a GitHub repository to run your first audit.
                </p>
                <ConnectRepoModal onConnected={load} />
              </div>
            ) : (
              <div className="grid gap-4 sm:grid-cols-2">
                {repos.map((repo) => (
                  <RepoCard key={repo.id} repo={repo} onChanged={load} />
                ))}
              </div>
            )}
          </div>

          <div className="lg:col-span-1">
            <RecentActivity repos={repos} />
          </div>
        </div>
      </main>
    </>
  );
}
