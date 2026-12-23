"use client";

import { useTheme } from "next-themes";
import { signOut, useSession } from "next-auth/react";
import { Github, LogOut, Monitor, Moon, Sun } from "lucide-react";
import { Header } from "@/components/layout/Header";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Separator } from "@/components/ui/separator";
import { cn } from "@/lib/utils";
import { setAppToken } from "@/lib/api";

const THEMES = [
  { value: "light", label: "Light", icon: Sun },
  { value: "dark", label: "Dark", icon: Moon },
  { value: "system", label: "System", icon: Monitor },
];

export default function SettingsPage() {
  const { theme, setTheme } = useTheme();
  const { data: session } = useSession();
  const user = session?.user;

  return (
    <>
      <Header
        breadcrumbs={[{ label: "Dashboard", href: "/dashboard" }, { label: "Settings" }]}
      />
      <main className="flex-1 space-y-6 p-4 md:p-8">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Settings</h1>
          <p className="text-sm text-muted-foreground">
            Manage your profile, appearance and connected account.
          </p>
        </div>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Profile</CardTitle>
          </CardHeader>
          <CardContent className="flex items-center gap-4">
            <Avatar className="h-14 w-14">
              {user?.image ? <AvatarImage src={user.image} alt={user.name ?? ""} /> : null}
              <AvatarFallback>{user?.name?.[0]?.toUpperCase() ?? "U"}</AvatarFallback>
            </Avatar>
            <div>
              <div className="font-medium">{user?.name ?? "GitHub user"}</div>
              <div className="text-sm text-muted-foreground">{user?.email ?? "—"}</div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Connected accounts</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center justify-between rounded-lg border p-3">
              <div className="flex items-center gap-3">
                <Github className="h-5 w-5" />
                <div>
                  <div className="text-sm font-medium">GitHub</div>
                  <div className="text-xs text-muted-foreground">
                    Connected as {user?.name ?? "you"}
                  </div>
                </div>
              </div>
              <span className="rounded-md bg-emerald-500/10 px-2 py-1 text-xs font-medium text-emerald-600 dark:text-emerald-400">
                Active
              </span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Appearance</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex gap-2">
              {THEMES.map((t) => {
                const Icon = t.icon;
                return (
                  <Button
                    key={t.value}
                    variant={theme === t.value ? "default" : "outline"}
                    onClick={() => setTheme(t.value)}
                    className={cn("flex-1")}
                  >
                    <Icon className="h-4 w-4" />
                    {t.label}
                  </Button>
                );
              })}
            </div>
          </CardContent>
        </Card>

        <Separator />

        <Button
          variant="destructive"
          onClick={() => {
            setAppToken(null);
            signOut({ callbackUrl: "/" });
          }}
        >
          <LogOut className="h-4 w-4" />
          Sign out
        </Button>
      </main>
    </>
  );
}
