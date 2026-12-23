"use client";

import { useState } from "react";
import { Github, Loader2, Plus } from "lucide-react";
import { api, type ApiError } from "@/lib/api";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import type { Repo } from "@/types";

export function ConnectRepoModal({ onConnected }: { onConnected?: () => void }) {
  const [open, setOpen] = useState(false);
  const [value, setValue] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const connect = async () => {
    setError(null);
    const trimmed = value.trim();
    if (!trimmed) {
      setError("Enter a GitHub URL or owner/repo");
      return;
    }
    setLoading(true);
    try {
      const body = trimmed.includes("github.com")
        ? { github_repo_url: trimmed }
        : trimmed.includes("/")
        ? { owner: trimmed.split("/")[0], repo: trimmed.split("/")[1] }
        : { github_repo_url: trimmed };
      await api.post<Repo>("/repos/connect", body);
      setValue("");
      setOpen(false);
      onConnected?.();
    } catch (err) {
      setError((err as ApiError).message ?? "Failed to connect repository");
    } finally {
      setLoading(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button>
          <Plus className="h-4 w-4" />
          Connect Repository
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Github className="h-5 w-5" />
            Connect a GitHub repository
          </DialogTitle>
          <DialogDescription>
            Paste a repository URL or type <code>owner/repo</code>. You must have access to it.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-2 py-2">
          <Label htmlFor="repo-input">Repository</Label>
          <Input
            id="repo-input"
            placeholder="https://github.com/acme/api  or  acme/api"
            value={value}
            onChange={(e) => setValue(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && connect()}
            autoFocus
          />
          {error && <p className="text-sm text-red-500">{error}</p>}
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={() => setOpen(false)} disabled={loading}>
            Cancel
          </Button>
          <Button onClick={connect} disabled={loading}>
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Plus className="h-4 w-4" />}
            Connect
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
