import type { ReactNode } from "react";
import { Navigate, useLocation } from "react-router";
import { ApiError } from "@/api/client";
import { ErrorState, Spinner } from "@/components/ui";
import { useMe } from "@/features/auth/api";

export function RequireAuth({ children }: { children: ReactNode }) {
  const me = useMe();
  const { pathname } = useLocation();
  if (me.isPending) return <Spinner />;
  // Signed-out visitors: the bare root shows the public website; deep links go to sign-in.
  if (me.error instanceof ApiError && (me.error.status === 401 || me.error.status === 403))
    return <Navigate to={pathname === "/" ? "/welcome" : "/login"} replace />;
  if (me.isError) return <ErrorState onRetry={() => me.refetch()} />;
  return <>{children}</>;
}
