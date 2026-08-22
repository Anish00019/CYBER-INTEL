# CYBER-INTEL API

Base path:

```text
/api/v1
```

## Authentication

```text
POST /auth/register
POST /auth/login
POST /auth/token
GET  /auth/me
POST /auth/logout
```

## Complaints

```text
POST   /complaints
GET    /complaints
GET    /complaints/{id}
PUT    /complaints/{id}
DELETE /complaints/{id}
```

## AI Analysis

```text
POST /complaints/{id}/analyze
GET  /complaints/{id}/entities
GET  /complaints/{id}/risk
GET  /complaints/{id}/similar
GET  /complaints/{id}/url-analysis
```

## Evidence and OCR

```text
POST /complaints/{id}/evidence
GET  /complaints/{id}/evidence
POST /complaints/{id}/evidence/{evidence_id}/ocr
```

OCR is optional. If disabled or unavailable, the API returns a clear installation/configuration message.

## Case Management

```text
POST /complaints/{id}/assign
GET  /complaints/{id}/assignments
POST /complaints/{id}/notes
GET  /complaints/{id}/notes
POST /complaints/{id}/status
GET  /users/investigators
```

## Analytics, Graph, and Audit

```text
GET /analytics/overview
GET /analytics/categories
GET /analytics/trends
GET /graph/intelligence
GET /audit-logs
```

## Authorization Summary

- CITIZEN: own complaints and own evidence
- INVESTIGATOR: actively assigned complaints, internal notes/status actions
- ADMIN: all complaints, assignments, user lookup, analytics
