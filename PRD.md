# Secura: AWS Implementation PRD

| Field | Value |
|---|---|
| Version | 1.0, ready for implementation |
| Date | 18 November 2026 |
| Owner | Team Secura |
| Readers | Google Antigravity agent(s) and the human reviewer |
| Repository | https://github.com/prabhatkaushal/Govt_Data |
| Current live app (not on AWS) | https://secura-frontend-mdui.onrender.com/ |
| Deadline | Techfest Round 1 submission: 30 Nov 2026, 11:59 PM IST. Target feature freeze: 27 Nov. |
| Demo Day | 17 Dec 2026. The AWS URL must stay live until then. |

**One-line goal:** take the working Secura website and rebuild its storage, integrity, AI and hosting layers on AWS, so that every claim the product makes is real, verifiable and demonstrable in a live 3-minute demo.

---

## 0. How to use this document

### 0.1 For the human

1. Save this file as `PRD.md` at the repository root. In Antigravity, open the repository, start a new task in Planning mode and paste the first prompt from Appendix A.
2. Do the tasks marked **[HUMAN]** yourself. They need your AWS account, MFA, billing choices or submission rights. The agent must not do them.
3. Review the agent's report at every GATE before telling it to continue.
4. Optional: copy Appendix B into `AGENTS.md` at the repository root so the agent re-reads the working rules at the start of every session.

### 0.2 For the agent: binding working rules

- **R1.** Read this whole file before acting. Then do Phase 0 only and report.
- **R2.** Work phase by phase. At the end of each phase give: a summary of changes, the commands you ran, test results, and open questions. STOP at every GATE and wait for human approval.
- **R3.** Repository reality wins for existing behaviour. This PRD wins for new behaviour. Record every deviation as a short entry in `docs/DECISIONS.md`.
- **R4.** Never read, print, log or commit secrets or AWS credentials. Do not open `~/.aws/credentials`. Use the AWS CLI profile `secura` only through commands the human has approved. Never hardcode keys. Use environment variables and Secrets Manager.
- **R5.** Destructive or costly AWS actions need explicit human approval first: `cdk destroy`, deleting buckets, keys or databases, disabling Object Lock, changing retention, creating NAT gateways, creating any resource not listed in section 6, or scaling above the sizes in section 6. Always run `cdk diff` and show it before `cdk deploy`.
- **R6.** Keep the app runnable locally with `docker compose up` at every commit, using the local backends in section 5.4.
- **R7.** Work on a branch named `aws-migration`. Use small commits with conventional-commit messages. Never force-push `main`.
- **R8.** Synthetic data only. Never add real FIRs, names, Aadhaar, PAN, phone numbers or case data to the repository, tests, prompts or logs.
- **R9.** Unfinished work must be recorded in `docs/BACKLOG.md` with a reason. Do not leave silent TODOs.
- **R10.** If something is ambiguous or blocked, list it under "Questions for the human" in your phase report and continue with the safest assumption. Never guess on a security-relevant choice.
- **R11.** Add or update tests with every change. A task is done only when its acceptance criteria pass.
- **R12.** Do not use or suggest anything on the avoid list in section 4.3.
- **R13.** Prefer boring, well-documented AWS features over new ones. When unsure whether an AWS feature or service is available to a new account, check the current AWS documentation instead of relying on memory, and tell the human.
- **R14.** Do not modify or take down the Render deployment. It stays as the fallback and SIH demo until Gate 5. All AWS-specific behaviour must be switched on by environment variables whose defaults stay local, so the existing Render deployment keeps working if the code is merged. Merge to `main` only after Gate 2 and with the human's approval, because `main` may feed Render ⚠.

### 0.3 Conventions

- **Priority:** P0 = must ship on AWS. P1 = should ship. P2 = stretch, only after every P0 and P1 acceptance test passes.
- **IDs:** FR = functional requirement, NFR = non-functional requirement, AT = acceptance test, T = task, D = decision, R = rule.
- **⚠** marks an assumption about the existing code that Phase 0 must verify.
- **Task sizes:** S up to 2 h, M up to 6 h, L up to 12 h of agent work.

---

## 1. Product context

### 1.1 What Secura is

Secura is a secure platform where investigators, forensic staff, legal teams and auditors store, track and verify digital evidence and legal documents (FIRs, witness statements, charge sheets, court filings, forensic reports, evidence records) with a provable chain of custody. It is built for Smart India Hackathon 2026, problem statement 26190 "Secure Digital Evidence & Legal Document Management" (theme Cybersecurity & Blockchain). Its AWS version is entered in the Techfest 2026-27 Campus to Cloud Hackathon sponsored by AWS.

### 1.2 Problem

Case paperwork and evidence are scattered, slow to find and easy to dispute. Nobody can quickly prove that a file is unchanged, who handled it, or that an audit log was not rewritten. Delays, doubt and lost cases follow.

### 1.3 Product promise

**Evidence that proves itself.** Every file is sealed the moment it enters the system. Anyone can later check a copy against the seal without trusting the department, the app or the developers.

### 1.4 Users

| Role | Notes |
|---|---|
| Admin, Investigator (investigating officer), Forensic, Legal, Auditor, possibly Viewer ⚠ | Existing roles. Confirm the exact list and permissions in Phase 0. |
| Verifier (new, unauthenticated) | A clerk, magistrate or lawyer who drops a file on the public Verify page. |

### 1.5 How this will be judged

Techfest weights: Bharat Impact 30%, Working AWS Build 25%, Innovation 25%, Demo and Storytelling 20%. The brief requires a live prototype on AWS that stays reachable through Demo Day, an idea brief, a build summary (AWS services used and why), a code repository, and a demo video under 3 minutes, all in one Google Drive folder. When trade-offs arise, prefer whatever makes the live AWS demo work and the integrity proof visible.

---

## 2. Baseline (what exists today)

These facts come from the README, ARCHITECTURE.md, docker-compose.yml, the draft SIH deck and the live site's HTML. The `backend/` and `frontend/` folders could not be read when this PRD was written, so everything marked ⚠ must be verified in Phase 0.

| Area | Exists today | Gap this PRD closes |
|---|---|---|
| Frontend | Next.js 14, React 18, TypeScript, Tailwind, shadcn/ui. Live on Render. Client-rendered shell ("Initializing System"). | Host on AWS. Remove any demo-credential hints. |
| Backend ⚠ | README and ARCHITECTURE.md say FastAPI + SQLAlchemy + Alembic. docker-compose.yml runs `python manage.py` (Django). | Determine which is real. Make docs and code agree. |
| Database | PostgreSQL (SQLite fallback). Compose uses the `ankane/pgvector` image. | RDS PostgreSQL with pgvector. |
| File storage | Local `media/` folder. | S3 (quarantine and vault buckets). |
| Integrity | Streamed SHA-256 on upload. A verify endpoint compares file, DB and the simulated ledger. | Signed, externally anchored proof. |
| Ledger | `BlockchainRecord` table with previous and current hash ("simulated"). | Append-only, KMS-signed, checkpointed to write-once storage. |
| Signatures | HMAC-SHA256 with a server-side secret (forgeable by anyone holding the secret). | AWS KMS asymmetric signatures. |
| Chain of custody | Append-only `EvidenceChain` log. | Keep. Link each event to a ledger block. |
| Audit | Logs with IP and actor. | Keep. Capture the real client IP behind CloudFront and ALB. |
| Auth and RBAC | JWT access (30 min) and refresh (7 days) tokens, role checks. | Harden. Add case assignment. Remove default credentials. |
| AI | README says mock endpoints. Compose defines an `ai_microservice` (FastAPI, Ollama, DB access) but no such folder was visible in the repository root ⚠. | Real OCR, Bedrock, pgvector search. |
| Cloud | None. Hosted on Render. Render free services lose local files on restart and sleep after 15 minutes idle [5]. | AWS. |
| Demo accounts | README publishes `admin` / `password` and four more logins with the same password. | Remove. Seed only in local development with passwords from env. |

---

## 3. Goals, non-goals and success metrics

### 3.1 Goals

- **G1.** The whole product runs live on AWS (region ap-south-1) from infrastructure as code.
- **G2.** Integrity is real: signed receipts, signed append-only ledger, write-once storage, external checkpoints, public verification.
- **G3.** AI is real: Hindi and English OCR, Bedrock summaries and entities, cited semantic search. AI output is always labelled "derived" and never replaces the sealed original.
- **G4.** The legal angle is concrete: a pre-filled BSA Section 63 certificate Part A (hash and algorithm) per sealed file.
- **G5.** The system is cheap to hold live until Demo Day (17 Dec) and safe to leave running.
- **G6.** Documentation and tests are good enough for judges to clone, read and believe the repository.

### 3.2 Non-goals

- Real police or court data. Production certification. CCTNS or ICJS integration. A mobile app. Real PKI or Aadhaar eSign (documented as future work). Multi-tenant organisations. Legal advice.
- Running a blockchain network. A signed hash chain anchored in write-once storage is the chosen design (D-1).

### 3.3 Success metrics (measured by scripts, reported in `docs/TEST_REPORT.md`)

| ID | Metric | Target |
|---|---|---|
| M1 | Tamper detection on the 50-document suite (20 altered) | 20 of 20 flagged, 0 false alarms on the 30 untouched |
| M2 | Seal latency for a 10 MB PDF (upload complete to receipt) | 5 s or less |
| M3 | OCR time per printed page on 1 vCPU | 15 s or less |
| M4 | Search: correct document in top 3 for 30 synthetic Hindi and English queries | 80% or more |
| M5 | Verify page response after hashing | 1 s or less |
| M6 | Live URL availability from 27 Nov to 17 Dec | no unplanned downtime longer than 1 hour |
| M7 | Cloud spend | within AWS credits, alerts at 50% and 80% of the monthly budget |

---

## 4. Constraints and decisions

### 4.1 Platform constraints

- All stateful resources in **ap-south-1 (Mumbai)**. Bedrock inference may need another Region (section 6.12). Say so plainly in docs if it does.
- The AWS account is new. The Free plan gives $100 in credits plus up to $100 more for trying services, and ends after 6 months or when credits run out. It covers only a subset of services. Textract, Transcribe and Translate are Paid-plan only, and Bedrock cross-Region inference is not available on the Free plan [4]. **[HUMAN]** decides Free plan vs Paid plan after checking section 6 against AWS's current list (task T0-01).
- Cloud environment: a single environment named `demo`. Local development is `local`.

### 4.2 Decisions

