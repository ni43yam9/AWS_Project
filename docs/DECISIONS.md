# Architectural & Technical Decisions Log (DECISIONS.md)

This log records binding architectural and technical decisions made for Secura's AWS migration.

---

## D-01: Integrity via Cryptographic Chain, KMS Signatures, and S3 Object Lock
* **Date:** 2026-11-18
* **Status:** Accepted
* **Context:** Amazon QLDB was shut down (July 2025) and Amazon Managed Blockchain is closed to new customers from October 2026.
* **Decision:** Implement integrity using an append-only signed hash chain in PostgreSQL, asymmetric ECDSA P-256 signatures in AWS KMS, and periodic write-once checkpoints anchored in S3 with Object Lock (COMPLIANCE mode).
* **Consequences:** Provides independently verifiable, court-admissible proofs with zero reliance on vendor-locked blockchain ledgers, keeping infrastructure costs minimal.

---

## D-02: Retaining PostgreSQL 16 on Amazon RDS with pgvector
* **Date:** 2026-11-18
* **Status:** Accepted
* **Context:** The existing application schema uses PostgreSQL with the pgvector extension (`pgvector.django`).
* **Decision:** Use Amazon RDS for PostgreSQL 16 on `db.t4g.micro` with `vector` extension enabled in the primary database stack.
* **Consequences:** Full schema compatibility without ORM rewrite; supports both relational evidence metadata and vector embeddings in a single unified database.

---

## D-03: Infrastructure as Code with AWS CDK v2 in Python
* **Date:** 2026-11-18
* **Status:** Accepted
* **Context:** All backend logic is implemented in Python. Infrastructure must be maintainable by the same engineering team.
* **Decision:** Implement AWS CDK v2 in Python inside the `infra/` folder.
* **Consequences:** Native CloudFormation synthesis, reproducible environments, type safety, and seamless parameter sharing with Python backend scripts.

---

## D-04: Container Compute on Amazon ECS Fargate
* **Date:** 2026-11-18
* **Status:** Accepted
* **Context:** AWS App Runner is closed to new customers from April 2026. The backend consists of an API, async worker, and AI microservice, plus the standalone Next.js frontend.
* **Decision:** Deploy two ECS Fargate services: `backend` (running `api`, `worker`, and `ai` containers sharing `localhost`) and `frontend` (running Next.js standalone on port 3000), fronted by an Application Load Balancer and CloudFront.
* **Consequences:** Serverless container operations with no host OS management, fast auto-recovery, and clear resource isolation.

---

## D-05: Fallback Compute on EC2 (Contingency Only)
* **Date:** 2026-11-18
* **Status:** Contingency
* **Context:** In the event that new account restrictions or billing tier limitations block ECS Fargate or ALB provisioning.
* **Decision:** Fall back to a single t4g.small EC2 instance running docker compose behind CloudFront only if explicitly confirmed by the human operator.

---

## D-06: Hybrid OCR with PaddleOCR PP-OCRv5 and Bedrock Vision Fallback
* **Date:** 2026-11-18
* **Status:** Accepted
* **Context:** AWS Textract is not available on the AWS Free plan. India evidence documents frequently mix Hindi (Devanagari) and English printed text.
* **Decision:** Bake PaddleOCR PP-OCRv5 multilingual models into the `ai` container for local inference, with Bedrock Vision as a fallback for low-confidence scans (<0.80).
* **Consequences:** Eliminates external OCR billing per page and keeps latency under 15s per page on 1 vCPU.

---

## D-07: LLM Synthesis and Embeddings via Amazon Bedrock
* **Date:** 2026-11-18
* **Status:** Accepted
* **Context:** Local Ollama models cannot run effectively on 1 vCPU Fargate tasks without GPUs.
* **Decision:** Use Amazon Bedrock Converse API for structured classification/summaries and Bedrock embedding models discovered dynamically via `scripts/bedrock_discover.py`.
* **Consequences:** High-quality zero-shot entity extraction without GPU infrastructure; all document text treated as untrusted input with strict JSON schema validation.

---

## D-08: Database-Backed Async Job Queue
* **Date:** 2026-11-18
* **Status:** Accepted
* **Context:** SQS adds moving parts and additional IAM policies; current job volume is manageable within PostgreSQL.
* **Decision:** Implement async AI processing using an `ai_job` table polled with `SELECT ... FOR UPDATE SKIP LOCKED` by the worker container.
* **Consequences:** Transactional atomicity between evidence upload and job dispatch with zero external queue dependencies.

---

## D-09: Single Public Origin via CloudFront and ALB
* **Date:** 2026-11-18
* **Status:** Accepted
* **Context:** Running frontend and backend on separate domains introduces complex CORS issues and security vulnerabilities.
* **Decision:** Route `/*` to `tg-frontend` and `/api/*` to `tg-backend` through a single CloudFront distribution and ALB, protected by the `X-Origin-Verify` custom header.
* **Consequences:** Completely eliminates browser CORS configuration, simplifies security headers, and guarantees single-origin cookie/header handling.

---

## D-10: NAT-Less Public VPC Architecture
* **Date:** 2026-11-18
* **Status:** Accepted
* **Context:** AWS NAT Gateways cost ~$32/month per AZ, exceeding the entire target compute budget.
* **Decision:** Place Fargate tasks in public subnets with public IPs and locked-down security groups; place RDS in isolated subnets; provision an S3 Gateway VPC Endpoint (free).
* **Consequences:** Saves ~$65/month while maintaining strong security boundaries.

---

## D-11: Synthetic Data Mandate
* **Date:** 2026-11-18
* **Status:** Accepted
* **Context:** Compliance with Bharatiya Sakshya Adhiniyam, Digital Personal Data Protection Act, and strict hackathon privacy rules.
* **Decision:** All test data, FIRs, names, phone numbers, and case files must be 100% synthetically generated with visible disclaimers.

---

## D-12: Adoption of Django 5 as Canonical Backend
* **Date:** 2026-11-30
* **Status:** Accepted
* **Context:** Phase 0 discovery verified that the repository's backend is implemented in Django 5 + DRF (rather than FastAPI).
* **Decision:** Adopt the Django architecture patterns outlined in PRD Appendix C for all AWS migration adapters and services.
