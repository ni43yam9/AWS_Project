# Secura Cryptographic Integrity Specification (INTEGRITY_SPEC.md)

**Version:** 1.0  
**Status:** Canonical Reference  
**Applies to:** All components hashing, signing, chaining, or verifying evidence in Secura.

---

## 1. Hashing & Canonical JSON

### 1.1 File Hashing
* **Algorithm:** SHA-256.
* **Output Format:** Lowercase hexadecimal string, exactly 64 characters (e.g. `9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08`).
* **Streaming:** Must be calculated using streamed chunk reading (e.g. 64KB - 1MB chunks) so memory consumption remains constant regardless of file size.

### 1.2 Canonical JSON
For any structured JSON document that is hashed, signed, or chained:
* **Encoding:** UTF-8.
* **Key Ordering:** Alphabetical (sorted).
* **Whitespace:** No insignificant whitespace (no space after `:` or `,`).
* **Numbers:** Integer representations only.
* **Timestamps:** UTC strings in strict ISO 8601 format with seconds precision and trailing `Z` (e.g. `2026-11-24T09:30:12Z`).
* **Python canonical representation:**
  ```python
  import json
  canonical_bytes = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
  ```

---

## 2. Evidence Receipt (schema_version 1)

Every sealed document version generates an immutable evidence receipt.

