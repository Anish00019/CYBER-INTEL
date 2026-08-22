import { Link } from "react-router-dom";
import { ArrowRight, ShieldCheck } from "lucide-react";

import { useAuth } from "../auth/AuthProvider";
import { Button } from "../components/ui/Button";

export function LandingPage() {
  const { isAuthenticated } = useAuth();

  return (
    <main className="min-h-screen bg-slate-950 text-slate-100">
      <section className="mx-auto flex min-h-screen max-w-6xl flex-col justify-center px-6 py-16">
        <div className="mb-6 inline-flex w-fit items-center rounded-full border border-cyan-400/30 bg-cyan-400/10 px-4 py-2 text-sm font-medium text-cyan-200">
          Defensive cybersecurity intelligence prototype
        </div>

        <div className="grid gap-10 lg:grid-cols-[1.15fr_0.85fr] lg:items-center">
          <div>
            <p className="mb-4 text-sm font-semibold uppercase tracking-[0.35em] text-cyan-300">CYBER-INTEL</p>
            <h1 className="max-w-4xl text-4xl font-bold tracking-tight text-white sm:text-6xl">
              AI-Powered Cybercrime Complaint Intelligence & Routing System
            </h1>
            <p className="mt-6 max-w-2xl text-lg leading-8 text-slate-300">
              A secure complaint intake and investigator workflow platform. Current build supports
              authenticated citizen complaint submission, protected case viewing, and validated evidence upload.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              {isAuthenticated ? (
                <Link to="/dashboard">
                  <Button>
                    Open dashboard <ArrowRight className="ml-2" size={16} />
                  </Button>
                </Link>
              ) : (
                <>
                  <Link to="/login"><Button>Login</Button></Link>
                  <Link to="/register"><Button variant="secondary">Register as citizen</Button></Link>
                </>
              )}
            </div>
          </div>

          <div className="rounded-3xl border border-slate-800 bg-slate-900/80 p-6 shadow-glow">
            <ShieldCheck className="text-cyan-300" size={36} />
            <h2 className="mt-5 text-xl font-semibold text-white">Implemented in this frontend step</h2>
            <ul className="mt-5 space-y-4 text-slate-300">
              <li>Secure login, registration, logout, and profile view</li>
              <li>Citizen complaint creation and tracking</li>
              <li>Protected complaint details and evidence metadata</li>
              <li>Role-aware navigation based on the authenticated user</li>
            </ul>
            <p className="mt-6 rounded-2xl border border-amber-400/20 bg-amber-400/10 p-4 text-sm text-amber-100">
              Baseline AI classification, entity extraction, transparent risk scoring, and potentially related case detection are active. Other AI panels clearly show pending status until their real modules are implemented.
            </p>
          </div>
        </div>
      </section>
    </main>
  );
}
