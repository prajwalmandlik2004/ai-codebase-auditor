import { Brain, Network, ShieldAlert, Wand2 } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";

const FEATURES = [
  {
    icon: Brain,
    title: "Smart Analysis",
    description:
      "Multi-pass GPT-4o review detects god classes, long functions, feature envy, and duplicated logic with concrete suggestions.",
    color: "text-sky-500",
  },
  {
    icon: Network,
    title: "Dependency Graphing",
    description:
      "Every file and import is mapped into a Neo4j graph and rendered as an interactive D3 force-directed visualization.",
    color: "text-emerald-500",
  },
  {
    icon: Wand2,
    title: "Auto-Refactoring",
    description:
      "Select findings and let the engine generate a minimal, safe fix — preview the diff and push a pull request to GitHub.",
    color: "text-violet-500",
  },
  {
    icon: ShieldAlert,
    title: "Security Scanning",
    description:
      "Catches SQL injection, XSS, path traversal, hardcoded secrets, and unsafe eval/exec — annotated with CWE identifiers.",
    color: "text-red-500",
  },
];

export function Features() {
  return (
    <section className="container py-20">
      <div className="mx-auto max-w-2xl text-center">
        <h2 className="text-3xl font-bold tracking-tight">
          Everything you need to ship healthier code
        </h2>
        <p className="mt-4 text-muted-foreground">
          A full static-analysis pipeline wrapped in a polished dashboard.
        </p>
      </div>
      <div className="mt-12 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
        {FEATURES.map((feature) => {
          const Icon = feature.icon;
          return (
            <Card key={feature.title} className="transition-shadow hover:shadow-md">
              <CardContent className="pt-6">
                <div className="mb-4 inline-flex rounded-lg border bg-muted/50 p-3">
                  <Icon className={`h-6 w-6 ${feature.color}`} />
                </div>
                <h3 className="font-semibold">{feature.title}</h3>
                <p className="mt-2 text-sm text-muted-foreground">
                  {feature.description}
                </p>
              </CardContent>
            </Card>
          );
        })}
      </div>
    </section>
  );
}