### 2.1 Receipt Body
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
  "storage": {
    "region": "ap-south-1",
    "bucket": "VAULT-BUCKET",
    "key": "cases/CASE-UUID/DOC-UUID/v1/UUID",
    "version_id": "S3-VERSION-ID"
  },
  "sealed_by": {
    "user_id": "USER-UUID",
    "role": "INVESTIGATOR"
  },
  "sealed_at": "2026-11-24T09:30:12Z"
}
```

### 2.2 Signature Generation
1. Calculate `receipt_sha256 = SHA-256(canonical_bytes)` in lowercase hex.
2. Sign the **32 raw digest bytes** via AWS KMS:
   * `KeyId`: KMS Signing Key Alias/ARN
   * `MessageType`: `DIGEST`
   * `SigningAlgorithm`: `ECDSA_SHA_256` (over curve NIST P-256)
3. KMS returns a DER-encoded ECDSA signature. Base64-encode this value (`signature_b64`).

### 2.3 Complete Stored & Returned Receipt Document
```json
{
  "receipt": {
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
    "storage": {
      "region": "ap-south-1",
      "bucket": "VAULT-BUCKET",
      "key": "cases/CASE-UUID/DOC-UUID/v1/UUID",
      "version_id": "S3-VERSION-ID"
    },
    "sealed_by": {
      "user_id": "USER-UUID",
      "role": "INVESTIGATOR"
    },
    "sealed_at": "2026-11-24T09:30:12Z"
  },
  "receipt_sha256": "HEX",
  "signature": {
    "algorithm": "ECDSA_SHA_256",
    "key_arn": "arn:aws:kms:ap-south-1:ACCOUNT:key/KEY-ID",
    "key_fingerprint_sha256": "HEX",
    "value_b64": "BASE64-DER"
  }
}
```

---

## 3. Signed Append-Only Ledger Block

### 3.1 Block Hash Calculation
```
block_hash = SHA-256( UTF-8( str(height) + "|" + prev_hash + "|" + payload_sha256 + "|" + created_at_iso ) )
```
* `height`: Monotonically increasing `bigint` (Genesis block is `0`).
* `prev_hash`: For Genesis, 64 zeros (`0000000000000000000000000000000000000000000000000000000000000000`). For block `N`, it is `block_hash` of block `N-1`.
* `payload_sha256`: SHA-256 of the canonical payload JSON.
* `created_at_iso`: Exact UTC ISO 8601 string used when hashing.

### 3.2 Block Signature
* KMS signature over the **32 raw bytes of `block_hash`** using ECDSA P-256 with SHA-256 digest.

### 3.3 Event Types & Payload Privacy
* Supported Event Types: `EVIDENCE_SEALED`, `EVIDENCE_DOWNLOADED`, `EVIDENCE_VERIFIED`, `CUSTODY_TRANSFERRED`.
* **Zero PII Rule:** Payloads contain identifiers and hashes ONLY (actor_id, case_id, document_id, version, receipt_id, receipt_sha256). No filenames, names, Aadhaar/PAN, or text content may ever be placed in an immutable ledger block.

### 3.4 Concurrency & Fail-Closed Guarantee
* To append a block, the application acquires a PostgreSQL advisory lock (`pg_advisory_xact_lock(7240001)`).
* The current head is read, the new block is calculated and signed with KMS, and inserted in the same database transaction.
* If KMS signing fails or network drops, the database transaction rolls back. **Never commit an unsigned block.**

---

## 4. Periodic S3 Checkpoint (schema_version 1)

Every hour, an automated task seals the ledger head into write-once S3 storage.

### 4.1 Checkpoint Body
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
* S3 Storage Location: `checkpoints/YYYY/MM/DD/HHMMSS-<checkpoint_id>.json` in the receipts bucket under S3 Object Lock COMPLIANCE retention.
* Checkpoints form an immutable outer chain by embedding `previous_checkpoint_sha256`.

---

## 5. Verification Algorithms

### 5.1 Receipt Verification (`verify_receipt(receipt_doc, public_key)`)
1. Extract `receipt` dictionary from `receipt_doc`.
2. Compute canonical JSON of `receipt` and its SHA-256 hex digest.
3. Verify that the recomputed digest matches `receipt_sha256`.
4. Decode `signature.value_b64` from Base64 to DER format.
5. Verify the DER signature against the raw digest bytes using the public key:
   ```python
   from cryptography.hazmat.primitives.asymmetric import utils, ec
   from cryptography.hazmat.primitives import hashes
   
   digest_bytes = bytes.fromhex(receipt_sha256)
   public_key.verify(der_signature, digest_bytes, ec.ECDSA(utils.Prehashed(hashes.SHA256())))
   ```

### 5.2 Chain Verification (`verify_chain(from_height, to_height)`)
1. Iterate through blocks ordered by `height`.
2. For each block:
   * Recompute `payload_sha256` from canonical payload.
   * Recompute `block_hash = SHA-256(str(height) + "|" + prev_hash + "|" + payload_sha256 + "|" + created_at_iso)`.
   * Assert `prev_hash` equals `block_hash` of the preceding block.
   * Verify the block's KMS signature against `block_hash`.

### 5.3 Checkpoint Verification (`verify_checkpoints()`)
1. For each checkpoint, verify its signature and previous checkpoint link.
2. Verify that the database ledger block at `head_height` has hash `head_hash`.

---

## 6. Public Verification Contract

* **Endpoint:** `POST /api/public/verify`
* **Request:** `{"sha256": "HEX"}`
* **Response:**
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
* **Status Enum:**
  * `SEALED_ANCHORED`: Sealed and covered by an S3 Object Lock checkpoint.
  * `SEALED_PENDING_ANCHOR`: Sealed; next hourly checkpoint pending.
  * `NOT_FOUND`: No record matches this file hash.
  * `INTEGRITY_ERROR`: Record exists but cryptographic signature or chain check failed.
* **Privacy:** Absolutely NO case numbers, filenames, uploader identities, or internal S3 keys are disclosed to public callers.

---

## 7. Offline Verifier CLI (`tools/verify_receipt.py`)

A standalone tool requiring only the standard library and `cryptography`:
```bash
python tools/verify_receipt.py <evidence_file> <receipt.json> <public_key.pem>
```
* **Exit code 0:** Valid and authentic.
* **Exit code 1:** Verification failed (mismatch or invalid signature).
* **Dependency:** Zero AWS credentials or internet access required.
