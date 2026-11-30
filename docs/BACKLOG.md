# Secura Implementation Backlog (BACKLOG.md)

This document tracks planned future enhancements, Phase 4-5 deferred items, and P2 stretch features.

---

## P2 Items (Post-P0/P1 Implementation)

1. **FR-15: Multi-Factor Authentication (TOTP / Amazon Cognito)**
   * *Status:* Deferred to P2.
   * *Reason:* Basic JWT authentication with role enforcement and rate limiting is sufficient for Demo Day.

2. **FR-16: Expiring, Watermarked, View-Only Share Links**
   * *Status:* Deferred to P2.
   * *Reason:* Requires custom canvas/PDF viewer rendering with officer watermark overlays.

3. **FR-17: Evidence Redaction with Officer Dual-Control Approval**
   * *Status:* Deferred to P2.
   * *Reason:* Requires digital redaction workflow preserving immutable original and creating verifiable derivative.

4. **FR-18: Audio Statement Transcription & Verification**
   * *Status:* Deferred to P2.
   * *Reason:* AWS Transcribe is Paid-plan only; local Whisper requires higher memory/CPU profiles.

5. **FR-19: Amazon SQS Distributed Job Queue**
   * *Status:* Deferred to P2.
   * *Reason:* Database-backed `ai_job` table with `FOR UPDATE SKIP LOCKED` fulfills all concurrency requirements.

6. **FR-20: Self-Managed Hyperledger Fabric Adapter**
   * *Status:* Deferred to P2.
   * *Reason:* AWS Managed Blockchain end-of-support; S3 Object Lock + KMS provides identical or superior court-admissible immutability.

7. **FR-21: AWS WAF Web Application Firewall Rate Rules**
   * *Status:* Deferred to P2.
   * *Reason:* Application-level rate limiting on `/api/public/verify` and `/auth/login/` provides sufficient protection during prototype phase.

8. **FR-22: Second-AWS-Account Cryptographic Anchoring**
   * *Status:* Deferred to P2.
   * *Reason:* Requires multi-account AWS organization and cross-account IAM federation.

9. **FR-23: Multipart S3 Upload for Massive Files (>100MB)**
   * *Status:* Deferred to P2.
   * *Reason:* Prototype file size cap is set to 100MB, well within single-part presigned S3 POST limits.

10. **FR-24: Full Hindi Localization across Entire UI**
    * *Status:* Deferred to P2.
    * *Reason:* Core verification and legal summaries support bilingual Hindi/English; full dashboard localization is a stretch item.

---

## Known Limits & Technical Debt

* **CloudFront to ALB Transport:** Plain HTTP within AWS VPC (guarded by `X-Origin-Verify` header) until custom domain certificate (ACM) is configured.
* **Timestamp Authority:** Timestamps are currently server time synchronized via Amazon Time Sync Service (chrony), not an RFC 3161 external trusted TSA.
