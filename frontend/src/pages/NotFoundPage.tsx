import { Link } from "react-router-dom";

import { Button } from "../components/ui/Button";
import { Card, CardBody } from "../components/ui/Card";

export function NotFoundPage() {
  return (
    <div className="flex min-h-[70vh] items-center justify-center">
      <Card className="max-w-xl">
        <CardBody className="text-center">
          <p className="text-sm font-semibold uppercase tracking-[0.25em] text-cyan-300">404</p>
          <h1 className="mt-3 text-3xl font-bold text-white">Page not found</h1>
          <p className="mt-3 text-slate-400">The requested CYBER-INTEL page does not exist.</p>
          <Link className="mt-6 inline-flex" to="/dashboard">
            <Button variant="secondary">Go to dashboard</Button>
          </Link>
        </CardBody>
      </Card>
    </div>
  );
}
