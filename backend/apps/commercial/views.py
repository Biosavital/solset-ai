import uuid

from django.db.models import Q
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.commercial.models import (
    Approval,
    Contract,
    ContractPackage,
    ContractSite,
    Proposal,
    ProposalVersion,
)
from apps.commercial.permissions import CommercialAccessPermission
from apps.commercial.serializers import (
    ApprovalSerializer,
    ContractPackageInputSerializer,
    ContractPackageSerializer,
    ContractSerializer,
    ContractSiteInputSerializer,
    ContractSiteSerializer,
    ContractTransitionInputSerializer,
    PackageUpdateInputSerializer,
    ProposalDecisionInputSerializer,
    ProposalSerializer,
    ProposalVersionInputSerializer,
    ProposalVersionSerializer,
    SiteUpdateInputSerializer,
)
from apps.commercial.services import (
    add_contract_package,
    add_contract_site,
    add_proposal_version,
    decide_proposal_version,
    remove_contract_package,
    remove_contract_site,
    submit_proposal_version,
    transition_contract,
    update_contract_package,
    update_contract_site,
)
from core.audit import log_audit


def _get_version_id(data):
    for key in ("version_id", "version", "id"):
        value = data.get(key)
        if value not in (None, ""):
            return value
    return None


class ProposalViewSet(viewsets.ModelViewSet):
    serializer_class = ProposalSerializer
    permission_classes = [IsAuthenticated, CommercialAccessPermission]

    def get_queryset(self):
        qs = Proposal.objects.select_related(
            "tenant", "inquiry", "lead", "project",
            "created_by", "accepted_by", "current_version",
            "current_version__created_by", "current_version__submitted_by",
            "current_version__decided_by",
        ).prefetch_related(
            "versions__created_by", "versions__submitted_by",
            "versions__decided_by", "versions__approvals__decided_by",
            "versions__approvals__proposal_version",
            "versions__approvals__contract",
        )
        user = self.request.user
        if not user.is_superuser:
            if not user.tenant_id:
                return qs.none()
            qs = qs.filter(tenant_id=user.tenant_id)

        params = self.request.query_params
        proposal_status = (params.get("status") or "").strip()
        if proposal_status:
            qs = qs.filter(status=proposal_status)
        anchor_type = (params.get("anchor_type") or "").strip().lower()
        if anchor_type:
            if anchor_type not in ("inquiry", "lead", "project"):
                return qs.none()
            qs = qs.filter(**{f"{anchor_type}__isnull": False})
        for key in ("inquiry", "lead", "project"):
            value = params.get(key)
            if value:
                if key == "project":
                    # projects.Project uses a UUID primary key.
                    try:
                        uuid.UUID(str(value))
                    except (TypeError, ValueError):
                        return qs.none()
                    qs = qs.filter(project_id=value)
                else:
                    try:
                        qs = qs.filter(**{f"{key}_id": int(value)})
                    except (TypeError, ValueError):
                        return qs.none()
        search = (params.get("search") or "").strip()
        if search:
            qs = qs.filter(
                Q(current_version__title__icontains=search)
                | Q(current_version__scope_summary__icontains=search)
                | Q(versions__title__icontains=search)
                | Q(versions__scope_summary__icontains=search)
            ).distinct()
        ordering = (params.get("ordering") or "").strip()
        allowed_ordering = {
            "created_at", "-created_at", "updated_at", "-updated_at",
            "status", "-status", "id", "-id",
        }
        if ordering in allowed_ordering:
            qs = qs.order_by(ordering)
        return qs

    def perform_update(self, serializer):
        before = {
            "inquiry": serializer.instance.inquiry_id,
            "lead": serializer.instance.lead_id,
            "project": serializer.instance.project_id,
        }
        obj = serializer.save()
        log_audit(
            request=self.request,
            action="update",
            model_name="Proposal",
            object_id=obj.id,
            object_code=f"PROP-{obj.id}",
            classification="internal",
            changes={
                "before": before,
                "after": {
                    "inquiry": obj.inquiry_id,
                    "lead": obj.lead_id,
                    "project": obj.project_id,
                },
            },
            tenant=obj.tenant,
        )

    def perform_destroy(self, instance):
        if instance.status not in (Proposal.Status.DRAFT, Proposal.Status.REJECTED):
            raise ValidationError({
                "status": "حذف پیشنهاد فقط در وضعیت پیش‌نویس یا ردشده مجاز است.",
            })
        obj_id = instance.id
        obj_code = f"PROP-{instance.id}"
        tenant = instance.tenant
        instance.delete()
        log_audit(
            request=self.request,
            action="delete",
            model_name="Proposal",
            object_id=obj_id,
            object_code=obj_code,
            classification="internal",
            changes={"deleted": True},
            tenant=tenant,
        )

    @action(detail=True, methods=["get", "post"], url_path="versions")
    def versions(self, request, pk=None):
        proposal = self.get_object()
        context = self.get_serializer_context()
        if request.method == "GET":
            qs = ProposalVersion.objects.filter(proposal=proposal).select_related(
                "created_by", "submitted_by", "decided_by", "proposal",
            ).prefetch_related("approvals__decided_by").order_by("-version_no")
            return Response(
                ProposalVersionSerializer(qs, many=True, context=context).data
            )
        serializer = ProposalVersionInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        version = add_proposal_version(
            proposal,
            user=request.user,
            request=request,
            **serializer.validated_data,
        )
        return Response(
            ProposalVersionSerializer(version, context=context).data,
            status=status.HTTP_201_CREATED,
        )

    def _submit_version(self, request, pk=None):
        proposal = self.get_object()
        version_id = _get_version_id(request.data)
        if not version_id:
            raise ValidationError({"version_id": "شناسه نسخه پیشنهاد الزامی است."})
        try:
            version = proposal.versions.get(pk=int(version_id))
        except (ProposalVersion.DoesNotExist, TypeError, ValueError):
            raise ValidationError({"version_id": "نسخه پیشنهاد یافت نشد."})
        version = submit_proposal_version(
            version, user=request.user, request=request,
        )
        return Response(
            ProposalVersionSerializer(
                version, context=self.get_serializer_context(),
            ).data
        )

    @action(detail=True, methods=["post"], url_path="submit-version")
    def submit_version(self, request, pk=None):
        return self._submit_version(request, pk=pk)

    @action(detail=True, methods=["post"], url_path="submit_version")
    def submit_version_underscore(self, request, pk=None):
        return self._submit_version(request, pk=pk)

    def _decide_version(self, request, pk=None):
        proposal = self.get_object()
        version_id = _get_version_id(request.data)
        if not version_id:
            raise ValidationError({"version_id": "شناسه نسخه پیشنهاد الزامی است."})
        try:
            version = proposal.versions.get(pk=int(version_id))
        except (ProposalVersion.DoesNotExist, TypeError, ValueError):
            raise ValidationError({"version_id": "نسخه پیشنهاد یافت نشد."})
        serializer = ProposalDecisionInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        version = decide_proposal_version(
            version,
            user=request.user,
            decision=serializer.validated_data["decision"],
            note=serializer.validated_data.get("note", ""),
            request=request,
        )
        return Response(
            ProposalVersionSerializer(
                version, context=self.get_serializer_context(),
            ).data
        )

    @action(detail=True, methods=["post"], url_path="decide-version")
    def decide_version(self, request, pk=None):
        return self._decide_version(request, pk=pk)

    @action(detail=True, methods=["post"], url_path="decide_version")
    def decide_version_underscore(self, request, pk=None):
        return self._decide_version(request, pk=pk)


