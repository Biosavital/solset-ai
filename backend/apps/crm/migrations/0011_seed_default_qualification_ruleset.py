from django.db import migrations

DEFAULT_RULESET_CONFIG = {
    "min_total_capacity_kw": 10,
    "max_total_capacity_kw": 10000000,
    "supported_provinces": [],
    "priority": {
        "weights": {
            "scale": 30,
            "financing": 15,
            "contract": 10,
            "company": 10,
            "readiness": 10,
            "installation": 10,
            "source": 15,
        },
        "scale_bands": [
            {"min_kw": 30000, "score": 100},
            {"min_kw": 5000, "score": 70},
            {"min_kw": 1000, "score": 45},
            {"min_kw": 0, "score": 20},
        ],
        "financing": {"self": 100, "loan": 70, "crowd": 50, "other": 30},
        "contract": {"turnkey": 100, "epc": 80, "epc_f": 60},
        "installation": {"ground": 100, "roof": 75, "other": 50},
        "source": {"referral": 100, "event": 80, "public_form": 60},
        "company_present": 100,
        "company_missing": 40,
        "readiness": {"detailed": 100, "aggregate": 60},
        "tiers": {"high": 70, "medium": 40},
    },
    "complexity": {
        "weights": {
            "scale": 25,
            "site_count": 25,
            "dispersion": 20,
            "installation_mix": 15,
            "financing": 10,
            "contract": 10,
        },
        "scale_bands": [
            {"min_kw": 30000, "score": 100},
            {"min_kw": 5000, "score": 65},
            {"min_kw": 1000, "score": 35},
            {"min_kw": 0, "score": 10},
        ],
        "site_count_bands": [
            {"min": 31, "score": 100},
            {"min": 16, "score": 80},
            {"min": 6, "score": 55},
            {"min": 2, "score": 30},
            {"min": 1, "score": 0},
        ],
        "dispersion_bands": [
            {"min": 32, "score": 100},
            {"min": 16, "score": 85},
            {"min": 6, "score": 55},
            {"min": 2, "score": 30},
            {"min": 1, "score": 0},
        ],
        "installation_mix": {"roof": 25, "other": 50, "ground": 60, "mixed": 80},
        "financing": {"self": 15, "loan": 45, "crowd": 75, "other": 60},
        "contract": {"turnkey": 30, "epc": 55, "epc_f": 75},
        "tiers": {"high": 60, "medium": 35},
    },
    "track": {"fast_max_complexity": 35},
    "sla_hours": {"high": 24, "medium": 72, "low": 168, "unassessed": 72},
    "auto_awaiting_info": True,
}


def seed_default_ruleset(apps, schema_editor):
    QualificationRuleSet = apps.get_model("crm", "QualificationRuleSet")
    if QualificationRuleSet.objects.exists():
        return
    QualificationRuleSet.objects.create(
        version=1,
        name="Default v1",
        config=DEFAULT_RULESET_CONFIG,
        is_active=True,
    )


def unseed_default_ruleset(apps, schema_editor):
    QualificationRuleSet = apps.get_model("crm", "QualificationRuleSet")
    QualificationRuleSet.objects.filter(version=1, assessments__isnull=True).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("crm", "0010_qualification_and_sla"),
    ]

    operations = [
        migrations.RunPython(seed_default_ruleset, unseed_default_ruleset),
    ]