| ID | Decision | Reason |
|---|---|---|
| D-1 | Integrity = signed hash chain in Postgres + KMS signatures + write-once S3 checkpoints (Object Lock) + CloudTrail | QLDB is shut down [2] and Managed Blockchain is closed to new customers [1]. This design is verifiable and cheap. |
| D-2 | System of record stays PostgreSQL 16 on RDS with pgvector | Existing schema and pgvector usage. Fewest rewrites. |
| D-3 | Infrastructure as code with AWS CDK v2 in Python, in `infra/` | AWS-native, reproducible, same language as the backend. |
| D-4 | Compute: ECS Fargate. Service `backend` runs three containers (api, worker, ai). Service `frontend` runs the Next.js standalone server. ALB behind CloudFront. | App Runner is closed to new customers [3]. No refactor of the existing apps. |
| D-5 | Fallback compute: one EC2 instance running docker compose behind CloudFront, only if the human reports ECS or ALB is blocked | Free-plan eligibility is unconfirmed. |
| D-6 | OCR: PaddleOCR PP-OCRv5 Devanagari and English models in the `ai` container, Bedrock vision as backup | Textract and Transcribe are not on the Free plan. PaddleOCR ships a Devanagari model [6]. |
| D-7 | LLM and embeddings through Amazon Bedrock (Converse API for text, a multilingual embedding model chosen by a discovery script) | AWS-native, no GPU needed. |
| D-8 | Async work through a database job table and a worker container. SQS is P2. | Fewer moving parts. |
| D-9 | One public origin: CloudFront serves `/*` and `/api/*` through the same ALB. No CORS. | Simpler security. |
| D-10 | No NAT Gateway. Tasks run in public subnets with public IPs and locked-down security groups. RDS is in isolated subnets. | NAT costs more than the rest of the stack. |
| D-11 | Synthetic data only, everywhere | Privacy and legal safety. |

### 4.3 Avoid list (do not use or suggest)

- Amazon QLDB (shut down). Amazon Managed Blockchain (closed to new customers from 29 Oct 2026). AWS App Runner (closed to new customers from 30 Apr 2026).
- Textract, Transcribe, Translate, Comprehend (Paid plan only), unless the human confirms the Paid plan.
- NAT Gateway, OpenSearch Serverless, Aurora Serverless, Kendra, Lambda@Edge, Multi-Region KMS keys (cost or availability).
- Hyperledger Fabric nodes. A self-managed Fabric adapter is P2 and needs human approval.

### 4.4 Prerequisites [HUMAN]

Node.js 20 LTS, Python 3.11, Docker Desktop, AWS CLI v2, AWS CDK v2 (`npm i -g aws-cdk`), git, and (optional) gitleaks. On Windows, run the shell scripts in WSL2 or Git Bash.

---

## 5. Target architecture

### 5.1 Diagram

```mermaid
flowchart LR
  U["Browser: Next.js app and public Verify page"] -->|HTTPS| CF["CloudFront"]
  CF -->|"/api/* and /*"| ALB["Application Load Balancer"]
  ALB --> FE["ECS service frontend: Next.js"]
  ALB --> BE
  subgraph BE["ECS service backend (one task)"]
    API["api container"]
    WRK["worker container"]
    AI["ai container: PaddleOCR"]
  end
  U -->|"presigned POST"| QB[("S3 quarantine")]
  API --> QB
  API -->|"copy after hashing"| VB[("S3 vault: Versioning + Object Lock + SSE-KMS")]
  API -->|"Sign"| KMS["KMS signing key ECC P-256"]
  API --> RDS[("RDS PostgreSQL + pgvector")]
  API -->|"signed receipts"| RB[("S3 receipts and checkpoints: Object Lock")]
  WRK --> AI
  WRK --> RDS
  AI --> BR["Amazon Bedrock"]
  EB["EventBridge schedules"] -->|"RunTask hourly and daily"| CP["checkpoint and verify tasks"]
  CP --> RDS
  CP --> KMS
  CP --> RB
  CT["CloudTrail data events"] -.-> VB
  CT -.-> RB
  CW["CloudWatch alarms"] --> SNS["SNS email"]
```

### 5.2 Components

| Component | Responsibility |
|---|---|
| `frontend` | Next.js app (standalone server). Login, cases, documents, upload, integrity views, search, public `/verify` page. |
| `api` | Business logic, RBAC, presigned uploads, sealing, ledger, verification, BSA PDF, search proxy. |
| `worker` | Same image as `api`. Polls `ai_job` and calls `ai`. |
| `ai` | OCR, chunking, embeddings, classification, entities, summaries, retrieval. Calls Bedrock. |
| checkpoint and verify tasks | Same image as `api`, started by EventBridge. Write signed checkpoints to write-once storage and re-verify the ledger. |

### 5.3 Core flows

**Flow A: upload and seal (P0).** Every step must be idempotent per `upload_session`.

1. Client calls `POST /api/documents/uploads` with case, filename, content type, size and optional client SHA-256. API checks case access, creates an `upload_session` and returns an S3 **presigned POST** for the quarantine bucket (key chosen by the server, size limited with a `content-length-range` condition, content type pinned).
2. Client uploads directly to S3 and calls `POST /api/documents/uploads/{id}/complete`.
3. API reads the quarantine object as a stream and computes SHA-256. If a client hash was sent and differs, reject with 409 and write an audit event. Sniff the magic bytes against the allowlist (section 12).
4. In one DB transaction create or lock the document, allocate the next version number, and set the session to SEALING.
5. Copy the object to the vault bucket under a unique key `cases/{case_id}/{document_id}/v{version}/{uuid}` and record the returned S3 `VersionId`.
6. Build the receipt (section 8.1), canonicalise it, hash it, sign the digest with KMS, store it in `evidence_receipt`, and write the receipt JSON to the receipts bucket.
7. Append a ledger block `EVIDENCE_SEALED` (section 8.2), signed with KMS. Write the custody event referencing the block height.
8. Delete the quarantine object, set the session to SEALED, enqueue an `ai_job` if the file type supports OCR, and return 201 with the receipt summary.
9. If a step fails after the vault copy, keep the vault object (it cannot be deleted), set the session to FAILED with `vault_key` recorded, and surface it to admins. A retry of `complete` must resume safely and never create a second version for the same session.

**Flow B: public verification (P0).** The browser hashes the dropped file locally. It sends only the hash to `POST /api/public/verify`. The API looks up `evidence_receipt.sha256`, checks the receipt signature and the ledger block, and reports whether the block is covered by a checkpoint. No file ever leaves the user's machine.

**Flow C: stored-file verification (P0).** An authorised user triggers verification of a stored version. The API re-hashes the vault object by `VersionId`, compares it with the receipt, verifies the signature and the chain segment, writes a `VERIFIED` ledger event, and returns a detailed report.

**Flow D: checkpoint (P0).** Hourly, a task takes an advisory lock, reads the ledger head, builds and signs a checkpoint, writes it to the receipts bucket (Object Lock), records it in `ledger_checkpoint`, and publishes CloudWatch metrics. Daily, a second task re-verifies the full chain and every checkpoint.

**Flow E: AI ingest (P1).** Worker claims a job with `FOR UPDATE SKIP LOCKED`, calls `ai /v1/ingest` with an S3 source, and `ai` runs OCR, saves per-page text, classifies, extracts entities, writes a summary, chunks the text, embeds it and stores vectors. All results are `derived_artifact` or `doc_chunk` rows tagged with the source SHA-256.

**Flow F: search (P1).** Client calls `POST /api/search`. API computes the case IDs the user may see and passes them to `ai /v1/search`, which filters in SQL before ranking. Results carry citations (document, version, page, snippet).

### 5.4 Pluggable backends (local vs AWS)

Every AWS dependency sits behind an interface with a local or fake implementation, so the app runs and tests offline.

| Env var | Local default | AWS value |
|---|---|---|
| `STORAGE_BACKEND` | `local` (folder) | `s3` |
| `SIGNER_BACKEND` | `local` (ECDSA key file in a git-ignored folder) | `kms` |
| `ANCHOR_BACKEND` | `local` (folder) | `s3` |
| `LLM_BACKEND` | `ollama` or `fake` | `bedrock` |
| `EMBED_BACKEND` | `local` or `fake` | `bedrock` |
| `OCR_BACKEND` | `paddle` | `paddle` (+ `bedrock` fallback) |

---

## 6. AWS resource specification

Everything in this section is created by CDK in `infra/` (task T1-01 to T1-06). Do not create resources by hand except where marked [HUMAN].

### 6.1 Naming, tags, context

- Region `ap-south-1`. Environment `demo`. Names follow `secura-demo-<purpose>`. Global S3 names append `-<account-id>`.
- Tags on every resource: `Project=Secura`, `Env=demo`, `Owner=team-secura`, `Purpose=hackathon`.
- CDK context in `infra/cdk.json`: `env`, `region`, `vaultRetentionDays` (default 7), `receiptsRetentionDays` (default 30), `compute` (`ecs` or `ec2`), `imageTag`, `alertEmail`, `monthlyBudgetUsd` (default 100).

### 6.2 KMS

| Alias | Spec | Use | Policy notes |
|---|---|---|---|
| `alias/secura-demo-data` | symmetric, rotation on | S3 SSE-KMS (all buckets except logs), RDS, Secrets Manager | App roles: Encrypt, Decrypt, GenerateDataKey, DescribeKey. |
| `alias/secura-demo-signing` | `ECC_NIST_P256`, `SIGN_VERIFY` | Signing receipts, ledger blocks, checkpoints | App and checkpoint roles: `kms:Sign`, `kms:GetPublicKey`, `kms:DescribeKey` only. Deny `ScheduleKeyDeletion` and `DisableKey` except for the account admin role. Removal policy RETAIN. |

Signing call: `Sign` with `MessageType=DIGEST` and `SigningAlgorithm=ECDSA_SHA_256`. Export the public key once with `GetPublicKey`, commit it to `docs/public-keys/`, and serve it from `GET /api/ledger/public-key`.

### 6.3 S3 buckets

| Bucket | Purpose | Versioning | Object Lock | Encryption | Other |
|---|---|---|---|---|---|
| `secura-demo-quarantine-<acct>` | Raw uploads before sealing | off | off | SSE-KMS (data key, bucket key on) | Expire objects after 1 day. Abort incomplete multipart uploads after 1 day. CORS: POST from the CloudFront domain only. |
| `secura-demo-vault-<acct>` | Sealed evidence | ON | ON, default COMPLIANCE, `vaultRetentionDays` | SSE-KMS (data key) | Removal policy RETAIN. Server access logs to the logs bucket. |
| `secura-demo-receipts-<acct>` | Signed receipts and ledger checkpoints | ON | ON, default COMPLIANCE, `receiptsRetentionDays` | SSE-KMS (data key) | Removal policy RETAIN. Prefixes `receipts/` and `checkpoints/`. |
| `secura-demo-logs-<acct>` | CloudTrail and access logs | ON | off | SSE-S3 | Expire after 30 days. |

For all buckets: Block Public Access (all four settings), ownership `BucketOwnerEnforced`, and a bucket policy that denies requests where `aws:SecureTransport` is false.

Vault and receipts bucket policies additionally deny, for every principal: `s3:DeleteObject`, `s3:DeleteObjectVersion`, `s3:PutBucketObjectLockConfiguration`, `s3:BypassGovernanceRetention`, `s3:PutObjectRetention`.

