import { Link } from "react-router-dom";

import { Alert } from "../components/ui/Alert";
import { Button } from "../components/ui/Button";
import { Card, CardBody } from "../components/ui/Card";

interface UpcomingFeaturePageProps {
  title: string;
  step: string;
  description: string;
}

export function UpcomingFeaturePage({ title, step, description }: UpcomingFeaturePageProps) {
  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <p className="text-sm font-semibold uppercase tracking-[0.25em] text-cyan-300">Scheduled module</p>
        <h1 className="mt-2 text-3xl font-bold text-white">{title}</h1>
      </div>
      <Card>
        <CardBody className="space-y-5">
          <Alert variant="warning" title={`${step} not implemented yet`}>
            {description}
          </Alert>
          <p className="text-sm text-slate-400">
            This page intentionally does not display simulated data or inactive controls.
          </p>
          <Link to="/dashboard">
            <Button variant="secondary">Return to dashboard</Button>
          </Link>
        </CardBody>
      </Card>
    </div>
  );
}
