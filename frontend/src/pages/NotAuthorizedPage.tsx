import { Link } from "react-router-dom";

import { Alert } from "../components/ui/Alert";
import { Button } from "../components/ui/Button";

export function NotAuthorizedPage() {
  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <Alert variant="error" title="Access denied">
        Your current role does not have permission to access this page.
      </Alert>
      <Link to="/dashboard">
        <Button variant="secondary">Return to dashboard</Button>
      </Link>
    </div>
  );
}