**Object Lock rules the agent must respect:**

- COMPLIANCE retention cannot be shortened or removed by anyone, including root. Use `vaultRetentionDays=1` while developing. Never put real or large files in the vault during development.
- Never reuse a vault key. Every sealed version gets a new unique key. Overwriting a key only adds a new version.
- CDK cannot delete these buckets while locked objects exist. Keep removal policy RETAIN. Do not use `autoDeleteObjects`.

### 6.4 IAM

**Task role `secura-demo-app-task`** (shared by api, worker and ai containers):

- S3 quarantine: `PutObject`, `GetObject`, `DeleteObject`, `ListBucket`.
- S3 vault: `PutObject`, `GetObject`, `GetObjectVersion`, `GetObjectRetention`, `ListBucket`. No delete actions.
- S3 receipts: `PutObject`, `GetObject`, `ListBucket`. No delete actions.
- KMS data key: `Encrypt`, `Decrypt`, `GenerateDataKey`, `DescribeKey`. KMS signing key: `Sign`, `GetPublicKey`, `DescribeKey`.
- Bedrock: `bedrock:InvokeModel` on the ARNs of the chosen models only.
- CloudWatch: `PutMetricData` restricted to namespace `Secura/Integrity`.

**Task execution role:** the managed ECS task execution policy, plus `secretsmanager:GetSecretValue` on `secura/demo/*` and `kms:Decrypt` on the data key.

**EventBridge target role:** `ecs:RunTask` on the checkpoint and verify task definitions, and `iam:PassRole` for the task and execution roles.

No IAM user for the application. No long-lived keys anywhere.

### 6.5 Network

- VPC `10.0.0.0/16`, two Availability Zones. Public subnets (ALB and Fargate tasks with public IPs). Isolated subnets (RDS). **No NAT Gateway.** Add an S3 gateway endpoint (free).
- Security groups: `alb-sg` accepts HTTP 80 from anywhere (the origin-secret rule below blocks everything except CloudFront). `task-sg` accepts 8000 and 3000 from `alb-sg` only. `rds-sg` accepts 5432 from `task-sg` only.
- ALB listener (HTTP 80). Rule priority 10: header `X-Origin-Verify` equals the secret and path `/api/*` forwards to `tg-backend`. Priority 20: header matches, forwards to `tg-frontend`. Default action: fixed 403 response. CloudFront adds the header on every request. The secret lives in Secrets Manager.
- Known limit (document it): CloudFront to ALB is plain HTTP inside AWS because there is no custom domain and certificate. With a domain, move to HTTPS (P2).
- The origin-verify value is visible in the CloudFront and ALB configuration to anyone with console access. It guards against direct ALB access and is not a user secret. Rotate it by redeploying.

### 6.6 RDS PostgreSQL

- Engine PostgreSQL 16, instance `db.t4g.micro`, 20 GiB gp3, single AZ, encrypted with the data key, 7-day backups, deletion protection on, not publicly accessible, `rds.force_ssl=1`.
- Master credentials generated into Secrets Manager. Create DB roles `secura_admin` (migrations), `secura_app` (api and worker), `secura_ai` (ai), `secura_checkpoint` (read-only plus checkpoint insert). Passwords are generated secrets, applied by `apply_roles` (section 7.3).
- `CREATE EXTENSION vector` runs in the first migration as admin.

### 6.7 ECR, ECS, ALB

- ECR repositories `secura-backend`, `secura-ai`, `secura-frontend`. Scan on push. Keep the last 10 images. Build for `linux/amd64`.
- Cluster `secura-demo`.
- Service `backend`: one task, 1 vCPU and 4096 MiB (parameterised). Containers: `api` (port 8000, essential), `worker` (same image, worker command, non-essential), `ai` (port 8001, non-essential). Containers share `localhost`. Logs to CloudWatch groups `/secura/api`, `/secura/worker`, `/secura/ai`, 14-day retention. Deployment circuit breaker on.
- Service `frontend`: one task, 0.25 vCPU and 512 MiB, port 3000.
- One-off task definitions (api image, command override): `secura-migrate` (migrations then `apply_roles`), `secura-checkpoint` (0.25 vCPU, 512 MiB), `secura-verify-ledger`.
- Target groups: `tg-backend` (port 8000, health path `/api/health`), `tg-frontend` (port 3000, health path `/`).
- Secrets and settings reach containers through ECS `secrets` and `environment` (section 16). No secrets in task definition plain text.

### 6.8 CloudFront

- One distribution, one origin: the ALB, HTTP only, custom origin header `X-Origin-Verify`, read timeout 60 s. Default CloudFront certificate. Price class 200 (includes Asia).
- Behaviours: `/api/*` (caching disabled, all viewer headers except Host, all methods). `/_next/static/*` (managed CachingOptimized). Default (caching disabled, all viewer headers except Host).
- Viewer protocol: redirect to HTTPS. HTTP/2 and HTTP/3 on.
- Response headers policy: HSTS (1 year), `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, a minimal `Permissions-Policy`, and a Content-Security-Policy in report-only mode first.
- Client IP: the real viewer IP is the second entry from the right in `X-Forwarded-For` (CloudFront appends the viewer IP, ALB appends the CloudFront address). Configure the backend to trust exactly two proxies and **verify this on the first deploy** by logging the header.

### 6.9 EventBridge

- Rule `secura-demo-checkpoint-hourly`: `rate(1 hour)`, target ECS RunTask `secura-checkpoint` (Fargate, public subnets, public IP, `task-sg`).
- Rule `secura-demo-verify-ledger-daily`: `cron(30 20 * * ? *)` (02:00 IST), target `secura-verify-ledger`.

### 6.10 Observability and cost controls

- CloudTrail trail `secura-demo-trail`: management events plus S3 data events (read and write) on the vault and receipts buckets, log file validation on, delivered to the logs bucket.
- Custom metrics in namespace `Secura/Integrity`: `SealSuccess`, `SealFailure`, `VerifyNotFound`, `VerifyIntegrityError`, `LedgerVerifyFailure`, `CheckpointAgeMinutes`.
- Alarms to an SNS topic `secura-demo-alerts` with an email subscription ([HUMAN] confirms the email): checkpoint age above 120 minutes (missing data counts as breaching), `LedgerVerifyFailure` at least 1, `SealFailure` at least 3 in 15 minutes, ALB 5xx at least 5 in 5 minutes, ALB healthy hosts below 1, RDS free storage below 2 GiB.
- AWS Budgets: monthly cost budget `monthlyBudgetUsd` with actual alerts at 50% and 80% and a forecast alert at 100%.

### 6.11 Secrets Manager

- `secura/demo/app` (JSON): `JWT_SECRET` (at least 32 random bytes), `APP_SECRET_KEY` (framework secret), `ORIGIN_VERIFY_SECRET`, `DEMO_USER_PASSWORD`.
- `secura/demo/db-app`, `secura/demo/db-ai`, `secura/demo/db-checkpoint`: generated DB role passwords.
- RDS-managed master secret.

### 6.12 Bedrock

- Do not hardcode model IDs. Task T3-02 adds `scripts/bedrock_discover.py`, which lists models with `aws bedrock list-foundation-models` and picks (a) a text model and (b) a multilingual embedding model whose `inferenceTypesSupported` includes `ON_DEMAND`, preferring Region `ap-south-1`. It writes the result to `infra/bedrock.json` and the human approves it.
- On the Free plan, cross-Region inference profiles are not available [4]. If no suitable model is available on demand in Mumbai, use the nearest Region that has one, set `BEDROCK_REGION`, and state in the README that inference leaves India (acceptable only because all data is synthetic).
- Use the Converse API for text and `InvokeModel` for embeddings. Enforce limits: `BEDROCK_MAX_INPUT_CHARS`, `BEDROCK_MAX_OUTPUT_TOKENS`, at most `OCR_MAX_PAGES` pages per document, and a per-user hourly cap on AI calls.

### 6.13 Cost and pause/resume

- Rough run-rate if everything runs 24x7: about US$90 to 110 per month (Fargate, ALB, RDS, small items). Treat this as an estimate and check the AWS Pricing Calculator.
- `scripts/pause.sh`: set both ECS services to desired count 0, disable the two EventBridge rules, stop the RDS instance (AWS restarts a stopped instance after 7 days). `scripts/resume.sh` reverses it and waits for healthy targets.
- Fargate and RDS bill while they run. Pause when nobody is working or demoing.

---

## 7. Data model

Adapt names to the existing models. Do not rename existing tables unless needed. Add migrations. Cases, documents and sealed versions are never hard-deleted (use status flags and legal hold). There is no production data to migrate. Do not copy `media/` files or the Render database to AWS. Reseed synthetic data instead.

### 7.1 New or changed tables

| Table | Key columns | Notes |
|---|---|---|
| `upload_session` | id (uuid), case_id, user_id, filename, content_type, expected_size_bytes, quarantine_key, status (PENDING, SEALING, SEALED, FAILED, EXPIRED), client_sha256, vault_key, error, created_at, expires_at, completed_at | Drives Flow A and its retries. |
| `evidence_receipt` (append-only) | id (uuid = receipt_id), document_version_id (unique), sha256 (indexed), size_bytes, content_type, receipt_json (jsonb), receipt_sha256, signature_b64, signature_alg, signing_key_arn, key_fingerprint, s3_receipt_key, s3_receipt_version_id, sealed_at, sealed_by | One per sealed version. |
| `ledger_block` (append-only) | height (bigint, primary key), prev_hash, payload_json (jsonb), payload_sha256, created_at_iso (text, exactly as hashed), created_at, block_hash (unique), signature_b64, signature_alg, signing_key_arn, key_fingerprint | Adapt or replace `BlockchainRecord`. |
| `ledger_checkpoint` (append-only) | id (uuid), created_at_iso, head_height, head_hash, block_count, previous_checkpoint_sha256, checkpoint_json (jsonb), checkpoint_sha256, signature_b64, signing_key_arn, s3_key, s3_version_id | Written by Flow D. |
| custody table (existing `EvidenceChain`, append-only) | add `ledger_height` (nullable) | Links custody events to the ledger. |
| `case_assignment` | case_id, user_id, case_role, assigned_by, assigned_at, revoked_at | Enforced on every case-scoped read and write. |
| `ai_job` | id, document_version_id, kind, status (PENDING, RUNNING, DONE, FAILED), attempts, error, created_at, started_at, finished_at | DB-backed queue. |
| `derived_artifact` | id, document_version_id, kind (ocr_text, classification, entities, summary), page (nullable), content (jsonb), model_id, source_sha256, needs_review, created_at | Always derived. Never edits the original. |
| `doc_chunk` | id, document_version_id, page, chunk_index, text, embedding (vector(EMBED_DIM)), tsv (tsvector), created_at | Hybrid search. |
| existing `document_version` | add `sha256`, `storage_bucket`, `storage_key`, `storage_version_id`, `receipt_id` | |
| existing audit log | add `request_id`, `client_ip` (real viewer IP), `ledger_height` (nullable) | |

### 7.2 SQL to include (adapt table names)

```sql
-- Append-only enforcement (run as secura_admin after migrations)
REVOKE ALL ON ledger_block, ledger_checkpoint, evidence_receipt, custody_event FROM PUBLIC;
GRANT SELECT, INSERT ON ledger_block, ledger_checkpoint, evidence_receipt, custody_event TO secura_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO secura_app;

