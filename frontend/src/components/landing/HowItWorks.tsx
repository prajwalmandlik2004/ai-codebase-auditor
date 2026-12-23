import { GitBranch, ScanSearch, GitPullRequest } from "lucide-react";

const STEPS = [
  {
    icon: GitBranch,
    title: "1. Connect",
    description:
      "Sign in with GitHub and connect any repository you can access — public or private.",
  },
  {
    icon: ScanSearch,
    title: "2. Analyze",
    description:
      "We clone, parse the AST, build a dependency graph, and run multi-pass GPT-4o analysis with live progress.",
  },
  {
    icon: GitPullRequest,
    title: "3. Fix",
    description:
      "Review findings, generate minimal refactors, preview the diff, and open a pull request — all in one place.",
  },
];

export function HowItWorks() {
  return (
    <section id="how-it-works" className="border-y bg-muted/30 py-20">
      <div className="container">
        <div className="mx-auto max-w-2xl text-center">
          <h2 className="text-3xl font-bold tracking-tight">How it works</h2>
          <p className="mt-4 text-muted-foreground">
            From connection to pull request in three steps.
          </p>
        </div>
        <div className="relative mt-14 grid gap-10 md:grid-cols-3">
          <div className="absolute left-0 right-0 top-7 hidden h-px bg-border md:block" />
          {STEPS.map((step) => {
            const Icon = step.icon;
            return (
              <div key={step.title} className="relative text-center">
                <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-full border bg-background shadow-sm">
                  <Icon className="h-6 w-6 text-primary" />
                </div>
                <h3 className="mt-5 text-lg font-semibold">{step.title}</h3>
                <p className="mx-auto mt-2 max-w-xs text-sm text-muted-foreground">
                  {step.description}
                </p>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
