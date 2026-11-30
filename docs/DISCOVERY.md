# Secura AWS Migration: Phase 0 Discovery Report

**Date:** 30 November 2026  
**Author:** Antigravity Implementation Agent  
**Target Repository:** https://github.com/prabhatkaushal/Govt_Data  
**Branch:** `aws-migration`  

---

## 1. Backend Framework, Version, Entry Points, and Route List

### Framework & Version
* **Language & Framework:** Python 3.10+ / Django 5.0 (`Django>=5.0.0`)
* **API Toolkit:** Django REST Framework (`djangorestframework>=3.14.0`)
* **JWT Authentication:** `djangorestframework-simplejwt>=5.3.0`
* **Database Driver:** `psycopg2-binary>=2.9.9`, `pgvector>=0.2.0`
* **Static / Serving:** `gunicorn>=21.2.0`, `whitenoise>=6.6.0`

### Entry Points
* CLI: `backend/manage.py`
* WSGI: `backend/core/wsgi.py` (`core.wsgi.application`)
* ASGI: `backend/core/asgi.py` (`core.asgi.application`)
* Docker Entrypoint: `backend/entrypoint.sh`

### Route List
Configured in `backend/core/urls.py` and `backend/api/urls.py`:
* `admin/` - Django Admin
* `api/auth/login/` - `CustomTokenObtainPairView` (Returns JWT access, refresh, and user profile)
* `api/auth/refresh/` - `TokenRefreshView`
* `api/users/` - `UserViewSet` (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`, `GET /me`)
* `api/cases/` - `CaseViewSet` (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`, `POST /{id}/verify/`)
* `api/documents/` - `DocumentViewSet` (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`, `POST /{id}/restore/`, `POST /{id}/flag/`, `POST /{id}/verify/`, `POST /{id}/sign/`)
* `api/audit-logs/` - `AuditLogViewSet` (`GET` with optional `resource_id` query param)
* `api/blockchain/` - `BlockchainRecordViewSet` (`GET`, `POST`, etc.)
* `api/evidence/` - `EvidenceChainViewSet` (`GET`, `POST`, etc.)

---

## 2. Models, Tables, and Migration Tool

### Migration Tool
* Native Django Migrations (`python manage.py makemigrations`, `python manage.py migrate`).
* 8 existing migrations in `backend/api/migrations/`:
  1. `0001_initial.py` (Department, User, Case, Document, DocumentVersion, EvidenceChain, AuditLog, DigitalSignature, BlockchainRecord, AccessRequest, Notification)
  2. `0002_documentembedding.py` (Installs `pgvector.django.VectorExtension()`, creates `DocumentEmbedding` with 384 dimensions)
  3. `0003_alter_document_case.py`
  4. `0004_evidencechain_location.py`
  5. `0005_fir.py`
  6. `0006_document_deleted_at_document_deleted_by_and_more.py`
  7. `0007_alter_case_title.py`
  8. `0008_case_verification_status.py`

### Data Models (`backend/api/models.py`)
* `Department`: name, department_code, organization, location, status, created_at.
* `User`: AbstractUser extension with employee_id, full_name, phone, role (`RoleEnum`), designation, department FK, account_status.
* `Case`: case_number, title, description, case_type, police_station, investigating_officer FK, department FK, priority, status, verification_status, confidentiality_level, incident_date, registration_date, closure_date, created_by FK.
* `FIR`: fir_number, case OneToOneField, document OneToOneField, registered_at.
* `Document`: document_id, case FK, title, description, document_type, file_name, file_path, file_size, mime_type, uploaded_by FK, confidentiality_level, current_version, status, sha256_hash, deleted_at, deleted_by, verified_at, verified_by, flagged, flagged_at, flagged_by, flag_reason.
* `DocumentVersion`: document FK, version_number, file_path, sha256_hash, change_description, uploaded_by FK, timestamp, digital_signature, blockchain_reference, status.
* `EvidenceChain`: document FK, action, performed_by FK, source_ip, device_info, timestamp, previous_hash, current_hash, blockchain_tx_id, location, remarks.
* `AuditLog`: actor FK, action, resource_type, resource_id, ip_address, device_info, timestamp, result, severity, metadata_info (JSONField).
* `DigitalSignature`: document FK, signed_by FK, document_hash, signature, algorithm, signed_at, status.
* `BlockchainRecord`: document FK, transaction_id, block_number, document_hash, previous_block_hash, current_block_hash, actor FK, action, timestamp, status.
* `AccessRequest`: document FK, requester FK, reason, status, reviewer FK, created_at, reviewed_at, expires_at.
* `Notification`: user FK, type, title, message, is_read, created_at.
* `DocumentEmbedding`: document FK, text_chunk, embedding (`VectorField(dimensions=384)`), created_at.

---

## 3. Auth: Library, Token Lifetimes, Password Hashing, Roles, Permission Checks

* **Library:** `djangorestframework-simplejwt` + Django `auth.models.AbstractUser`.
* **Token Lifetimes:**
  * Access Token: Configured via env `JWT_ACCESS_TOKEN_LIFETIME_MINUTES` (defaults to 60 min; PRD targets 15 min).
  * Refresh Token: Configured via env `JWT_REFRESH_TOKEN_LIFETIME_DAYS` (defaults to 7 days).
* **Password Hashing:** Django standard PBKDF2 with SHA-256 (`django.contrib.auth.hashers.make_password`).
* **Roles:** `RoleEnum` with values:
  `SUPER_ADMIN`, `ADMIN`, `INVESTIGATING_OFFICER`, `POLICE_OFFICER`, `LEGAL_OFFICER`, `PROSECUTOR`, `FORENSIC_OFFICER`, `AUDITOR`, `VIEWER`.
* **Permissions (`backend/api/permissions.py`):**
  * `IsSuperAdmin`: user is authenticated and role == `SUPER_ADMIN`.
  * `IsInvestigator`: user is authenticated and role in `['INVESTIGATING_OFFICER', 'SUPER_ADMIN']`.
  * `IsLegalOfficer`: user is authenticated and role in `['LEGAL_OFFICER', 'SUPER_ADMIN']`.
  * `IsReadOnly`: safe HTTP methods only (GET, HEAD, OPTIONS).
* **Gaps vs PRD:**
  * No per-case authorization (`case_assignment` table missing).
  * No rate limiting / account lockout throttling on failed logins (currently handled by a mock config variable in `.env.example`).
  * Default fallback credentials (`gov123`) embedded in `views.py` and `seed_data.py`.

---

## 4. Upload and Storage Code Path

* **Current Implementation (`DocumentViewSet.create` in `backend/api/views.py`):**
  1. Client sends multipart form-data to `POST /api/documents/`.
  2. Server reads entire file chunks and calculates SHA-256 hash.
  3. Server generates ephemeral `Fernet` encryption key and encrypts raw file bytes.
  4. Encrypted file is written to local filesystem at `media/mock-s3/{doc_id}.enc`.
  5. Asynchronous python thread triggers `trigger_ai_pipeline(unencrypted_data, file_name, doc_id)`.
  6. Document model created in DB with status `PENDING_VERIFICATION`.
* **Gaps vs PRD:**
  * Synchronous upload directly through API container (no S3 presigned POST).
  * Files written to local disk (Render ephemeral storage; lost on container restart).
  * No quarantine vs vault separation.
  * No S3 Object Lock or VersionId tracking.

---

## 5. Hash, Ledger, and Signature Code Path

* **Hashing:** In-memory `hashlib.sha256()` on upload.
* **Ledger:** Inserts a row in `BlockchainRecord` with random `transaction_id=f"TXN-{uuid.uuid4().hex}"` and dummy `block_number=count + 1000`. Does not compute or maintain a cryptographic hash chain linking blocks (`previous_block_hash` is left blank or unlinked).
* **Signatures:** Mocked in `verify` and `sign` actions using plain strings like `f"verified-by-{request.user.employee_id}"` and `"mock-signature-1234"`.
* **Gaps vs PRD:**
  * No real asymmetric signing with KMS ECC NIST P-256.
  * No append-only database triggers (records can be deleted by super admins).
  * No hourly/daily EventBridge checkpoints to S3 Object Lock storage.
  * No offline verification tool or canonical JSON receipt format.

---

## 6. AI Microservice Status

* **Directory:** `ai_microservice/` is present in the repository root.
* **Framework:** FastAPI (`main.py`) with Uvicorn on port 8001.
* **Dependencies:** `fastapi`, `uvicorn`, `sentence-transformers`, `PyPDF2`, `psycopg2-binary`, `pgvector`, `httpx`.
* **Endpoints:**
  * `GET /`: Health check.
  * `POST /extract-text/`: PyPDF2 text extraction from PDF or UTF-8 decoding for TXT.
  * `POST /generate-embeddings/`: SentenceTransformers (`all-MiniLM-L6-v2`) or `MockEmbedder` (384-d vectors), saved to `vector_store.pkl`.
  * `GET /search/`: Memory-based cosine similarity search; queries Ollama `llama3` if available or returns hardcoded fallback summary.
  * `GET /summarize/`: Queries Ollama `llama3` or returns fixed bullets.
  * `GET /document-text/`: Retrieves in-memory chunks.
* **Gaps vs PRD:**
  * PaddleOCR with Devanagari recognition model is not yet utilized in the pipeline.
  * No Amazon Bedrock integration (currently targets local Ollama).
  * No strict JSON schema validation for entities/classification.
  * Uses pickled file store (`vector_store.pkl`) rather than native pgvector HNSW querying from the microservice.

---

## 7. Frontend Architecture

* **Framework:** Next.js 14.2.5 (`app` router) with React 18 and Tailwind CSS.
* **Build Configuration:** `next.config.mjs` is already configured with `output: 'standalone'`.
* **Rendering Mode:** Entire application runs client-side (`"use client"` on interactive components/pages).
* **Authentication Storage:** Session storage (`sessionStorage.getItem('access_token')`).
* **API Client:** Axios instance in `src/services/api.ts` with request interceptor attaching `Bearer <token>` and response interceptor redirecting to `/login` on 401.
* **Cookies & SSR:** Zero session cookies used. Zero server-side API fetches from Server Components.
* **Public Verify Page (`src/app/verify/page.tsx`):**
  * Hashes files in the browser using Web Crypto API `crypto.subtle.digest('SHA-256', buffer)`.
  * **Critical security issue:** Calls authenticated `api.get('/documents/')` to download all documents and find a match client-side! This leaks metadata and fails for unauthenticated users.

---

## 8. Tests, CI, and Docker Status

* **Tests:** Zero unit or integration tests exist in the repository.
* **CI:** No `.github/workflows` directory exists.
* **Docker Status:**
  * Host has Docker CLI `29.7.2` and Docker Compose `v5.4.0`.
  * Docker Desktop daemon was not running during initial scan (needs to be started for local compose tests).
  * Dockerfiles exist for `backend`, `frontend`, and `ai_microservice`.

---

## 9. Secret Scan & Hygiene Findings

1. **Default Credentials in Seeds:**
   `backend/api/management/commands/seed_data.py` hardcodes password `gov123` for 5 accounts.
2. **Auto-seeding in Entrypoint:**
   `backend/entrypoint.sh` executes `python manage.py seed_data` unconditionally on startup.
3. **Hardcoded Password in ViewSet:**
   `backend/api/views.py` `UserViewSet.perform_create` defaults newly created users to `gov123` if not supplied.
4. **Public Demo Hints in Frontend:**
   `frontend/src/app/login/page.tsx` displays demo usernames and password `gov123`.
5. **Hardcoded Secrets in Documentation:**
   `README.md` documents `admin` / `gov123` credentials.
6. **Email Domain:**
   Seed script uses `@secura.gov`. PRD mandates `@secura.demo`.

---

## 10. Summary of Deviations and Adaptations

| PRD Assumption | Actual Code Reality | Proposed Adaptation |
|---|---|---|
| Backend could be FastAPI or Django | Django 5 + DRF + SimpleJWT | Keep Django backend; implement AWS adapters using Django Appendix C patterns |
| `ai_microservice` might be missing | Exists with FastAPI + PyPDF2 + SentenceTransformers | Upgrade existing FastAPI microservice with PaddleOCR PP-OCRv5 and Bedrock client |
| Frontend might use SSR fetching / cookies | Pure client-rendered Next.js with `sessionStorage` | Standardize Next.js standalone container; CloudFront routes `/api/*` to ALB backend and `/*` to frontend; no CORS needed |
| Public `/verify` endpoint | Frontend queries `/api/documents/` directly | Implement dedicated unauthenticated, rate-limited `POST /api/public/verify` returning only public verification status |
| Storage | Local `media/mock-s3` with Fernet | Implement `S3Storage` provider with quarantine/vault presigned URLs and SSE-KMS |
| Ledger | Simulative `BlockchainRecord` | Implement true append-only `ledger_block` with KMS ECDSA signing and database triggers |

---

## 11. Conclusion & Readiness

The codebase is well-structured and aligns closely with the PRD's goals. The findings confirm that Django 5 is the core API framework, the Next.js frontend is already set up for `standalone` containerization, and the AI microservice exists as a FastAPI app ready to be enhanced with PaddleOCR and Bedrock.
