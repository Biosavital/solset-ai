from django.contrib import admin

from . import models


class ProposalVersionInline(admin.TabularInline):
    model = models.ProposalVersion
    extra = 0
    readonly_fields = (
        "version_no", "status", "submitted_at", "submitted_by",
        "decided_at", "decided_by", "created_by", "created_at",
    )


class ContractPackageInline(admin.TabularInline):
    model = models.ContractPackage
    extra = 0


class ContractSiteInline(admin.TabularInline):
    model = models.ContractSite
    extra = 0


@admin.register(models.Proposal)
class ProposalAdmin(admin.ModelAdmin):
    list_display = (
        "id", "tenant", "status", "inquiry", "lead", "project",
        "current_version", "created_by", "created_at",
    )
    list_filter = ("tenant", "status")
    search_fields = (
        "versions__title", "versions__scope_summary",
    )
    readonly_fields = ("tenant", "created_by", "created_at", "updated_at")
    inlines = [ProposalVersionInline]


@admin.register(models.ProposalVersion)
class ProposalVersionAdmin(admin.ModelAdmin):
    list_display = (
        "id", "proposal", "version_no", "title", "status",
        "currency", "total_amount", "created_by", "created_at",
    )
    list_filter = ("status", "currency")
    search_fields = ("title", "scope_summary")
    readonly_fields = (
        "proposal", "version_no", "created_by", "created_at", "updated_at",
        "submitted_by", "submitted_at", "decided_by", "decided_at",
    )


@admin.register(models.Contract)
class ContractAdmin(admin.ModelAdmin):
    list_display = (
        "id", "contract_number", "tenant", "proposal", "status",
        "total_amount", "currency", "signed_at", "created_by",
    )
    list_filter = ("tenant", "status", "currency")
    search_fields = ("contract_number", "notes")
    readonly_fields = (
        "tenant", "contract_number", "created_by", "created_at", "updated_at",
    )
    inlines = [ContractPackageInline, ContractSiteInline]


@admin.register(models.Approval)
class ApprovalAdmin(admin.ModelAdmin):
    list_display = (
        "id", "decision", "proposal_version", "contract",
        "decided_by", "decided_at",
    )
    list_filter = ("decision",)
    search_fields = ("note",)
    readonly_fields = ("decided_at", "created_at")


@admin.register(models.ContractPackage)
class ContractPackageAdmin(admin.ModelAdmin):
    list_display = (
        "id", "contract", "name", "package", "quantity",
        "unit_price", "total",
    )
    search_fields = ("name", "notes")


@admin.register(models.ContractSite)
class ContractSiteAdmin(admin.ModelAdmin):
    list_display = (
        "id", "contract", "name", "site", "capacity_kw",
    )
    search_fields = ("name", "address", "notes")