class ContractViewSet(viewsets.ModelViewSet):
    serializer_class = ContractSerializer
    permission_classes = [IsAuthenticated, CommercialAccessPermission]

    def get_queryset(self):
        qs = Contract.objects.select_related(
            "tenant", "proposal", "proposal__lead",
            "proposal__inquiry", "proposal__project", "created_by",
        ).prefetch_related(
            "packages__package__program",
            "sites__site",
            "approvals__decided_by",
        )
        user = self.request.user
        if not user.is_superuser:
            if not user.tenant_id:
                return qs.none()
            qs = qs.filter(tenant_id=user.tenant_id)

        params = self.request.query_params
        contract_status = (params.get("status") or "").strip()
        if contract_status:
            qs = qs.filter(status=contract_status)
        proposal = params.get("proposal")
        if proposal:
            try:
                qs = qs.filter(proposal_id=int(proposal))
            except (TypeError, ValueError):
                return qs.none()
        search = (params.get("search") or "").strip()
        if search:
            qs = qs.filter(contract_number__icontains=search)
        ordering = (params.get("ordering") or "").strip()
        allowed_ordering = {
            "created_at", "-created_at", "updated_at", "-updated_at",
            "signed_at", "-signed_at", "contract_number", "-contract_number",
            "total_amount", "-total_amount", "status", "-status",
        }
        if ordering in allowed_ordering:
            qs = qs.order_by(ordering)
        return qs

    def perform_update(self, serializer):
        obj = serializer.save()
        log_audit(
            request=self.request,
            action="update",
            model_name="Contract",
            object_id=obj.id,
            object_code=obj.contract_number,
            classification="internal",
            changes={
                "total_amount": str(obj.total_amount),
                "currency": obj.currency,
                "effective_from": str(obj.effective_from) if obj.effective_from else None,
                "effective_to": str(obj.effective_to) if obj.effective_to else None,
            },
            tenant=obj.tenant,
        )

    def perform_destroy(self, instance):
        if instance.status != Contract.Status.DRAFT:
            raise ValidationError({
                "status": "حذف قرارداد فقط در وضعیت پیش‌نویس مجاز است.",
            })
        obj_id = instance.id
        obj_code = instance.contract_number
        tenant = instance.tenant
        instance.delete()
        log_audit(
            request=self.request,
            action="delete",
            model_name="Contract",
            object_id=obj_id,
            object_code=obj_code,
            classification="internal",
            changes={"deleted": True},
            tenant=tenant,
        )

    @action(detail=True, methods=["post"])
    def transition(self, request, pk=None):
        contract = self.get_object()
        serializer = ContractTransitionInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        contract = transition_contract(
            contract,
            user=request.user,
            to_status=serializer.validated_data["to_status"],
            note=serializer.validated_data.get("note", ""),
            request=request,
        )
        return Response(
            ContractSerializer(contract, context=self.get_serializer_context()).data
        )

    @action(detail=True, methods=["get", "post"], url_path="packages")
    def packages(self, request, pk=None):
        contract = self.get_object()
        context = self.get_serializer_context()
        if request.method == "GET":
            qs = contract.packages.select_related("package__program").order_by("id")
            return Response(
                ContractPackageSerializer(qs, many=True, context=context).data
            )
        serializer = ContractPackageInputSerializer(
            data=request.data, context=context,
        )
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        row = add_contract_package(
            contract,
            user=request.user,
            name=data.get("name", ""),
            package=data.get("package"),
            quantity=data.get("quantity", "1"),
            unit_price=data.get("unit_price", "0"),
            total=data.get("total"),
            notes=data.get("notes", ""),
            request=request,
        )
        return Response(
            ContractPackageSerializer(row, context=context).data,
            status=status.HTTP_201_CREATED,
        )

    @action(
        detail=True, methods=["patch", "put", "delete"],
        url_path=r"packages/(?P<package_id>[^/.]+)",
    )
    def package_detail(self, request, pk=None, package_id=None):
        contract = self.get_object()
        if request.method == "DELETE":
            remove_contract_package(
                contract, user=request.user, package_id=package_id, request=request,
            )
            return Response(status=status.HTTP_204_NO_CONTENT)
        serializer = PackageUpdateInputSerializer(
            data=request.data, partial=(request.method == "PATCH"),
            context=self.get_serializer_context(),
        )
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        if "total" in data and data["total"] is None:
            data.pop("total")
        row = update_contract_package(
            contract,
            user=request.user,
            package_id=package_id,
            request=request,
            **data,
        )
        return Response(
            ContractPackageSerializer(
                row, context=self.get_serializer_context(),
            ).data
        )

    @action(detail=True, methods=["get", "post"], url_path="sites")
    def sites(self, request, pk=None):
        contract = self.get_object()
        context = self.get_serializer_context()
        if request.method == "GET":
            qs = contract.sites.select_related("site").order_by("id")
            return Response(
                ContractSiteSerializer(qs, many=True, context=context).data
            )
        serializer = ContractSiteInputSerializer(
            data=request.data, context=context,
        )
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        row = add_contract_site(
            contract,
            user=request.user,
            name=data.get("name", ""),
            site=data.get("site"),
            address=data.get("address", ""),
            capacity_kw=data.get("capacity_kw"),
            notes=data.get("notes", ""),
            request=request,
        )
        return Response(
            ContractSiteSerializer(row, context=context).data,
            status=status.HTTP_201_CREATED,
        )

    @action(
        detail=True, methods=["patch", "put", "delete"],
        url_path=r"sites/(?P<site_id>[^/.]+)",
    )
    def site_detail(self, request, pk=None, site_id=None):
        contract = self.get_object()
        if request.method == "DELETE":
            remove_contract_site(
                contract, user=request.user, site_id=site_id, request=request,
            )
            return Response(status=status.HTTP_204_NO_CONTENT)
        serializer = SiteUpdateInputSerializer(
            data=request.data, partial=(request.method == "PATCH"),
            context=self.get_serializer_context(),
        )
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        row = update_contract_site(
            contract,
            user=request.user,
            site_id=site_id,
            request=request,
            **data,
        )
        return Response(
            ContractSiteSerializer(
                row, context=self.get_serializer_context(),
            ).data
        )


class ApprovalViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = ApprovalSerializer
    permission_classes = [IsAuthenticated, CommercialAccessPermission]

    def get_queryset(self):
        qs = Approval.objects.select_related(
            "proposal_version__proposal",
            "contract",
            "decided_by",
        )
        user = self.request.user
        if not user.is_superuser:
            if not user.tenant_id:
                return qs.none()
            qs = qs.filter(
                Q(proposal_version__proposal__tenant_id=user.tenant_id)
                | Q(contract__tenant_id=user.tenant_id)
            )
        params = self.request.query_params
        for key, field in (
            ("proposal_version", "proposal_version_id"),
            ("contract", "contract_id"),
        ):
            value = params.get(key)
            if value:
                try:
                    qs = qs.filter(**{field: int(value)})
                except (TypeError, ValueError):
                    return qs.none()
        decision = (params.get("decision") or "").strip()
        if decision:
            qs = qs.filter(decision=decision)
        return qs