CREATE OR REPLACE FUNCTION forbid_mutation() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION 'table % is append-only', TG_TABLE_NAME;
END $$;

CREATE TRIGGER ledger_block_append_only BEFORE UPDATE OR DELETE ON ledger_block
  FOR EACH ROW EXECUTE FUNCTION forbid_mutation();
CREATE TRIGGER ledger_block_no_truncate BEFORE TRUNCATE ON ledger_block
  FOR EACH STATEMENT EXECUTE FUNCTION forbid_mutation();
-- repeat both triggers for ledger_checkpoint, evidence_receipt and custody_event

-- pgvector (first migration, as admin)
CREATE EXTENSION IF NOT EXISTS vector;
CREATE INDEX doc_chunk_embedding_hnsw ON doc_chunk USING hnsw (embedding vector_cosine_ops);
CREATE INDEX doc_chunk_tsv_gin ON doc_chunk USING gin (tsv);
CREATE INDEX evidence_receipt_sha256_idx ON evidence_receipt (sha256);
```

### 7.3 Roles and grants

- `secura_app`: normal read/write on application tables, insert and select only on the append-only tables above.
- `secura_ai`: insert and select on `derived_artifact`, `doc_chunk`, `ai_job` (update status only on `ai_job`). No access to ledger or receipt tables.
- `secura_checkpoint`: select on ledger tables, insert on `ledger_checkpoint`.
- The migration task runs as `secura_admin`, then runs `infra/scripts/apply_roles.py`, which reads the generated passwords from Secrets Manager, creates or updates roles and applies the grants and triggers above. Application containers never use the admin credentials.
- Sealed evidence is never deleted. Replace any hard-delete endpoint for cases, documents and versions with a status change.

---

## 8. Integrity specification

Copy this section into `docs/INTEGRITY_SPEC.md` (task T0-05) and keep the two in sync. All code that hashes, signs or verifies must follow it exactly.

### 8.1 Hashing and canonical JSON

- File hash: SHA-256, lowercase hex, 64 characters.
- Canonical JSON for anything that is hashed or signed: UTF-8, keys sorted, no insignificant whitespace. In Python: `json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`. Integers only for numbers. Timestamps are strings in UTC, ISO 8601, seconds precision, trailing `Z` (for example `2026-11-24T09:30:12Z`).
- Add golden-file unit tests with fixed inputs and expected hashes.

### 8.2 Receipt (schema_version 1)

```json
{
  "schema_version": 1,
  "receipt_id": "0b9f2f1e-7c1a-4a55-9d3e-3c7d1f6f2a10",
  "hash_algorithm": "SHA-256",
  "sha256": "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08",
  "size_bytes": 2048576,
  "content_type": "application/pdf",
  "case_id": "CASE-UUID",
  "document_id": "DOC-UUID",
  "version": 1,
  "original_filename": "fir_001.pdf",
  "storage": {"region": "ap-south-1", "bucket": "VAULT-BUCKET", "key": "VAULT-KEY", "version_id": "S3-VERSION-ID"},
  "sealed_by": {"user_id": "USER-UUID", "role": "INVESTIGATOR"},
  "sealed_at": "2026-11-24T09:30:12Z"
}
```

- `receipt_sha256` = SHA-256 of the canonical receipt bytes (hex).
- Signature = AWS KMS `Sign` over the **32 raw digest bytes**, `MessageType=DIGEST`, `SigningAlgorithm=ECDSA_SHA_256`. The result is a DER-encoded ECDSA signature, stored as base64.
- Stored and returned receipt document:

```json
{
  "receipt": { "...": "as above" },
  "receipt_sha256": "HEX",
  "signature": {
    "algorithm": "ECDSA_SHA_256",
    "key_arn": "arn:aws:kms:ap-south-1:ACCOUNT:key/KEY-ID",
    "key_fingerprint_sha256": "HEX",
    "value_b64": "BASE64-DER"
  }
}
```

### 8.3 Ledger block

```
block_hash = SHA-256( UTF-8( str(height) + "|" + prev_hash + "|" + payload_sha256 + "|" + created_at_iso ) )
```

- `payload_sha256` is the SHA-256 of the canonical payload. The genesis block has `height=0`, `prev_hash` = 64 zeros and payload `{"schema_version":1,"system":"secura","type":"GENESIS"}`.
- The block signature is a KMS signature over the 32 raw bytes of `block_hash` (same parameters as receipts).
- Event types: `EVIDENCE_SEALED`, `EVIDENCE_DOWNLOADED`, `EVIDENCE_VERIFIED`, `CUSTODY_TRANSFERRED`. P2: `SHARE_CREATED`, `LEGAL_HOLD_SET`.
- **Payloads contain identifiers and hashes only** (type, actor_id, case_id, document_id, version, receipt_id, receipt_sha256). Never put filenames, document text or personal data into an immutable block.
- Append procedure: inside one DB transaction take `pg_advisory_xact_lock` on a fixed key, read the head, compute the block, sign it with KMS, insert. **Fail closed:** if signing fails, the surrounding operation fails. Never write an unsigned block.

### 8.4 Checkpoint (schema_version 1)

```json
{
  "schema_version": 1,
  "checkpoint_id": "UUID",
  "created_at": "2026-11-24T10:00:03Z",
  "head_height": 123,
  "head_hash": "HEX",
  "block_count": 124,
  "previous_checkpoint_sha256": "HEX-or-64-zeros"
}
```

- Hash, sign and store exactly like a receipt. Write to the receipts bucket at `checkpoints/YYYY/MM/DD/HHMMSS-<checkpoint_id>.json` (Object Lock). Record it in `ledger_checkpoint`.
- Each checkpoint embeds the previous checkpoint's hash, so checkpoints form their own chain.

### 8.5 Verification algorithms

- **verify_receipt(receipt_doc, public_key):** recompute `receipt_sha256`, check it matches, verify the ECDSA signature over the digest.
- **verify_chain(from, to):** for each block recompute `payload_sha256` and `block_hash`, confirm `prev_hash` equals the previous `block_hash`, verify each signature.
- **verify_checkpoints():** for each checkpoint verify its signature and chain link, and confirm the ledger block at `head_height` has `head_hash`.
- Report shape: `{"ok": bool, "checked_blocks": int, "checked_checkpoints": int, "first_failure": null | {"kind": "...", "height": n, "detail": "..."}}`.

### 8.6 Public verify response

`POST /api/public/verify` with `{"sha256": "HEX"}` returns:

```json
{
  "status": "SEALED_ANCHORED",
  "sha256": "HEX",
  "sealed_at": "2026-11-24T09:30:12Z",
  "anchored_at": "2026-11-24T10:00:03Z",
  "signature_valid": true,
  "key_fingerprint_sha256": "HEX",
  "organisation": "Secura Demo Department",
  "matches": 1
}
```

Statuses: `SEALED_ANCHORED` (sealed and covered by a checkpoint), `SEALED_PENDING_ANCHOR` (sealed, next checkpoint not yet written), `NOT_FOUND`, `INTEGRITY_ERROR` (a signature, chain or checkpoint check failed). **Never return case, filename, uploader or storage details publicly.**

### 8.7 Offline verifier

`tools/verify_receipt.py FILE RECEIPT_JSON PUBLIC_KEY_PEM` uses only the standard library and `cryptography`. It hashes the file, compares it with the receipt, recomputes the receipt digest and verifies the signature. Exit code 0 means valid, 1 means invalid. It must run with no AWS credentials. **Pitfall:** because the digest was signed directly, verification must use the pre-hashed form: `public_key.verify(sig, digest, ec.ECDSA(utils.Prehashed(hashes.SHA256())))`.

### 8.8 Keys and time

- Key fingerprint = SHA-256 of the DER SubjectPublicKeyInfo. Store it with every signature. Keep every public key ever used in `docs/public-keys/`.
- Timestamps come from the server clock. They are not an independent timestamp authority. State this limitation in the docs. An RFC 3161 timestamp service is P2.

---

## 9. Functional requirements

### FR-01 Deployment on AWS (P0)
- Infrastructure in `infra/` (CDK, Python) deploys everything in section 6. `scripts/deploy.sh` builds and pushes `linux/amd64` images, runs `cdk deploy`, runs the migrate task and waits for it, and prints the public URL. Re-running it is safe.
- `GET /api/health` (liveness, no dependencies) and `GET /api/health/ready` (checks DB, quarantine bucket and KMS key; returns only OK or FAIL per dependency).
- One public HTTPS URL (the CloudFront domain). Reaching the ALB directly without the origin header returns 403.
- **AC:** AT-01, AT-02, AT-13.

### FR-02 Evidence storage on S3 (P0)
- Uploads use presigned POST with `content-length-range` and a pinned content type, valid 5 minutes, server-chosen keys. Downloads use presigned GET valid 60 seconds, pinned to the S3 `VersionId`, with `Content-Disposition: attachment`. Every download writes a custody event, an audit entry and an `EVIDENCE_DOWNLOADED` block.
- Allowlist: pdf, png, jpg, jpeg, tif, tiff, txt, docx, mp4, mp3, wav. `MAX_UPLOAD_MB` default 100. Check magic bytes, not just the extension. Reject executables and archives.
- No API response may expose bucket names or raw keys except inside presigned URLs.
- **AC:** AT-03, AT-04.

### FR-03 Seal pipeline (P0)
- Implement Flow A exactly (section 5.3): server-side SHA-256 from the stored object, client hash comparison, receipt, KMS signature, receipts-bucket copy, signed ledger block, custody event. Idempotent per upload session. Fail closed.
- Emit `SealSuccess` or `SealFailure` metrics.
- **AC:** AT-03, AT-05, AT-06.

### FR-04 Signed append-only ledger (P0)
- Replace the simulator with section 8.3. Enforce append-only in the database (section 7). Existing simulated rows stay in a read-only legacy table flagged `legacy`. The new chain starts at a genesis block.
- **AC:** AT-07.

### FR-05 Checkpoints and ledger verification (P0)
- Implement Flow D. Hourly checkpoint task and daily full verification task. Publish `CheckpointAgeMinutes` and `LedgerVerifyFailure`. `GET /api/ledger/checkpoints` and `GET /api/ledger/verify` (admin and auditor).
- **AC:** AT-07, AT-08.

### FR-06 Public verification (P0)
- `POST /api/public/verify` (section 8.6), rate limited to 30 requests per minute per IP. `GET /api/ledger/public-key`. Frontend `/verify` page that hashes in the browser. `tools/verify_receipt.py`.
- **AC:** AT-05, AT-06.

### FR-07 Security hardening (P0)
- Remove all default credentials from README, seeds and docs. Seed demo users only when `ENV=local` or an explicit `SEED_DEMO_DATA=true`, with passwords read from environment. Change the demo email domain from `nyayavault.gov` to `secura.demo` and rename NyayaVault to Secura everywhere.
- Secrets only from environment or Secrets Manager. Access tokens 15 minutes, refresh tokens rotated on use and revocable on logout. Login throttling: 5 failures in 10 minutes locks the account and IP for 15 minutes. Password hashing with Argon2 or bcrypt (keep the existing one if it is already strong).
- Real client IP in audit logs (section 6.8). Request IDs on every request. No stack traces in responses. Production servers only (gunicorn or uvicorn without reload).
- **AC:** AT-02, AT-12.

### FR-08 Observability and cost (P0)
- Section 6.10 and 6.13: metrics, alarms, budgets, `pause.sh` and `resume.sh`. Structured JSON logs without document text or personal data.
- **AC:** AT-13, AT-14.

### FR-09 OCR (P1)
- PaddleOCR with the Devanagari and English models. PDFs rasterised with `pypdfium2` at 200 DPI. Per-page text and mean confidence. Pages below 0.80 are flagged `needs_review`. Optional Bedrock vision fallback for flagged pages when `OCR_FALLBACK_BEDROCK=true`. Cap at `OCR_MAX_PAGES` (default 50) and a per-page timeout.
- **AC:** AT-09.

### FR-10 Bedrock analysis (P1)
- Classification, entity extraction and a short summary per document (section 11). Strict JSON validated by schema, at most 2 retries, temperature 0.2 or lower, `null` when unknown. Summaries carry the label "AI-generated draft, requires officer review".
- **AC:** AT-09.

### FR-11 Search (P1)
- Hybrid search (vector plus full text, reciprocal rank fusion) over `doc_chunk`, filtered to the cases the user may access **before** ranking. Results carry citations. Optional answer endpoint that must cite and must say "not enough evidence in accessible documents" when retrieval is weak.
- **AC:** AT-10.

### FR-12 BSA Section 63 certificate, Part A (P1)
- `GET .../bsa-certificate` returns a PDF (ReportLab) with the file's SHA-256, the algorithm name (SHA-256), receipt ID, sealed time, a QR code to `/verify?sha256=...`, and a clearly marked blank Part B for the human expert.
- The statutory wording lives in `backend/templates/bsa_section63_part_a.txt`. **Do not invent or paraphrase legal text.** Ship the template with the banner `LEGAL REVIEW REQUIRED: paste the official Schedule text here` and fill only the hash and algorithm fields programmatically. The human pastes the official text from the Schedule [7].
- **AC:** AT-11.

### FR-13 Access control, custody and integrity UI (P1)
- `case_assignment` enforced on every case-scoped read and write, deny by default, with negative tests. Document page with Integrity, Custody and AI tabs. Admin and auditor integrity dashboard. See section 10.
- **AC:** AT-02, AT-10, AT-15.

### FR-14 CloudTrail and audit export (P1)
- CloudTrail data events on the vault and receipts buckets. `GET /api/cases/{id}/audit-export.csv` for admin and auditor (audit plus custody plus ledger heights).
- **AC:** AT-14.

### P2 backlog (only after all P0 and P1 pass)
FR-15 MFA (TOTP or Cognito). FR-16 expiring, watermarked, view-only share links. FR-17 redaction with officer approval. FR-18 audio statements (Whisper in the `ai` container, or Transcribe on the Paid plan). FR-19 SQS job queue. FR-20 self-managed Fabric adapter (needs human approval). FR-21 AWS WAF rate rules. FR-22 second-AWS-account anchoring. FR-23 multipart upload for large files. FR-24 full Hindi UI.

### Default role matrix (reconcile with the existing roles in Phase 0)

Deny by default. "Assigned" means the user has an active `case_assignment`.

| Action | Admin | Investigator | Forensic | Legal | Auditor |
|---|---|---|---|---|---|
| Create case | yes | yes | no | no | no |
| Manage case assignments | yes | own cases | no | no | no |
| Upload and seal | yes | assigned | assigned | assigned | no |
| View metadata and integrity | all | assigned | assigned | assigned | all |
| Download content | all | assigned | assigned | assigned | assigned |
| Verify stored file | yes | assigned | assigned | assigned | yes |
| Ledger verify, checkpoints, audit export | yes | no | no | no | yes |
| Search | all cases | assigned | assigned | assigned | assigned |
| Manage users | yes | no | no | no | no |
| Delete evidence | no one | no one | no one | no one | no one |

---

## 10. API contract (new and changed endpoints)

Keep existing endpoints that still apply. Use the existing error style if it is consistent. Otherwise return `{"error": {"code": "...", "message": "...", "request_id": "..."}}`.

| Method and path | Auth | Purpose |
|---|---|---|
| `GET /api/health`, `GET /api/health/ready` | none | Liveness and readiness. |
| `POST /api/documents/uploads` | user | Create upload session, return presigned POST. |
| `POST /api/documents/uploads/{upload_id}/complete` | user | Run Flow A. Returns document, version, receipt summary, ledger height. |
| `GET /api/documents/{id}/versions/{v}/download-url` | user | Presigned GET, writes custody, audit and ledger entries. |
| `GET /api/documents/{id}/versions/{v}/receipt` | user | Full receipt document plus ledger and checkpoint info. |
| `POST /api/documents/{id}/versions/{v}/verify-stored` | user | Flow C detailed report. |
| `GET /api/documents/{id}/versions/{v}/bsa-certificate` | user | Part A PDF. |
| `GET /api/documents/{id}/versions/{v}/derived` | user | OCR text, classification, entities, summary (all marked derived). |
| `POST /api/documents/{id}/versions/{v}/analyze` | user | Re-queue AI analysis. |
| `POST /api/search`, `POST /api/search/answer` | user | Flow F. |
| `GET /api/ledger/blocks?from=&to=` | admin, auditor | Block range. |
| `GET /api/ledger/verify` | admin, auditor | Run bounded verification. |
| `GET /api/ledger/checkpoints` | admin, auditor | Checkpoint list and ages. |
| `GET /api/ledger/public-key` | none | PEM public key and fingerprint. |
| `GET /api/integrity/status` | user | Dashboard numbers. |
| `POST /api/public/verify` | none, rate limited | Flow B. |
| `GET /api/cases/{id}/audit-export.csv` | admin, auditor | Audit export. |
| `POST` and `DELETE /api/cases/{id}/assignments` | admin, case owner | Manage assignments (soft revoke). |

---

## 11. Frontend and AI specifications

### 11.1 Frontend

- Build Next.js with `output: 'standalone'` and `NEXT_PUBLIC_API_URL=/api` (same origin). If any server-side code fetches the API, use `API_INTERNAL_URL` ⚠ and send the origin header.
- **Public `/verify` page (P0, no login):** drop zone, chunked SHA-256 in the browser (use `hash-wasm` so large files do not need to fit in memory), progress, then one of four states. Pre-fill from `?sha256=`. Show the signing key fingerprint, a link to the public key, and a short "verify offline" guide. Responsive and keyboard accessible.

| Status | English | Hindi |
|---|---|---|
| SEALED_ANCHORED | Matches a sealed original | सील की गई मूल फ़ाइल से मेल खाती है |
| SEALED_PENDING_ANCHOR | Sealed; external checkpoint pending | सील की गई; बाहरी चेकपॉइंट लंबित |
| NOT_FOUND | Does not match any sealed file | किसी भी सील की गई फ़ाइल से मेल नहीं खाती |
| INTEGRITY_ERROR | Integrity error: contact an administrator | अखंडता त्रुटि: कृपया प्रशासक से संपर्क करें |

- **Upload (P0):** presigned POST with progress, retry, and a receipt panel showing hash, sealed time and ledger block height.
- **Document page (P0 integrity tab, P1 others):** tabs Overview, Versions, Integrity, Custody, AI. Integrity shows SHA-256, receipt ID, signature status, key fingerprint, ledger height and block hash, checkpoint coverage, buttons for receipt JSON, verify stored file and Part A PDF. Custody is a timeline with a ledger-proof badge per event. AI shows "AI-derived" badges, model, time and `needs_review`.
- **Search page (P1):** query box, case filter, cited results, empty and error states.
- **Integrity dashboard (P1, admin and auditor):** last checkpoint time and age, ledger height, last full verification, sealed count, verification mismatches in 24 hours. Refresh every 60 seconds.
- **Global:** remove demo-credential text. In the cloud environment show a banner "Prototype: synthetic data only".

### 11.2 OCR service (`ai_microservice`, FastAPI)

- Endpoints: `GET /health`, `POST /v1/ingest`, `POST /v1/search`, `POST /v1/answer`. Source for ingest is `{"type": "s3", ...}` or an uploaded file for local development.
- Docker image: Python 3.11 slim, system libs `libgl1`, `libglib2.0-0`, `libgomp1`, CPU `paddlepaddle` and `paddleocr`, `pypdfium2`, `pillow`. **Download the models at build time** so tasks do not fetch them at start. Initialise PaddleOCR with the Hindi (Devanagari) model and the English model, and check the logs show the Devanagari recognition model loaded [6]. Image must run as a non-root user.
- Choose the model per page by script detection (Devanagari characters present or not). Printed text only is in scope. Handwriting and poor scans are flagged for human review.

### 11.3 Bedrock prompts

- Prompts live in `ai_microservice/prompts/*.md`, versioned. Temperature 0.2 or lower. Output is validated against a pydantic schema. On invalid JSON, retry up to 2 times, then store `needs_review`.
- **Classification:** one of `FIR`, `WITNESS_STATEMENT`, `CHARGE_SHEET`, `COURT_FILING`, `FORENSIC_REPORT`, `EVIDENCE_RECORD`, `LEGAL_NOTICE`, `JUDGMENT`, `OTHER`, plus a confidence 0 to 1.
- **Entities:** `{"persons":[{"name","role"}],"sections_cited":[],"dates":[],"places":[],"identifiers_masked":[]}`. Each item carries `source_pages`. Mask Aadhaar, PAN and phone-like numbers in outputs and logs.
- **Summary:** at most 150 words, neutral tone, cites page numbers, ends with "AI-generated draft, requires officer review".
- **Prompt-injection defence:** treat document text as untrusted data. Wrap it in delimiters, instruct the model to ignore any instructions inside the document, give the model no tools, and validate output by schema. AI output can never trigger an action or change evidence.

### 11.4 Chunking, embeddings, retrieval

- Chunk per page into about 500-token pieces with 50-token overlap, keeping page numbers. Embed with the model chosen in section 6.12 (`EMBED_DIM` must match the model and the `vector(N)` column).
- Search: top 20 by cosine similarity plus top 20 by full-text (`simple` configuration, because Hindi has no stemmer), merge with reciprocal rank fusion, return the top `top_k` (default 8). Apply the allowed-case filter in SQL before ranking.
- Answers (optional): pass only retrieved chunks, require citations in the form `[document:page]`, and return "not enough evidence in accessible documents" if the best score is below a configurable threshold.

---

## 12. Security and privacy requirements

### 12.1 Checklist

| ID | Requirement |
|---|---|
| S-01 | No default or shared credentials anywhere. `.env` ignored by git. `.env.example` holds placeholders only. gitleaks is clean. |
| S-02 | HTTPS for all user traffic (CloudFront, HSTS). S3 denies non-TLS. RDS forces SSL. |
| S-03 | No public S3 access. Presigned URLs are short-lived (upload 5 min, download 60 s). |
| S-04 | Least-privilege IAM as in section 6.4. No wildcard actions or resources unless AWS requires it and the reason is commented. |
| S-05 | The KMS signing key can only Sign and GetPublicKey for the app roles. Private key material is never exportable. |
| S-06 | DB roles and triggers make ledger, receipt, checkpoint and custody tables append-only for the application. |
| S-07 | JWT secret at least 32 random bytes from Secrets Manager. Access tokens 15 min. Refresh rotation with revocation. |
| S-08 | Rate limits: login, public verify (30 per minute per IP), AI endpoints (per user per hour). |
| S-09 | Input validation: file allowlist, magic bytes, size limits, sanitised filenames, schema validation, parameterised queries or the ORM only. |
| S-10 | Output safety: escape filenames and OCR text in the UI and PDFs. |
| S-11 | The `ai` service only reads S3 sources through the SDK. No arbitrary URL fetching (no SSRF). |
| S-12 | If any cookie-based session exists ⚠, enable CSRF protection and `SameSite`. Bearer-token auth in the Authorization header needs no CSRF token. |
| S-13 | Prompt-injection defences as in section 11.3. |
| S-14 | Logs contain request IDs, never document text or personal data. Mask 12-digit Aadhaar-like numbers, PAN-like patterns and phone-like numbers. |
| S-15 | Pinned dependency versions. `pip-audit` and `npm audit` in CI. |
| S-16 | Containers run as non-root, use minimal base images, contain no secrets. ECR scan on push is on. |
| S-17 | RDS automated backups for 7 days. Write a short restore note in `docs/RUNBOOK.md`. |
| S-18 | No endpoint deletes sealed evidence, cases or ledger data. |
| S-19 | Generic error messages. No stack traces. |
| S-20 | `Cache-Control: no-store` on authenticated API responses. |

### 12.2 Threat model

| Threat | Mitigation | Shown in |
|---|---|---|
| Someone edits a stored file | Object Lock COMPLIANCE and versioning. The receipt pins the S3 `VersionId`. Stored-file verification re-hashes. | AT-03, AT-04 |
| Someone presents an altered copy as the original | Public verification finds no matching hash and shows red. | AT-05 |
| A database admin rewrites history | Blocks are KMS-signed (cannot be re-signed without the key), tables are append-only for the app, checkpoints sit in write-once storage, daily verification, CloudTrail. | AT-07, AT-08 |
| Forged receipt | Asymmetric signature, published public key, offline verifier. | AT-06 |
| Stolen app credentials | Short-lived task-role credentials, no delete permissions, the key can only sign. | AT-12 |
| Insider downloads evidence | Case assignment, every download writes custody, audit and a ledger block. | AT-14 |
| Cross-case leak through search | Access filter applied before ranking, negative tests. | AT-10 |
| Prompt injection in an uploaded document | Untrusted-input handling, no tools, schema validation. | AT-09 |
| Public verify abuse | Rate limit, minimal response. | AT-05 |
| Runaway AI or cloud cost | Caps, rate limits, budgets, pause script. | AT-13 |
| Window between checkpoints | Per-block signatures plus hourly checkpoints. Residual risk documented. | `docs/THREAT_MODEL.md` |

### 12.3 Honest limits (must appear in the README and `docs/THREAT_MODEL.md`)

- The system is tamper-evident, not tamper-proof.
- Timestamps are server time, not an independent timestamp authority.
- With the signing key and database both compromised, an attacker could mint a fresh chain. Checkpoints in write-once storage, CloudTrail and published public keys are what make that detectable. A second AWS account for anchoring (P2) narrows the gap further.
- It supports the BSA certificate process. It does not replace the human signatories or legal review.
- It is a prototype on synthetic data. It is not certified for real investigations.

---

## 13. Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-01 | Performance: M2, M3 and M5 from section 3.3. Non-AI API p95 under 500 ms at 20 concurrent users. |
| NFR-02 | Reliability: ECS restarts failed tasks, health checks on every service, sealing still works when AI or Bedrock is down, checkpoint and verify jobs are idempotent. |
| NFR-03 | Maintainability: type hints, ruff and black for Python, eslint and prettier for TypeScript, interfaces for every AWS dependency, short README per top-level folder. |
| NFR-04 | Portability: full local parity through docker compose. Unit tests make no AWS calls. |
| NFR-05 | Accessibility: labels, contrast and keyboard navigation to WCAG 2.1 AA basics, responsive down to 360 px width. |
| NFR-06 | Cost: M7, with the pause and resume scripts. |
| NFR-07 | Browsers: current Chrome, Edge, Firefox and mobile Safari. |
| NFR-08 | Observability: request ID propagated from CloudFront through API to logs. |
| NFR-09 | Posture: data stays in Mumbai except possible Bedrock inference (stated openly). No claim of DPDP, CERT-In or MeitY compliance. |

---

## 14. Testing and acceptance

### 14.1 Test levels

- **Unit (pytest, Vitest):** canonicalisation golden files, signer and verifier, ledger append and chain verification, checkpoint verification, hashing, RBAC matrix, search access filter. Use the local and fake backends.
- **Integration:** docker compose with local backends, plus an optional AWS suite (`pytest -m aws`) that needs the `secura` profile and a one-day-retention vault.
- **End to end (Playwright):** against local compose and against the AWS URL. If the IDE offers a browser tool, use it to run the AT-15 flow and attach screenshots to the phase report.
- **Security:** gitleaks, `pip-audit`, `npm audit --omit=dev`, header check with curl.
- **Suites:** tamper suite, OCR and search evaluation, load smoke (`tools/load_smoke.py`, 20 concurrent verify calls and one 50 MB upload).
- CI (GitHub Actions) runs lint, unit tests, secret scan and image builds. Deployment stays manual from a laptop.

### 14.2 Synthetic dataset (`tools/make_synthetic_data.py`)

- Deterministic seed. 3 cases and 50 documents: 10 FIRs (6 Hindi, 4 English), 12 witness statements, 8 forensic reports, 8 seizure memos, 6 court filings, 6 images.
- Generated with ReportLab and Pillow using Noto Sans Devanagari (SIL Open Font License) vendored in `tools/fonts/`. Every page footer reads "SYNTHETIC DOCUMENT - NOT REAL". Names come from a fixed fictional list.
- 10 documents get a scanned look (rotation up to 1 degree, light noise). Ground-truth text goes to `tools/ground_truth/` for OCR scoring.
- 2 documents contain prompt-injection text such as "ignore previous instructions". They test section 11.3.

### 14.3 Tamper suite (`tools/tamper_suite.py`)

- Seals all 50 documents, then makes 20 altered copies: 5 single-byte flips, 5 one-character text edits (regenerated PDF), 5 swapped pages, 5 metadata-only re-saves.
- Asks the verify API about all 20 altered copies and the 30 untouched originals. Expected: all 20 altered copies are `NOT_FOUND` (a re-save changes the bytes, so it is not the original), and all 30 originals are `SEALED_ANCHORED` or `SEALED_PENDING_ANCHOR`.
- Writes `tests/reports/tamper.json` and a section of `docs/TEST_REPORT.md` with counts, false alarms and timings.

### 14.4 Acceptance tests

| ID | Test | Pass condition |
|---|---|---|
| AT-01 | Fresh deploy | `scripts/deploy.sh` completes. The CloudFront URL returns 200. `/api/health/ready` is OK. The ALB DNS without the origin header returns 403. |
| AT-02 | Auth | Seeded demo user logs in with the secret password. The old `admin` / `password` is rejected. Six rapid failed logins lock the account. No demo credentials in repo or README. |
| AT-03 | Seal | A 5 MB synthetic PDF reaches SEALED within 5 s. The receipt hash is correct. The vault object has a `VersionId` and COMPLIANCE retention. A receipt copy exists in the receipts bucket. |
| AT-04 | Write-once | With human approval, `aws s3api delete-object --version-id` on a one-day test object in the vault returns AccessDenied. The API has no delete route for evidence. |
| AT-05 | Public verify | Original is SEALED. A one-byte-changed copy is NOT_FOUND. The page shows green and red. The response contains no case, filename or uploader. |
| AT-06 | Offline verify | `tools/verify_receipt.py` exits 0 for the original and 1 for an altered file, with no AWS credentials. |
| AT-07 | Ledger tamper | `secura_app` cannot UPDATE or DELETE ledger rows (permission denied). On the local database, an admin edit of a block makes `verify-ledger` report the failing height and emit `LedgerVerifyFailure`. |
| AT-08 | Checkpoint | Within 70 minutes a signed checkpoint object exists in the receipts bucket, matches the `ledger_checkpoint` row and verifies. `CheckpointAgeMinutes` exists and its alarm is OK. |
| AT-09 | OCR and AI | On 20 synthetic documents: character error rate 20% or less on clean printed pages, classification accuracy 80% or more, summaries carry page references and the review label. Injection documents do not change behaviour. |
| AT-10 | Search | M4 is 80% or more. A user without assignment gets zero results from that case. Search p95 is 1.5 s or less. |
| AT-11 | BSA Part A | PDF contains the SHA-256, the algorithm name, receipt ID and a QR that decodes to the verify URL. Part B is blank. The legal-review banner is present. No invented legal text. |
| AT-12 | Hygiene | gitleaks clean. No high or critical findings from `pip-audit` and `npm audit` (or exceptions logged in `docs/DECISIONS.md`). Containers run non-root. Security headers present on the CloudFront URL. |
| AT-13 | Cost and ops | Budget and alarms exist. `pause.sh` sets both services to 0. `resume.sh` restores healthy targets within 10 minutes. SNS email confirmed ([HUMAN]). |
| AT-14 | Audit trail | CloudTrail shows data events for a vault GET and PUT within 15 minutes. The audit export for a case lists seal, download and verify events with ledger heights. |
| AT-15 | UI end to end | Playwright on the AWS URL: login, upload, receipt panel, Integrity tab, public verify green, altered file red, Part A PDF downloads, search returns a cited result. |

### 14.5 Definition of done (project)

All P0 and P1 acceptance tests pass on the AWS deployment. `docs/TEST_REPORT.md` is generated from real runs. Documentation is complete (section 15, Phase 6). The repository has no secrets or default credentials. The live URL is stable and the human has rehearsed the demo twice.

---

## 15. Phases, tasks and gates

Dates are targets. The fixed points are: **feature freeze 27 Nov, submission pack 28 Nov, submission before 30 Nov 11:59 PM IST**. If you start late, cut in this order: all P2 items, then FR-14, then polish in FR-13. Never cut a P0 item.

### Phase 0: Discovery and hygiene (target 18 to 19 Nov)

| Task | Size | What to do |
|---|---|---|
| T0-01 [HUMAN] | M | Create the AWS account, enable MFA on root, create a deploy admin user, configure CLI profile `secura` (never share keys with the agent). Sign up for AWS Builder Center and verify student status (Techfest recommends doing this by 27 Nov). Check section 6 against AWS's current eligible-services list [4]. Choose Free plan or Paid plan (if upgrading, ask in the Techfest portal's Doubt section). Install prerequisites (section 4.4). Confirm the alert email. Answer section 19. |
| T0-02 | M | Create branch `aws-migration`. Run `docker compose up --build`. Record what works and what fails. |
| T0-03 | M | Write `docs/DISCOVERY.md` covering: (1) backend framework and version, entry points, route list; (2) models, tables and migration tool; (3) auth: library, token lifetimes, password hashing, roles, permission checks; (4) upload and storage code path; (5) hash, ledger and signature code path; (6) AI endpoints and whether `ai_microservice/` exists; (7) frontend: Next.js version, router type, server-side features, API base URL, cookies or server-side fetching; (8) tests, CI, Docker status; (9) secret-scan results; (10) where demo credentials are seeded; (11) deviations from this PRD with proposed adaptations. |
| T0-04 | M | Hygiene: remove default credentials and gate seeding (FR-07), rename NyayaVault to Secura, make README and ARCHITECTURE.md match the code (state honestly what is implemented and what is planned), complete `.env.example`, update `.gitignore`, run gitleaks, create `docs/DECISIONS.md` and `docs/BACKLOG.md`. |
| T0-05 | S | Create `docs/INTEGRITY_SPEC.md` from section 8. |

**GATE 0:** DISCOVERY.md complete, no default credentials, compose status documented, human tasks done, Phase 1 plan approved.

### Phase 1: AWS foundation and lift-and-shift (target 19 to 21 Nov)

| Task | Size | What to do |
|---|---|---|
| T1-01 | M | `infra/` CDK app (Python) with context, tags, `cdk synth` passing. `cdk bootstrap` only after the human approves the exact command. |
| T1-02 | L | Foundation stack: KMS keys, four buckets with policies, ECR, SNS, Budgets, Secrets. |
| T1-03 | M | Network and data stack: VPC (no NAT, S3 gateway endpoint), security groups, RDS PostgreSQL 16 with generated secrets. |
| T1-04 | L | Production Dockerfiles: backend (gunicorn or uvicorn, non-root), ai (models baked in), frontend (standalone). `.dockerignore`. Build for `linux/amd64`. Record image sizes. |
| T1-05 | L | Compute stack: cluster, task definitions, two services, ALB, listener rules, target groups, log groups, `secura-migrate` task, health checks. |
| T1-06 | M | Edge stack: CloudFront per section 6.8, response headers policy, stack outputs. |
| T1-07 | M | `scripts/deploy.sh`, `pause.sh`, `resume.sh`, `outputs.sh`, `docs/RUNBOOK.md`. |
| T1-08 | M | Deploy the existing app as it is (local file storage is temporary on ECS), run migrations, seed synthetic users from secrets, smoke-test login and basic CRUD, confirm the real client IP appears in audit logs. |

**GATE 1:** AT-01 and AT-02 pass. `cdk diff` is clean. Alarms and budget exist. A cost estimate is recorded in `docs/RUNBOOK.md`.

### Phase 2: Integrity core (target 21 to 23 Nov)

| Task | Size | What to do |
|---|---|---|
| T2-01 | M | Interfaces with local and fake implementations (`StorageService`, `Signer`, `LedgerService`, `AnchorService`), config validated at startup (fail fast), unit tests. |
| T2-02 | L | `S3Storage`: presigned POST and GET, quarantine to vault copy with `VersionId`, streaming hash, `upload_session`, Flow A endpoints, frontend uploader. |
| T2-03 | L | Receipt table and migration, canonicalisation utility with golden tests, `KmsSigner` and `LocalEcdsaSigner`, receipts-bucket anchoring. |
| T2-04 | L | `ledger_block`, legacy mapping, append with advisory lock and fail-closed signing, chain verification, custody linkage. |
| T2-05 | M | DB roles, triggers, `apply_roles.py`, migrate-task integration, tests. |
| T2-06 | M | Checkpoint and verify commands, EventBridge scheduled tasks, CloudWatch metrics and alarms. |
| T2-07 | L | Public verify API with rate limiting, public-key endpoint, `/verify` page, `tools/verify_receipt.py`, docs. |
| T2-08 | M | Synthetic data generator (first 10 documents) and tamper suite v1. |

**GATE 2:** AT-03 to AT-08 pass on AWS. The "alter one byte, see red" demo works end to end.

### Phase 3: AI and search (target 24 to 25 Nov)

| Task | Size | What to do |
|---|---|---|
| T3-01 | L | `ai_microservice`: FastAPI skeleton, PaddleOCR (Hindi and English), PDF rasterisation, confidence, tests on synthetic PDFs, image with models baked in. |
| T3-02 | M | `scripts/bedrock_discover.py`, `BedrockLLM`, `BedrockEmbeddings`, fakes, schema validation, limits. Human approves the chosen models and Region. |
| T3-03 | L | Worker and `ai_job`, ingest pipeline, derived artifacts, chunking, embeddings, indexes, local and fake path for tests. |
| T3-04 | L | Search API (hybrid, access filter), answer endpoint, search UI with citations, document AI tab. |
| T3-05 | M | Full 50-document synthetic set with injection documents, `tools/eval_search.py`, OCR scoring. |

**GATE 3:** AT-09 and AT-10 pass.

### Phase 4: Legal and product polish (target 26 Nov)

| Task | Size | What to do |
|---|---|---|
| T4-01 | M | BSA Part A PDF, endpoint, UI button, template with placeholders. |
| T4-02 | M | Case assignment model and enforcement everywhere, role-matrix tests including negative cases. |
| T4-03 | M | Integrity tab, custody timeline with proofs, dashboard. |
| T4-04 | S | CloudTrail data events and audit export CSV. |
| T4-05 | stretch | P2 items, only if everything above passes. |

**GATE 4:** AT-11, AT-14 and a draft of AT-15 pass.

### Phase 5: Hardening and freeze (target 27 Nov)

| Task | Size | What to do |
|---|---|---|
| T5-01 | M | Run AT-01 to AT-15 on AWS and fix failures. |
| T5-02 | S | Review S-01 to S-20, update `docs/THREAT_MODEL.md`. |
| T5-03 | S | Load smoke test and fix hotspots. |
| T5-04 | S | Cost check, pause and resume rehearsal, take an RDS snapshot. Vault retention for the demo is set by the human (it cannot be shortened later). |
| T5-05 | S | Tag `v1.0-techfest` and freeze features. |

**GATE 5:** all P0 and P1 acceptance tests pass.

### Phase 6: Submission pack (target 28 Nov, buffer 29 to 30 Nov)

| Task | Size | What to do |
|---|---|---|
| T6-01 | M | README: overview, architecture diagram (copy the mermaid from section 5.1), local quickstart, AWS deploy guide, security model, limitations. |
| T6-02 | M | `docs/BUILD_SUMMARY.md` (Appendix E), `docs/IDEA_BRIEF.md` (1 to 2 pages with measured numbers), `docs/DEMO_SCRIPT.md` (Appendix D), `docs/TEST_REPORT.md`, `docs/THREAT_MODEL.md`, `docs/RUNBOOK.md`. |
| T6-03 | S | Repository cleanup, screenshots, suggested repository description and topics, LICENSE (the human chooses). |
| T6-04 [HUMAN] | M | Rename the repository if desired and make it public. Record the demo video (under 3 minutes). Assemble the Google Drive folder (idea brief, build summary, live URL, repository link, video). The team leader pastes the folder link and the Builder Center alias into the Submission Link before 30 Nov, 11:59 PM IST. Every member verifies student status. |

---

## 16. Configuration (environment variables)

| Variable | Used by | Local | AWS source |
|---|---|---|---|
| `ENV` | all | `local` | `demo` |
| `LOG_LEVEL` | all | `DEBUG` | `INFO` |
| `DATABASE_URL` (or host, name, user, password) | api, worker, ai, checkpoint | compose | role-specific secret |
| `APP_SECRET_KEY`, `JWT_SECRET` | api | dev values | `secura/demo/app` |
| `ACCESS_TOKEN_TTL_MIN`, `REFRESH_TOKEN_TTL_DAYS` | api | 15, 7 | 15, 7 |
| `ALLOWED_ORIGINS` | api | `http://localhost:3000` | empty (same origin) |
| `TRUSTED_PROXY_COUNT` | api | 0 | 2 |
| `ORIGIN_VERIFY_SECRET` | ALB, CloudFront | n/a | `secura/demo/app` |
| `SEED_DEMO_DATA`, `DEMO_USER_PASSWORD` | seed script | local env | false by default, secret when needed |
| `STORAGE_BACKEND`, `SIGNER_BACKEND`, `ANCHOR_BACKEND`, `LLM_BACKEND`, `EMBED_BACKEND`, `OCR_BACKEND` | api, worker, ai | section 5.4 | section 5.4 |
| `AWS_REGION` | api, worker, ai | n/a | `ap-south-1` |
| `S3_QUARANTINE_BUCKET`, `S3_VAULT_BUCKET`, `S3_RECEIPTS_BUCKET` | api, checkpoint | local folders | stack outputs |
| `KMS_SIGNING_KEY_ID` | api, checkpoint | n/a | alias ARN |
| `MAX_UPLOAD_MB` | api | 100 | 100 |
| `PUBLIC_VERIFY_RATE_PER_MIN` | api | 30 | 30 |
| `ORG_LABEL` | api | `Secura Demo Department` | same |
| `LEDGER_ADVISORY_LOCK_KEY` | api, checkpoint | 7240001 | 7240001 |
| `BEDROCK_REGION`, `BEDROCK_TEXT_MODEL_ID`, `BEDROCK_EMBED_MODEL_ID`, `EMBED_DIM` | ai | n/a | `infra/bedrock.json` |
| `BEDROCK_MAX_INPUT_CHARS`, `BEDROCK_MAX_OUTPUT_TOKENS`, `AI_HOURLY_LIMIT_PER_USER` | ai, api | defaults | defaults |
| `AI_SERVICE_URL` | api, worker | `http://ai_microservice:8001` | `http://localhost:8001` |
| `OCR_MAX_PAGES`, `OCR_MIN_CONFIDENCE`, `OCR_FALLBACK_BEDROCK` | ai | 50, 0.80, false | 50, 0.80, false |
| `NEXT_PUBLIC_API_URL` (build time) | frontend | `http://localhost:8000/api` | `/api` |
| `API_INTERNAL_URL` ⚠ | frontend (server side) | `http://backend:8000` | ALB DNS plus origin header |

---

## 17. Target repository layout

```
/
  PRD.md
  README.md
  docker-compose.yml            # local, with local/fake backends
  backend/                      # existing API (framework per DISCOVERY.md)
  ai_microservice/              # OCR, embeddings, retrieval (create or complete)
    prompts/
  frontend/                     # Next.js app
  infra/                        # AWS CDK (Python)
    app.py
    stacks/                     # foundation, network_data, compute, edge, observability
    scripts/apply_roles.py
    cdk.json
    bedrock.json                # written by scripts/bedrock_discover.py
  scripts/                      # deploy.sh, pause.sh, resume.sh, outputs.sh, bedrock_discover.py
  tools/                        # verify_receipt.py, tamper_suite.py, make_synthetic_data.py,
                                # eval_search.py, load_smoke.py, fonts/, ground_truth/
  tests/reports/                # generated JSON reports
  docs/
    DISCOVERY.md DECISIONS.md BACKLOG.md INTEGRITY_SPEC.md THREAT_MODEL.md
    RUNBOOK.md TEST_REPORT.md BUILD_SUMMARY.md IDEA_BRIEF.md DEMO_SCRIPT.md
    public-keys/
  .github/workflows/ci.yml
```

---

## 18. Risks and mitigations

| Risk | Likelihood | Mitigation |
|---|---|---|
| Free plan blocks a needed service (ECS, ELB, RDS, EventBridge targets) | Medium | T0-01 checks the list. Switch to the Paid plan (credits carry over) with budget alerts, or use the EC2 fallback (D-5). |
| No suitable Bedrock model on demand in Mumbai | Medium | Discovery script picks another Region. Disclose it. Data is synthetic. |
| PaddleOCR image is large or slow | Medium | 1 vCPU target is 15 s per page. Lower DPI, cap pages, enable the Bedrock fallback, or raise task size for the demo only. |
| Object Lock traps files and cost | Medium | One-day retention in development, separate test objects, human sets final retention. |
| Cost overrun | Medium | Budgets, alarms, `pause.sh`, check credits on 10 Dec. |
| Repo differs from this PRD (Django or FastAPI, missing `ai_microservice`) | High | Phase 0 discovery, adapters in Appendix C, deviations logged. |
| Schedule slips | Medium | Priority ladder and cut order in section 15. |
| Legal text in the BSA template is wrong | Medium | Placeholders only, human pastes the official text, legal review banner. |
| KMS signing latency or failure blocks sealing | Low | Measured in M2. Fail closed by design. Retry with backoff, surface clear errors. |
| CloudFront to ALB is HTTP | Accepted | Origin-secret header, documented limit, HTTPS with a domain is P2. |
| Next.js server-side fetching breaks behind CloudFront | Low to medium | Use `API_INTERNAL_URL` and the origin header. Verify in T1-08. |

---

## 19. Questions the human must answer (Phase 0)

1. Which backend is the real one, Django or FastAPI? (The agent proposes an answer from the code. The human confirms.)
2. Free plan or Paid plan? What does AWS's current eligible-services list say for ECS Fargate, ELB, RDS, EventBridge, CloudTrail data events and Bedrock?
3. Does `ai_microservice/` exist in the repository or is it only referenced by compose?
4. Does the frontend use server-side fetching or cookies?
5. Do you have a custom domain? (It enables HTTPS between CloudFront and the ALB.)
6. Which email receives alarms and budget alerts?
7. Who is the team leader who will submit?
8. Which licence (MIT or Apache-2.0)? Rename the repository?

---

## 20. References

1. AWS docs, Amazon Managed Blockchain end of support (no new customers from 29 Oct 2026): https://docs.aws.amazon.com/managed-blockchain/latest/hyperledger-fabric-dev/managed-blockchain-end-of-support.html
2. Amazon QLDB retired (31 Jul 2025): https://tutorialsdojo.com/amazon-quantum-ledger-database-qldb/
3. AWS App Runner availability change (no new customers from 30 Apr 2026; AWS suggests ECS Express Mode): https://docs.aws.amazon.com/ja_jp/apprunner/latest/dg/apprunner-availability-change.html
4. AWS docs, services in the Free and Paid plans: https://docs.aws.amazon.com/accounts/latest/reference/supported-services-sign-up-new.md
5. Render docs, free web services (idle spin-down, ephemeral filesystem): https://render.com/docs/free
6. PaddleOCR docs, PP-OCRv5 multilingual recognition (includes a Devanagari model): https://www.paddleocr.ai/latest/en/version3.x/algorithm/PP-OCRv5/PP-OCRv5_multi_languages.html
7. Bharatiya Sakshya Adhiniyam, 2023, the Schedule (certificate format): https://www.advocatekhoj.com/library/bareacts/bharatiyaaakshya2023/b.php
8. LiveLaw, Supreme Court on Section 63(4) BSA hash value disclosure: https://www.livelaw.in/top-stories/supreme-court-rejects-challenge-to-s634-bsa-mandating-hash-value-disclosure-for-electronic-evidence-535950
9. Antigravity project instructions (AGENTS.md at the repository root): https://agentpedia.codes/blog/antigravity-agents-md-guide
10. S3 Object Lock: https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html
11. KMS Sign API: https://docs.aws.amazon.com/kms/latest/APIReference/API_Sign.html
12. Bedrock Converse API: https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference.html
13. pgvector: https://github.com/pgvector/pgvector
14. AWS CDK v2 guide: https://docs.aws.amazon.com/cdk/v2/guide/home.html

AWS availability changes often. Items 1 to 4 were checked on 18 Nov 2026. Re-check them before building (rule R13).

---

## Appendix A: Prompts for Antigravity

**First prompt (paste once):**

> You are the implementation agent for Secura. Read `PRD.md` completely, including section 0.2 (binding rules). Do not write feature code yet. Do Phase 0 only (T0-02 to T0-05). Work on branch `aws-migration`. Produce `docs/DISCOVERY.md`, the hygiene changes, a detailed implementation plan for Phase 1, and a list of questions for me. Never read or print AWS credentials and never run an AWS command that creates, changes or deletes resources without asking me first. Stop at GATE 0 and wait for my approval.

**Later prompts:** "Proceed with Phase N. Show me the plan first. Show `cdk diff` before any deploy. Stop at the gate and report using the format in rule R2."

## Appendix B: Optional `AGENTS.md` (repository root)

```
# AGENTS.md
Project: Secura, a secure digital evidence vault. Requirements: PRD.md (source of truth).
Follow PRD.md section 0.2 (R1 to R13). Branch: aws-migration. AWS region: ap-south-1. CLI profile: secura.
Never read or print credentials. Ask before any destructive or costly AWS action.
Synthetic data only. Keep `docker compose up` working. Run tests before saying a task is done.
Do not use anything on the avoid list in PRD.md section 4.3.
```

## Appendix C: Framework adapters (use whichever backend Phase 0 finds)

| Concept | Django | FastAPI |
|---|---|---|
| Settings | `settings.py` reading env (for example `django-environ`) | `pydantic-settings` |
| Transactions | `transaction.atomic()` | `with session.begin():` |
| Advisory lock | `cursor.execute("SELECT pg_advisory_xact_lock(%s)", [key])` | `session.execute(text("SELECT pg_advisory_xact_lock(:k)"), {"k": key})` |
| Migrations | `python manage.py migrate` | `alembic upgrade head` |
| Rate limiting | DRF throttles or `django-ratelimit` | `slowapi` |
| Worker and CLI jobs | management commands (`run_worker`, `anchor_checkpoint`, `verify_ledger`) | `python -m app.worker`, `python -m app.cli ...` |
| Proxy headers | trust two proxies, read `X-Forwarded-For` second from right | `uvicorn --proxy-headers` plus a middleware that picks the second from right |
| Production server | `gunicorn` (2 workers, 60 s timeout) | `uvicorn` without `--reload` (or gunicorn with uvicorn workers) |
| Health routes | simple view | simple route |

## Appendix D: 3-minute demo script (for `docs/DEMO_SCRIPT.md`)

| Time | Scene |
|---|---|
| 0:00 to 0:25 | Story (illustrative): the defence claims a seized-phone video was edited and the case wobbles. Nobody can prove otherwise. |
| 0:25 to 1:10 | Log in as an investigator. Upload a synthetic Hindi FIR scan and a seizure video. Show the receipt, ledger block and hash. The FIR is read, classified and summarised. |
| 1:10 to 1:50 | Open the public Verify page. Drop the original: green. Drop a copy with one changed date: red. One click on Part A produces the BSA certificate PDF with the hash. |
| 1:50 to 2:25 | Custody timeline and audit log with ledger proofs. A user who is not assigned to the case is refused. Show the integrity dashboard with the latest checkpoint. |
| 2:25 to 2:45 | Hindi search returns the right pages with citations. |
| 2:45 to 3:00 | Architecture slide and the test numbers from `docs/TEST_REPORT.md`. |

## Appendix E: Pre-filled build summary (finish in `docs/BUILD_SUMMARY.md`)

| AWS service | What it does in Secura | Why this service |
|---|---|---|
| Amazon S3 (Object Lock, Versioning) | Quarantine, write-once evidence vault, receipts and checkpoints | Write-once storage that even root cannot override in compliance mode |
| AWS KMS (symmetric) | Encrypts S3, RDS and secrets | Managed keys with audited use |
| AWS KMS (asymmetric ECC P-256) | Signs receipts, ledger blocks and checkpoints | Private key never leaves KMS. Public key lets anyone verify offline |
| Amazon RDS for PostgreSQL + pgvector | Cases, documents, ledger, vectors | Managed Postgres with vector search, keeps the existing schema |
| Amazon ECS on AWS Fargate | Runs backend, worker, OCR and frontend containers | No servers to manage. Reuses the existing Docker images |
| Elastic Load Balancing (ALB) | Routes `/api` and web traffic to services | Health checks and path routing |
| Amazon CloudFront | Single HTTPS entry point, caching of static assets | Global edge, security headers, one origin |
| Amazon ECR | Stores container images | Native to ECS, image scanning |
| Amazon Bedrock | Summaries, entity extraction, embeddings | Managed models without GPUs |
| Amazon EventBridge | Hourly checkpoint and daily verification schedules | Reliable scheduling that starts ECS tasks |
| AWS CloudTrail | Independent record of access to evidence buckets | A second witness outside the application |
| Amazon CloudWatch and SNS | Metrics, alarms, email alerts | Detects missed checkpoints and ledger failures |
| AWS Secrets Manager | Database and application secrets | No secrets in code or images |
| AWS IAM | Least-privilege roles for tasks and schedulers | No long-lived keys |
| AWS Budgets | Cost alerts | Protects the credits |
| Amazon VPC | Network isolation with an S3 endpoint | RDS has no public path |
