import { Navigate, Outlet, useLocation } from "react-router-dom";

import { useAuth } from "./AuthProvider";
import { LoadingState } from "../components/ui/LoadingState";
import { normalizeRole } from "../utils/roles";

interface ProtectedRouteProps {
  allowedRoles?: string[];
}

export function ProtectedRoute({ allowedRoles }: ProtectedRouteProps) {
  const { user, isAuthenticated, isLoading } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return <LoadingState message="Checking secure session..." />;
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace state={{ from: location }} />;
  }

  if (allowedRoles && user) {
    const role = normalizeRole(user.role);
    const allowed = allowedRoles.map((item) => normalizeRole(item));
    if (!allowed.includes(role)) {
      return <Navigate to="/not-authorized" replace />;
    }
  }

  return <Outlet />;
}
