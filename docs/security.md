# Security Considerations

CYBER-INTEL is a defensive cybersecurity prototype.

## Implemented Controls

- bcrypt password hashing
- JWT access tokens with expiration
- Role-based access control
- SQLAlchemy ORM for parameterized SQL
- Pydantic input validation
- Evidence file type, MIME, signature, and size validation
- Secure filename handling
- Uploaded evidence not publicly served
- CORS controlled through environment variables
- Audit logging for important actions
- Secrets loaded from environment variables
- No offensive scanning or exploitation

## AI Safety Labels

Classification, entities, risk, similarity, graph relationships, and URL analysis are labeled as assistance indicators. They do not replace investigators and do not create legal conclusions.

## Evidence Handling

Evidence is stored under a non-public path. API responses expose metadata only.

## Limitations

- JWT revocation list is not implemented yet.
- Production deployments should add HTTPS termination, centralized logging, monitoring, and stronger rate limiting.
- Embeddings should move to pgvector or a vector database for scale.
