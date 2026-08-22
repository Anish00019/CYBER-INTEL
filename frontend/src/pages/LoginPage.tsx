import { FormEvent, useState } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";

import { useAuth } from "../auth/AuthProvider";
import { parseApiError } from "../api/client";
import { Alert } from "../components/ui/Alert";
import { Button } from "../components/ui/Button";
import { Card, CardBody } from "../components/ui/Card";
import { Input, Label } from "../components/ui/Input";

interface LocationState {
  from?: { pathname?: string };
  message?: string;
}

export function LoginPage() {
  const { login, isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const state = location.state as LocationState | null;
  const redirectTo = state?.from?.pathname ?? "/dashboard";

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  if (isAuthenticated) {
    return <Navigate to="/dashboard" replace />;
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setIsSubmitting(true);
    try {
      await login({ email, password });
      navigate(redirectTo, { replace: true });
    } catch (apiError) {
      setError(parseApiError(apiError, "Unable to login. Please verify your credentials.").message);
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-slate-950 px-4 py-12 text-slate-100">
      <Card className="w-full max-w-md">
        <CardBody>
          <p className="text-sm font-semibold uppercase tracking-[0.25em] text-cyan-300">CYBER-INTEL</p>
          <h1 className="mt-3 text-3xl font-bold text-white">Secure login</h1>
          <p className="mt-2 text-sm text-slate-400">Access the complaint intelligence console.</p>

          {state?.message ? <div className="mt-6"><Alert variant="success">{state.message}</Alert></div> : null}
          {error ? <div className="mt-6"><Alert variant="error">{error}</Alert></div> : null}

          <form className="mt-6 space-y-5" onSubmit={handleSubmit}>
            <div>
              <Label htmlFor="email">Email</Label>
              <Input id="email" type="email" autoComplete="email" required value={email} onChange={(event) => setEmail(event.target.value)} />
            </div>
            <div>
              <Label htmlFor="password">Password</Label>
              <Input id="password" type="password" autoComplete="current-password" required value={password} onChange={(event) => setPassword(event.target.value)} />
            </div>
            <Button type="submit" fullWidth disabled={isSubmitting}>
              {isSubmitting ? "Signing in..." : "Login"}
            </Button>
          </form>

          <p className="mt-6 text-center text-sm text-slate-400">
            New citizen user? <Link className="font-semibold text-cyan-300 hover:text-cyan-200" to="/register">Create an account</Link>
          </p>
        </CardBody>
      </Card>
    </main>
  );
}
