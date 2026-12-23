"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import { ArrowRight, Github } from "lucide-react";
import { Button } from "@/components/ui/button";

const CODE_LINES = [
  { text: "$ auditor scan github.com/acme/api", cls: "text-emerald-400" },
  { text: "→ parsing 248 files (python, ts)…", cls: "text-muted-foreground" },
  { text: "→ building dependency graph…", cls: "text-muted-foreground" },
  { text: "✓ 3 circular dependencies found", cls: "text-amber-400" },
  { text: "✓ 2 SQL injection risks (CWE-89)", cls: "text-red-400" },
  { text: "✓ health score: 78/100", cls: "text-sky-400" },
];

export function Hero() {
  return (
    <section className="relative overflow-hidden border-b">
      <div
        className="pointer-events-none absolute inset-0 -z-10 opacity-60 [mask-image:radial-gradient(ellipse_at_center,black,transparent_70%)]"
        style={{
          backgroundImage:
            "linear-gradient(to right, hsl(var(--border)) 1px, transparent 1px), linear-gradient(to bottom, hsl(var(--border)) 1px, transparent 1px)",
          backgroundSize: "40px 40px",
        }}
      />
      <div className="container grid items-center gap-12 py-20 lg:grid-cols-2 lg:py-28">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
        >
          <div className="mb-4 inline-flex items-center rounded-full border bg-card px-3 py-1 text-xs font-medium text-muted-foreground">
            Powered by GPT-4o · tree-sitter · Neo4j
          </div>
          <h1 className="text-4xl font-bold tracking-tight sm:text-5xl lg:text-6xl">
            AI-Powered{" "}
            <span className="bg-gradient-to-r from-sky-500 to-emerald-500 bg-clip-text text-transparent">
              Codebase Auditor
            </span>
          </h1>
          <p className="mt-6 max-w-xl text-lg text-muted-foreground">
            Connect a GitHub repository and get a deep, multi-pass analysis: code smells,
            vulnerabilities, dead code, and circular dependencies — visualized on an interactive
            dependency graph, with one-click refactoring PRs.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Button asChild size="lg">
              <Link href="/auth/login">
                <Github className="h-5 w-5" />
                Connect GitHub
              </Link>
            </Button>
            <Button asChild size="lg" variant="outline">
              <Link href="#how-it-works">
                How it works <ArrowRight className="h-4 w-4" />
              </Link>
            </Button>
          </div>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, scale: 0.95 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.6, delay: 0.2 }}
          className="animate-float"
        >
          <div className="overflow-hidden rounded-xl border bg-card shadow-2xl">
            <div className="flex items-center gap-1.5 border-b bg-muted/50 px-4 py-3">
              <span className="h-3 w-3 rounded-full bg-red-400" />
              <span className="h-3 w-3 rounded-full bg-amber-400" />
              <span className="h-3 w-3 rounded-full bg-emerald-400" />
              <span className="ml-3 text-xs text-muted-foreground">auditor — zsh</span>
            </div>
            <div className="space-y-2 p-5 font-mono text-sm">
              {CODE_LINES.map((line, i) => (
                <motion.div
                  key={i}
                  initial={{ opacity: 0, x: -8 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: 0.5 + i * 0.25 }}
                  className={line.cls}
                >
                  {line.text}
                </motion.div>
              ))}
              <span className="inline-block h-4 w-2 cursor-blink bg-foreground align-middle" />
            </div>
          </div>
        </motion.div>
      </div>
    </section>
  );
}
