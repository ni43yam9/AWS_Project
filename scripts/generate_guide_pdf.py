import os
import sys
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.pdfgen import canvas

class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#64748b"))
        
        # Running Header on later pages
        if self._pageNumber > 1:
            self.drawString(54, 750, "Secura: AWS Cloud Migration — Step-by-Step Operator Guide")
            self.drawRightString(558, 750, "Nov 2026")
            self.setStrokeColor(colors.HexColor("#cbd5e1"))
            self.setLineWidth(0.5)
            self.line(54, 742, 558, 742)
            
        # Running Footer on all pages
        self.setStrokeColor(colors.HexColor("#cbd5e1"))
        self.setLineWidth(0.5)
        self.line(54, 45, 558, 45)
        self.drawString(54, 32, "Secura Digital Evidence Vault • Technical Documentation")
        self.drawRightString(558, 32, f"Page {self._pageNumber} of {page_count}")
        self.restoreState()

def build_pdf(output_path):
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54
    )
    
    styles = getSampleStyleSheet()
    
    # Custom Palette
    c_primary = colors.HexColor("#0f172a")     # Slate 900
    c_teal = colors.HexColor("#0d9488")        # Teal 600
    c_blue = colors.HexColor("#2563eb")        # Blue 600
    c_dark = colors.HexColor("#1e293b")        # Slate 800
    c_muted = colors.HexColor("#475569")       # Slate 600
    c_bg_light = colors.HexColor("#f8fafc")    # Slate 50
    c_border = colors.HexColor("#e2e8f0")      # Slate 200
    c_code_bg = colors.HexColor("#0f172a")     # Dark code box
    c_code_text = colors.HexColor("#38bdf8")   # Cyan code text

    # Typography Styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=24,
        leading=28,
        textColor=c_primary,
        spaceAfter=4
    )
    
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=12,
        leading=16,
        textColor=c_teal,
        spaceAfter=14
    )

    h1_style = ParagraphStyle(
        'H1',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=15,
        leading=19,
        textColor=c_primary,
        spaceBefore=14,
        spaceAfter=6,
        keepWithNext=True
    )

    h2_style = ParagraphStyle(
        'H2',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=11,
        leading=15,
        textColor=c_teal,
        spaceBefore=10,
        spaceAfter=4,
        keepWithNext=True
    )

    body_style = ParagraphStyle(
        'Body',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9.5,
        leading=13.5,
        textColor=c_dark,
        spaceAfter=6
    )

    bullet_style = ParagraphStyle(
        'Bullet',
        parent=body_style,
        leftIndent=15,
        firstLineIndent=-10,
        spaceAfter=4
    )

    callout_style = ParagraphStyle(
        'Callout',
        parent=styles['Normal'],
        fontName='Helvetica-Oblique',
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#0369a1")
    )

    code_style = ParagraphStyle(
        'CodeSnippet',
        parent=styles['Normal'],
        fontName='Courier',
        fontSize=8.5,
        leading=11.5,
        textColor=c_code_text
    )

    story = []

    # Title Banner
    story.append(Paragraph("Secura: AWS Cloud Migration", title_style))
    story.append(Paragraph("Complete Step-by-Step Operator & Implementation Guide", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=c_teal, spaceAfter=12))

    # Executive Overview
    story.append(Paragraph("1. Executive Summary & Current State", h1_style))
    story.append(Paragraph(
        "<b>What is Secura?</b> Secura is a court-admissible digital evidence management vault built for the "
        "Bharatiya Sakshya Adhiniyam (BSA) legal framework. It enables police, forensic labs, and magistrates "
        "to store, seal, and verify evidence with a mathematically unbroken chain of custody.",
        body_style
    ))
    story.append(Paragraph(
        "<b>Current Status:</b> Phase 0 (Discovery, Codebase Audit & Security Hygiene) is <b>COMPLETE</b>. "
        "The repository code is now hosted at <code>https://github.com/ni43yam9/AWS_Project</code> on branch "
        "<code>aws-migration</code>. The frontend UI and Django backend exist; our current mission is to replace "
        "temporary local mocks with production AWS infrastructure.",
        body_style
    ))

    # Summary Table: What exists vs What AWS replaces
    summary_data = [
        [Paragraph("<b>Component</b>", body_style), Paragraph("<b>Old Baseline (Local Mock)</b>", body_style), Paragraph("<b>Target AWS Architecture (Phase 1-3)</b>", body_style)],
        [Paragraph("<b>Evidence Vault</b>", body_style), Paragraph("Local disk folder (ephemeral)", body_style), Paragraph("<b>Amazon S3 Object Lock</b> (COMPLIANCE mode, write-once)", body_style)],
        [Paragraph("<b>Signatures</b>", body_style), Paragraph("Mock string ('mock-sig-1234')", body_style), Paragraph("<b>AWS KMS Asymmetric ECC P-256</b> digital signatures", body_style)],
        [Paragraph("<b>Ledger</b>", body_style), Paragraph("Unlinked SQL table", body_style), Paragraph("<b>Cryptographic Hash Chain</b> + S3 Hourly Checkpoints", body_style)],
        [Paragraph("<b>Database</b>", body_style), Paragraph("Local SQLite / single Postgres", body_style), Paragraph("<b>Amazon RDS PostgreSQL 16 + pgvector</b> (gp3, SSL)", body_style)],
        [Paragraph("<b>Compute / API</b>", body_style), Paragraph("Render Free tier (sleeps/dies)", body_style), Paragraph("<b>Amazon ECS Fargate</b> (multi-container tasks)", body_style)],
        [Paragraph("<b>AI & OCR</b>", body_style), Paragraph("Local Ollama / random vectors", body_style), Paragraph("<b>PaddleOCR (Hindi/Eng) + Amazon Bedrock</b>", body_style)],
        [Paragraph("<b>Networking</b>", body_style), Paragraph("Direct HTTP", body_style), Paragraph("<b>CloudFront CDN + ALB</b> (HTTPS, single public origin)", body_style)],
    ]
    t_summary = Table(summary_data, colWidths=[100, 180, 224])
    t_summary.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#f1f5f9")),
        ('GRID', (0, 0), (-1, -1), 0.5, c_border),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(t_summary)
    story.append(Spacer(1, 10))

    # Section 2: Human Operator Action Items (The EXACT steps to do right now)
    story.append(Paragraph("2. Action Items for the Operator (Do These Now)", h1_style))
    story.append(Paragraph(
        "To allow the automated deployment agents to provision your AWS environment, you must perform these "
        "one-time prerequisite setup steps on your laptop. <i>Never share your secret keys in chat or commit them to git.</i>",
        body_style
    ))

    # Step 1 Box
    s1_data = [
        [Paragraph("<b>STEP A: Create an AWS IAM Deployment User</b>", h2_style)],
        [Paragraph("1. Log in to your AWS Management Console: <b>https://aws.amazon.com/console</b><br/>"
                   "2. In the top search bar, type <b>IAM</b> and click on the IAM service.<br/>"
                   "3. In the left navigation menu, click <b>Users</b>, then click <b>Create user</b>.<br/>"
                   "4. Enter Username: <code>secura-admin</code>.<br/>"
                   "5. In the Permissions step, select <b>Attach policies directly</b>, search for <b>AdministratorAccess</b>, and check its box.<br/>"
                   "6. Click <b>Create user</b>.<br/>"
                   "7. Click on <code>secura-admin</code>, open the <b>Security credentials</b> tab, and click <b>Create access key</b>.<br/>"
                   "8. Select <b>Command Line Interface (CLI)</b>, confirm, and copy your <b>Access Key ID</b> and <b>Secret Access Key</b>.", body_style)]
    ]
    t_s1 = Table(s1_data, colWidths=[504])
    t_s1.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), c_bg_light),
        ('BOX', (0, 0), (-1, -1), 1, c_border),
        ('PADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(t_s1)
    story.append(Spacer(1, 8))

    # Step 2 Box
    s2_data = [
        [Paragraph("<b>STEP B: Install AWS CLI & Configure Profile on Windows</b>", h2_style)],
        [Paragraph("Open <b>PowerShell</b> on your computer and run the following commands:", body_style)],
        [Paragraph(
            "# 1. Install AWS CLI v2<br/>"
            "<b>winget install Amazon.AWSCLI</b><br/><br/>"
            "# 2. Install AWS CDK (Cloud Development Kit)<br/>"
            "<b>npm install -g aws-cdk</b><br/><br/>"
            "# 3. Configure the dedicated 'secura' profile (paste keys from Step A)<br/>"
            "<b>aws configure --profile secura</b><br/>"
            "&nbsp;&nbsp;AWS Access Key ID: [Paste your Access Key]<br/>"
            "&nbsp;&nbsp;AWS Secret Access Key: [Paste your Secret Key]<br/>"
            "&nbsp;&nbsp;Default region name: <b>ap-south-1</b>  (Mumbai region)<br/>"
            "&nbsp;&nbsp;Default output format: <b>json</b>",
            code_style
        )]
    ]
    t_s2 = Table(s2_data, colWidths=[504])
    t_s2.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
        ('BACKGROUND', (0, 2), (-1, 2), c_code_bg),
        ('BOX', (0, 0), (-1, -1), 1, c_border),
        ('PADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(t_s2)
    story.append(Spacer(1, 8))

    # Step 3 Box
    s3_data = [
        [Paragraph("<b>STEP C: Start Docker Desktop</b>", h2_style)],
        [Paragraph("1. Open <b>Docker Desktop</b> from your Windows Start Menu.<br/>"
                   "2. Ensure the bottom-left indicator turns <b>green</b> ('Engine running').<br/>"
                   "<i>Why?</i> AWS CDK needs Docker running locally to automatically build container images for Next.js, Django, and PaddleOCR.", body_style)]
    ]
    t_s3 = Table(s3_data, colWidths=[504])
    t_s3.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), c_bg_light),
        ('BOX', (0, 0), (-1, -1), 1, c_border),
        ('PADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(t_s3)

    story.append(PageBreak())

    # Section 3: Phase-by-Phase Technical Roadmap
    story.append(Paragraph("3. Full Technical Migration Roadmap", h1_style))
    story.append(Paragraph(
        "The migration follows a phased gate system. Each phase runs verification tests and requires approval "
        "before moving to the next stage.",
        body_style
    ))

    phases_data = [
        [Paragraph("<b>Phase</b>", body_style), Paragraph("<b>Key Deliverables</b>", body_style), Paragraph("<b>Acceptance Gate & Demo Test</b>", body_style)],
        
        [Paragraph("<b>Phase 0<br/>(Done)</b>", body_style),
         Paragraph("• Discovered Django 5 + Next.js 14 codebase<br/>"
                   "• Pushed clean repo to GitHub<br/>"
                   "• Removed default passwords & demo leaks<br/>"
                   "• Authored INTEGRITY_SPEC & DECISIONS", body_style),
         Paragraph("<b>Gate 0 Passed:</b> Codebase sanitized, git branch <code>aws-migration</code> ready.", body_style)],

        [Paragraph("<b>Phase 1<br/>(Next)</b>", body_style),
         Paragraph("• AWS CDK Infrastructure as Code (Python)<br/>"
                   "• KMS Keys (Data + Asymmetric Signing)<br/>"
                   "• 4 S3 Buckets (Vault Object Lock COMPLIANCE)<br/>"
                   "• VPC (2-AZ, no NAT, S3 Endpoint)<br/>"
                   "• RDS PostgreSQL 16 + pgvector<br/>"
                   "• ECS Fargate cluster + ALB + CloudFront", body_style),
         Paragraph("<b>Gate 1:</b> CDK deploy succeeds; CloudFront returns 200 OK; ALB blocks direct traffic with 403; database migrations pass.", body_style)],

        [Paragraph("<b>Phase 2</b>", body_style),
         Paragraph("• Real S3 Presigned Uploads (quarantine bucket)<br/>"
                   "• KMS ECDSA digital signatures on upload<br/>"
                   "• Vault copy with S3 Object Lock & VersionId<br/>"
                   "• Append-only ledger in Postgres with triggers<br/>"
                   "• Standalone offline verifier (tools/verify_receipt.py)<br/>"
                   "• Public /verify endpoint (zero data leak)", body_style),
         Paragraph("<b>Gate 2 (The Core Demo):</b> Upload a document; seal it; tamper with 1 single byte; verify page instantly shows RED.", body_style)],

        [Paragraph("<b>Phase 3</b>", body_style),
         Paragraph("• PaddleOCR (Hindi & English recognition)<br/>"
                   "• Amazon Bedrock Converse integration<br/>"
                   "• Hybrid vector + keyword search over pgvector<br/>"
                   "• Real-time classification & entity extraction", body_style),
         Paragraph("<b>Gate 3:</b> Hindi FIR scanned, vectorized, and queryable in < 1.5 seconds.", body_style)],

        [Paragraph("<b>Phase 4</b>", body_style),
         Paragraph("• BSA Section 63 Certificate Part A PDF generator<br/>"
                   "• Strict per-case RBAC assignment<br/>"
                   "• CloudTrail S3 Data Event audit logging<br/>"
                   "• Integrity & custody timeline UI tabs", body_style),
         Paragraph("<b>Gate 4:</b> One-click court certificate downloads with QR code and SHA-256.", body_style)],

        [Paragraph("<b>Phase 5 & 6</b>", body_style),
         Paragraph("• 50-document Tamper Test Suite (tools/tamper_suite.py)<br/>"
                   "• Cost rehearsal (pause.sh / resume.sh)<br/>"
                   "• Techfest 3-minute video script & submission pack", body_style),
         Paragraph("<b>Gate 5:</b> Final feature freeze; 100% tamper detection passing; live demo URL.", body_style)],
    ]

    t_phases = Table(phases_data, colWidths=[65, 230, 209])
    t_phases.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#f1f5f9")),
        ('GRID', (0, 0), (-1, -1), 0.5, c_border),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(t_phases)
    story.append(Spacer(1, 10))

    # Section 4: Cost Management & Safety Guarantees
    story.append(Paragraph("4. Cost Controls & Safe Operations", h1_style))
    story.append(Paragraph(
        "AWS costs can be a concern for beginners. Secura is intentionally engineered to stay well within "
        "your $100 hackathon starter credits using these strict architectural safeguards:",
        body_style
    ))
    story.append(Paragraph("• <b>Zero NAT Gateways:</b> NAT Gateways cost $65+/month. We run Fargate tasks in public subnets with security groups and a free S3 Gateway VPC Endpoint, saving you 65% of normal AWS bills.", bullet_style))
    story.append(Paragraph("• <b>Automated Budgets:</b> AWS Budgets alerts you at 50% ($50) and 80% ($80) consumption.", bullet_style))
    story.append(Paragraph("• <b>Pause & Resume Scripts:</b> When not presenting or testing, running <code>scripts/pause.sh</code> scales ECS containers to 0 and stops RDS, freezing almost all hourly billing.", bullet_style))
    story.append(Paragraph("• <b>Short Dev Retention:</b> S3 Object Lock retention is set to 1 day during development so test files don't permanently consume storage.", bullet_style))

    story.append(Spacer(1, 8))
    # Section 5: What to tell the AI next
    story.append(Paragraph("5. What to Tell the AI in Chat Right Now", h1_style))
    story.append(Paragraph(
        "Once you finish the 3 setup steps in Section 2, return to the Antigravity chat and simply send:",
        body_style
    ))
    
    prompt_box = [
        [Paragraph(
            "<b>'I have configured the AWS CLI with profile secura. Proceed with Phase 1.'</b>",
            code_style
        )]
    ]
    t_prompt = Table(prompt_box, colWidths=[504])
    t_prompt.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), c_code_bg),
        ('BOX', (0, 0), (-1, -1), 1, c_teal),
        ('PADDING', (0, 0), (-1, -1), 10),
    ]))
    story.append(t_prompt)
    story.append(Spacer(1, 8))
    story.append(Paragraph(
        "The agent will then synthesize the AWS CDK stacks, show you the exact resource diff, and begin building "
        "your live cloud vault!",
        callout_style
    ))

    # Build the document
    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"Successfully generated PDF at: {output_path}")

if __name__ == '__main__':
    out_dir = os.path.dirname(os.path.dirname(__file__))
    out_file = os.path.join(out_dir, "Secura_AWS_Next_Steps_Guide.pdf")
    build_pdf(out_file)
