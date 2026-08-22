import type { RoleName } from "../types/auth";

export function normalizeRole(role?: RoleName | null): string {
  return String(role ?? "").trim().toUpperCase();
}

export function isCitizen(role?: RoleName | null): boolean {
  return normalizeRole(role) === "CITIZEN";
}

export function isInvestigator(role?: RoleName | null): boolean {
  return normalizeRole(role) === "INVESTIGATOR";
}

export function isAdmin(role?: RoleName | null): boolean {
  return normalizeRole(role) === "ADMIN";
}

export function canAccessInvestigations(role?: RoleName | null): boolean {
  return isInvestigator(role) || isAdmin(role);
}
