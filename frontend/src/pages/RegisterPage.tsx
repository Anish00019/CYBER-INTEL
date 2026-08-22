import { FormEvent, useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";

import { registerCitizen } from "../api/auth";
import { parseApiError } from "../api/client";
import { useAuth } from "../auth/AuthProvider";
import { Alert } from "../components/ui/Alert";
import { Button } from "../components/ui/Button";
import { Card, CardBody } from "../components/ui/Card";
import { Input, Label } from "../components/ui/Input";

export function RegisterPage() {
  const { isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ full_name: "", email: "", phone_number: "", password: "" });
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
      await registerCitizen({
        ...form,
        phone_number: form.phone_number || null,
      });
      navigate("/login", { replace: true, state: { message: "Registration successful. Please login." } });
    } catch (apiError) {
      setError(parseApiError(apiError, "Unable to register. Please check the highlighted fields.").message);
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-slate-950 px-4 py-12 text-slate-100">
      <Card className="w-full max-w-lg">
        <CardBody>
          <p className="text-sm font-semibold uppercase tracking-[0.25em] text-cyan-300">Citizen registration</p>
          <h1 className="mt-3 text-3xl font-bold text-white">Create your CYBER-INTEL account</h1>
          <p className="mt-2 text-sm text-slate-400">Registration creates a citizen account only.</p>

          {error ? <div className="mt-6"><Alert variant="error">{error}</Alert></div> : null}

          <form className="mt-6 space-y-5" onSubmit={handleSubmit}>
            <div>
              <Label htmlFor="full_name">Full name</Label>
              <Input id="full_name" required minLength={2} value={form.full_name} onChange={(event) => setForm((current) => ({ ...current, full_name: event.target.value }))} />
            </div>
            <div>
              <Label htmlFor="email">Email</Label>
              <Input id="email" type="email" required value={form.email} onChange={(event) => setForm((current) => ({ ...current, email: event.target.value }))} />
            </div>
            <div>
              <Label htmlFor="phone_number">Phone number</Label>
              <Input id="phone_number" value={form.phone_number} onChange={(event) => setForm((current) => ({ ...current, phone_number: event.target.value }))} />
            </div>
            <div>
              <Label htmlFor="password">Password</Label>
              <Input id="password" type="password" required minLength={8} value={form.password} onChange={(event) => setForm((current) => ({ ...current, password: event.target.value }))} />
              <p className="mt-2 text-xs text-slate-500">Minimum 8 characters with at least one letter and one number.</p>
            </div>
            <Button type="submit" fullWidth disabled={isSubmitting}>
              {isSubmitting ? "Creating account..." : "Register"}
            </Button>
          </form>

          <p className="mt-6 text-center text-sm text-slate-400">
            Already registered? <Link className="font-semibold text-cyan-300 hover:text-cyan-200" to="/login">Login</Link>
          </p>
        </CardBody>
      </Card>
    </main>
  );
}
