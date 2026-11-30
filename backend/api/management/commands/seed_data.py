import os
import secrets
from django.core.management.base import BaseCommand
from django.contrib.auth.hashers import make_password
from api.models import User, Department, Case, Document, RoleEnum

class Command(BaseCommand):
    help = 'Seeds the database with initial demo data (gated by ENV=local or SEED_DEMO_DATA=true)'

    def handle(self, *args, **kwargs):
        env_name = os.environ.get('ENV', 'local').lower()
        seed_flag = os.environ.get('SEED_DEMO_DATA', 'false').lower() in ('true', '1', 'yes')

        if env_name != 'local' and not seed_flag:
            self.stdout.write(self.style.WARNING(
                "Demo data seeding skipped: Only permitted when ENV=local or SEED_DEMO_DATA=true."
            ))
            return

        demo_password = os.environ.get('DEMO_USER_PASSWORD')
        if not demo_password:
            if env_name == 'local':
                demo_password = os.environ.get('DEFAULT_LOCAL_PASSWORD', 'DevSecuraPass2026!')
                self.stdout.write(self.style.WARNING(
                    f"DEMO_USER_PASSWORD not provided; using local development password: {demo_password}"
                ))
            else:
                self.stdout.write(self.style.ERROR(
                    "DEMO_USER_PASSWORD must be explicitly provided in non-local environments."
                ))
                return

        self.stdout.write("Clearing existing demo data...")
        Case.objects.all().delete()
        User.objects.all().delete()
        Department.objects.all().delete()

        self.stdout.write("Seeding departments...")
        depts = [
            Department(name="Cyber Crime Cell", department_code="CYB-01", organization="NCRB", location="Delhi"),
            Department(name="Women Safety Division", department_code="WSD-02", organization="NCRB", location="Delhi"),
            Department(name="Forensic Lab", department_code="FSL-03", organization="MHA", location="Delhi"),
            Department(name="Legal Services", department_code="LGL-04", organization="MHA", location="Delhi"),
        ]
        Department.objects.bulk_create(depts)
        depts = list(Department.objects.all())

        self.stdout.write("Seeding demo users...")
        users = [
            User(username="26000000", employee_id="EMP001", full_name="Super Admin", email="admin@secura.demo", password=make_password(demo_password), role=RoleEnum.SUPER_ADMIN),
            User(username="26010001", employee_id="EMP002", full_name="Inspector Rahul Sharma", email="investigator@secura.demo", password=make_password(demo_password), role=RoleEnum.INVESTIGATING_OFFICER, department=depts[0]),
            User(username="26020001", employee_id="EMP003", full_name="Dr. Anita Mehta", email="forensic@secura.demo", password=make_password(demo_password), role=RoleEnum.FORENSIC_OFFICER, department=depts[2]),
            User(username="26030001", employee_id="EMP004", full_name="Advocate Priya Patel", email="legal@secura.demo", password=make_password(demo_password), role=RoleEnum.LEGAL_OFFICER, department=depts[3]),
            User(username="26040001", employee_id="EMP005", full_name="Auditor Verma", email="auditor@secura.demo", password=make_password(demo_password), role=RoleEnum.AUDITOR),
        ]
        User.objects.bulk_create(users)

        self.stdout.write(self.style.SUCCESS('Successfully seeded database with demo accounts'))
